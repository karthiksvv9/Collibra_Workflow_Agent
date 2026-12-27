from __future__ import annotations

from fastapi.testclient import TestClient

from src.agents.groovy_compiler import GroovyCompiler
from src.agents.standards import CollibraGroovyStandards, repair_collibra_groovy
from src.api.server import app
from src.collibra.api_catalog import get_collibra_api_catalog


def test_api_catalog_loads_all_dgc_core_apiv2_packages_and_beans() -> None:
    catalog = get_collibra_api_catalog()

    assert catalog.has_v2_jar is True
    assert len(catalog.v2_packages) >= 95
    assert len(catalog.v2_classes) >= 350
    assert "com.collibra.dgc.core.api.dto.instance.asset.AddAssetRequest" in catalog.v2_classes
    assert "com.collibra.dgc.core.api.dto.instance.relation.AddRelationRequest" in catalog.v2_classes
    assert "com.collibra.dgc.core.api.dto.instance.responsibility.AddResponsibilityRequest" in catalog.v2_classes
    assert "com.collibra.dgc.core.api.model.ResourceType" in catalog.v2_classes

    # Workflow injected beans
    for bean in ("assetApi", "attributeApi", "relationApi", "responsibilityApi", "userApi", "workflowDefinitionApi", "workflowInstanceApi"):
        assert bean in catalog.bean_to_api_class

    # Real builder methods verified from bytecode
    ok, _ = catalog.validate_builder_method("AddResponsibilityRequest", "resourceType")
    assert ok is True
    ok_bad, allowed = catalog.validate_builder_method("AddAssetRequest", "totallyFakeField")
    assert ok_bad is False
    assert "domainId" in allowed

    # Real API bean methods verified from bytecode
    ok_bean, _ = catalog.validate_bean_method("assetApi", "addAsset")
    assert ok_bean is True
    ok_bad_bean, suggestion = catalog.validate_bean_method("assetApi", "createAsset")
    assert ok_bad_bean is False
    assert suggestion == "addAsset"


def test_standards_rejects_hallucinated_v2_class_v1_import_javax_ee_and_bad_methods() -> None:
    standards = CollibraGroovyStandards()

    # 1. Hallucinated core API v2 class
    rep_fake = standards.lint(
        "// #importFile NONE\n"
        "import com.collibra.dgc.core.api.dto.instance.asset.NonExistentAssetRequest\n"
        "execution.setVariable('x', true)"
    )
    assert not rep_fake.passed
    assert any(i.code == "unknown_collibra_api_class" for i in rep_fake.issues)

    # 2. Deprecated API v1 import
    rep_v1 = standards.lint(
        "// #importFile NONE\n"
        "import com.collibra.dgc.core.component.representation.TermComponent\n"
        "execution.setVariable('x', true)"
    )
    assert not rep_v1.passed
    assert any(i.code == "deprecated_api_v1_import" for i in rep_v1.issues)

    # 3. Deprecated javax EE import (Collibra 2024.02+ Jakarta EE)
    rep_javax = standards.lint(
        "// #importFile NONE\n"
        "import javax.mail.internet.MimeMessage\n"
        "execution.setVariable('x', true)"
    )
    assert not rep_javax.passed
    assert any(i.code == "deprecated_javax_ee_import" for i in rep_javax.issues)

    # 4. Hallucinated bean method
    rep_method = standards.lint(
        "// #importFile NONE\n"
        "import com.collibra.dgc.core.api.dto.instance.asset.AddAssetRequest\n"
        "assetApi.createAsset(AddAssetRequest.builder().name('A').domainId(string2Uuid(domainId)).build())\n"
        "execution.setVariable('done', true)"
    )
    assert not rep_method.passed
    assert any(i.code == "invalid_api_bean_method" and "addAsset" in i.message for i in rep_method.issues)

    # 5. Missing required resourceType on AddResponsibilityRequest
    rep_resp = standards.lint(
        "// #importFile NONE\n"
        "import com.collibra.dgc.core.api.dto.instance.responsibility.AddResponsibilityRequest\n"
        "responsibilityApi.addResponsibility(AddResponsibilityRequest.builder().ownerId(string2Uuid(ownerId)).roleId(string2Uuid(roleId)).resourceId(string2Uuid(assetId)).build())\n"
        "execution.setVariable('done', true)"
    )
    assert any(i.code == "missing_required_builder_field" and "resourceType" in i.message for i in rep_resp.issues)


def test_groovy_compiler_never_stubs_hallucinated_core_api_v2_class() -> None:
    compiler = GroovyCompiler()
    script = """// #importFile NONE
import com.collibra.dgc.core.api.dto.instance.asset.TotallyHallucinatedRequest
def req = TotallyHallucinatedRequest.builder().build()
execution.setVariable('ok', req != null)
"""
    result = compiler.compile_script(script)
    assert result.ok is False


def test_repair_collibra_groovy_fixes_wrong_packages_methods_jakarta_and_compiles() -> None:
    broken = """import java.util.UUID
import com.collibra.dgc.core.api.dto.AddAssetRequest
import com.collibra.dgc.core.api.dto.AddResponsibilityRequest
import javax.ws.rs.core.UriBuilder

UUID assetUuid = UUID.fromString(execution.getVariable('assetId') as String)
UUID domainUuid = UUID.fromString(execution.getVariable('domainId') as String)
UUID roleUuid = UUID.fromString(execution.getVariable('roleId') as String)
UUID ownerUuid = UUID.fromString(execution.getVariable('ownerId') as String)

def asset = assetApi.createAsset(AddAssetRequest.builder()
    .name('Customer KPI')
    .domainId(domainUuid)
    .build())

responsibilityApi.createResponsibility(AddResponsibilityRequest.builder()
    .resourceId(assetUuid)
    .roleId(roleUuid)
    .ownerId(ownerUuid)
    .build())

execution.setVariable('repairedDone', asset != null)
"""
    repaired = repair_collibra_groovy(broken)

    assert repaired.startswith("// #importFile NONE")
    assert "import com.collibra.dgc.core.api.dto.instance.asset.AddAssetRequest" in repaired
    assert "import com.collibra.dgc.core.api.dto.instance.responsibility.AddResponsibilityRequest" in repaired
    assert "import com.collibra.dgc.core.api.model.ResourceType" in repaired
    assert "import jakarta.ws.rs.core.UriBuilder" in repaired
    assert "javax.ws.rs" not in repaired
    assert "import java.util.UUID" not in repaired
    assert "UUID.fromString" not in repaired
    assert "assetApi.addAsset(" in repaired
    assert "responsibilityApi.addResponsibility(" in repaired
    assert ".resourceType(ResourceType.Asset)" in repaired

    # Strip jakarta.ws.rs (not in dgc-core JAR) for local JDK compile check
    compilable = "\n".join(line for line in repaired.splitlines() if "jakarta.ws.rs" not in line)
    compile_res = GroovyCompiler().compile_script(compilable)
    assert compile_res.ok is True, f"Repaired Groovy failed real compilation: {compile_res.stderr} / {compile_res.standards}"


def test_collibra_api_catalog_endpoint() -> None:
    client = TestClient(app)

    res = client.get("/api/collibra/api-catalog", params={"query": "AddRelationRequest"})
    assert res.status_code == 200
    data = res.json()
    assert data["v2JarLoaded"] is True
    assert data["v2PackageCount"] >= 95
    assert any(m["fqcn"] == "com.collibra.dgc.core.api.dto.instance.relation.AddRelationRequest" for m in data["matches"])
