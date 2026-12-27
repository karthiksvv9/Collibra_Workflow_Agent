from __future__ import annotations

import re
import struct
import zipfile
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

from src.core.config import Settings, settings


COLLIBRA_API_V2_PREFIXES = (
    "com.collibra.dgc.core.api.",
    "com.collibra.dgc.importer.api.",
)

COLLIBRA_API_V1_PREFIXES = (
    "com.collibra.dgc.core.component.",
    "com.collibra.dgc.core.dto.",
    "com.collibra.dgc.core.model.",
    "com.collibra.dgc.core.exceptions.",
    "com.collibra.dgc.core.workflow.activiti.",
)

# API v1 listeners -> API v2 listener replacements from Collibra official documentation
V1_TO_V2_LISTENER_MAP: dict[str, str] = {
    "com.collibra.dgc.core.workflow.activiti.tasklistener.ActionMailSender": "com.collibra.dgc.workflow.api.listener.ActionMailSender",
    "com.collibra.dgc.core.workflow.activiti.tasklistener.CheckMandatoryFieldCombinationTaskListener": "com.collibra.dgc.workflow.api.listener.CheckMandatoryFieldCombinationTaskListener",
    "com.collibra.dgc.core.workflow.activiti.executionlistener.SendEscalationEventExecutionListener": "com.collibra.dgc.workflow.api.listener.SendEscalationEventExecutionListener",
    "com.collibra.dgc.core.workflow.activiti.listener.SetActivityStreamListener": "com.collibra.dgc.workflow.api.listener.SetActivityStreamListener",
    "com.collibra.dgc.core.workflow.activiti.tasklistener.SetFormSubtitleTaskListener": "com.collibra.dgc.workflow.api.listener.SetFormSubtitleTaskListener",
    "com.collibra.dgc.core.workflow.activiti.executionlistener.SetMembersExecutionListener": "com.collibra.dgc.workflow.api.listener.SetResponsibilitiesExecutionListener",
}

# Built-in Collibra workflow beans documented in Collibra Workflow Designer docs
WORKFLOW_BUILT_IN_BEANS: dict[str, dict[str, Any]] = {
    "execution": {
        "description": "Flowable DelegateExecution providing getVariable, setVariable, setVariableLocal, removeVariable, getProcessInstanceId, getProcessBusinessKey.",
        "methods": [
            "getVariable",
            "getVariables",
            "getVariableLocal",
            "setVariable",
            "setVariables",
            "setVariableLocal",
            "removeVariable",
            "hasVariable",
            "getProcessInstanceId",
            "getProcessBusinessKey",
            "getCurrentActivityId",
        ],
    },
    "item": {
        "description": "Collibra BusinessItem bean representing the workflow target (asset, domain, community, or global).",
        "methods": ["getId", "getName", "getType", "getTypeName", "getResourceType", "getUrl", "id", "name", "type"],
    },
    "users": {
        "description": "Collibra Users bean resolving candidate user expressions into user IDs, names, or email addresses.",
        "methods": [
            "getUserIds",
            "getUserIdsWithError",
            "getUserNames",
            "getUserNamesCsv",
            "getUserNamesWithError",
            "getCurrentUser",
            "isEmpty",
        ],
    },
    "mail": {
        "description": "Collibra Mail bean sending template-based workflow notifications.",
        "methods": ["sendMails", "sendMail"],
    },
    "utility": {
        "description": "Collibra Utility bean offering workflow helper functions.",
        "methods": [
            "toList",
            "toCsv",
            "getResourceUrl",
            "getBaseUrl",
            "string2Uuid",
            "uuid2String",
            "escapeHtml",
        ],
    },
    "event": {
        "description": "Collibra Event bean available in event-triggered and escalation workflows.",
        "methods": ["getEscalationType", "getTaskId", "getProcessInstanceId", "getResourceId", "getResourceType"],
    },
    "translation": {
        "description": "Collibra Translation bean for i18n message lookup.",
        "methods": ["getMessage"],
    },
    "builders": {
        "description": "Collibra OOTB helper map/factory exposing Request builders by simple name (e.g. builders.get('AddRelationRequest')).",
        "methods": ["get"],
    },
}

# Jakarta EE packages that replaced javax.* in Collibra 2024.02+
DEPRECATED_JAVAX_EE_PREFIXES = (
    "javax.mail",
    "javax.activation",
    "javax.servlet",
    "javax.ws.rs",
    "javax.xml.bind",
    "javax.persistence",
    "javax.validation",
    "javax.inject",
    "javax.annotation",
    "javax.json",
    "javax.transaction",
    "javax.ejb",
    "javax.jms",
)

# Common LLM method hallucinations on Collibra API v2 beans -> real API v2 method names
COMMON_BEAN_METHOD_FIXES: dict[tuple[str, str], str] = {
    ("assetApi", "createAsset"): "addAsset",
    ("assetApi", "updateAsset"): "changeAsset",
    ("assetApi", "deleteAsset"): "removeAsset",
    ("assetApi", "searchAssets"): "findAssets",
    ("relationApi", "createRelation"): "addRelation",
    ("relationApi", "updateRelation"): "changeRelation",
    ("relationApi", "deleteRelation"): "removeRelation",
    ("relationApi", "searchRelations"): "findRelations",
    ("attributeApi", "createAttribute"): "addAttribute",
    ("attributeApi", "updateAttribute"): "changeAttribute",
    ("attributeApi", "deleteAttribute"): "removeAttribute",
    ("responsibilityApi", "createResponsibility"): "addResponsibility",
    ("responsibilityApi", "deleteResponsibility"): "removeResponsibility",
    ("commentApi", "createComment"): "addComment",
    ("commentApi", "updateComment"): "changeComment",
    ("commentApi", "deleteComment"): "removeComment",
    ("domainApi", "createDomain"): "addDomain",
    ("domainApi", "updateDomain"): "changeDomain",
    ("domainApi", "deleteDomain"): "removeDomain",
    ("communityApi", "createCommunity"): "addCommunity",
    ("communityApi", "updateCommunity"): "changeCommunity",
    ("communityApi", "deleteCommunity"): "removeCommunity",
    ("issueApi", "createIssue"): "addIssue",
    ("userApi", "searchUsers"): "findUsers",
    ("workflowInstanceApi", "startWorkflow"): "startWorkflowInstances",
    ("workflowDefinitionApi", "deployWorkflow"): "deployWorkflowDefinition",
}

# Required builder fields that cause runtime ValidationException in Collibra if omitted
REQUIRED_BUILDER_FIELDS: dict[str, tuple[str, ...]] = {
    "AddAssetRequest": ("name", "domainId"),
    "ChangeAssetRequest": ("id",),
    "AddAttributeRequest": ("assetId", "value"),
    "AddRelationRequest": ("sourceId", "targetId"),
    "AddResponsibilityRequest": ("ownerId", "roleId", "resourceId", "resourceType"),
    "AddCommentRequest": ("baseResourceId", "content"),
    "AddDomainRequest": ("name", "communityId"),
    "AddCommunityRequest": ("name",),
}


@dataclass(slots=True)
class JavaClassInfo:
    fqcn: str
    package: str
    simple_name: str
    methods: dict[str, list[str]] = field(default_factory=dict)  # method_name -> list of JVM descriptors
    builder_methods: dict[str, list[str]] = field(default_factory=dict)  # builder method_name -> list of descriptors
    jar_source: str = ""

    def has_method(self, name: str) -> bool:
        return name in self.methods

    def has_builder_method(self, name: str) -> bool:
        return name in self.builder_methods


@dataclass(slots=True)
class CollibraApiCatalog:
    v2_classes: dict[str, JavaClassInfo] = field(default_factory=dict)
    v2_packages: set[str] = field(default_factory=set)
    v2_by_simple_name: dict[str, list[str]] = field(default_factory=dict)
    v1_classes: set[str] = field(default_factory=set)
    v1_packages: set[str] = field(default_factory=set)
    bean_to_api_class: dict[str, JavaClassInfo] = field(default_factory=dict)
    doc_packages: set[str] = field(default_factory=set)
    source_jars: list[str] = field(default_factory=list)

    @property
    def has_v2_jar(self) -> bool:
        return bool(self.v2_classes)

    def is_known_v2_class(self, fqcn: str) -> bool:
        if fqcn in self.v2_classes:
            return True
        # Allow nested class imports like Outer.Inner if Outer exists in JAR
        if "." in fqcn:
            parent = fqcn.rsplit(".", 1)[0]
            if parent in self.v2_classes:
                return True
        return False

    def is_core_v2_namespace(self, fqcn: str) -> bool:
        return fqcn.startswith(COLLIBRA_API_V2_PREFIXES)

    def is_deprecated_v1_import(self, fqcn: str) -> bool:
        if fqcn in self.v1_classes:
            return True
        return fqcn.startswith(COLLIBRA_API_V1_PREFIXES)

    def resolve_simple_name(self, simple_name: str) -> list[str]:
        return list(self.v2_by_simple_name.get(simple_name, []))

    def preferred_fqcn_for_simple_name(self, simple_name: str) -> str | None:
        candidates = self.resolve_simple_name(simple_name)
        if not candidates:
            return None
        if len(candidates) == 1:
            return candidates[0]
        # Prefer DTO requests, then models, then components
        for preferred_segment in (".dto.instance.", ".dto.workflow.", ".dto.", ".model.", ".component."):
            for fqcn in candidates:
                if preferred_segment in fqcn:
                    return fqcn
        return candidates[0]

    def suggest_v2_import(self, bad_fqcn: str) -> str | None:
        simple = bad_fqcn.rsplit(".", 1)[-1]
        if bad_fqcn in V1_TO_V2_LISTENER_MAP:
            return V1_TO_V2_LISTENER_MAP[bad_fqcn]
        return self.preferred_fqcn_for_simple_name(simple)

    def get_bean_info(self, bean_name: str) -> JavaClassInfo | None:
        return self.bean_to_api_class.get(bean_name)

    def validate_bean_method(self, bean_name: str, method_name: str) -> tuple[bool, str | None]:
        info = self.bean_to_api_class.get(bean_name)
        if info is None:
            return True, None
        if not info.methods:
            return True, None
        if method_name in info.methods:
            return True, None
        # Allow standard Groovy/Java Object methods
        if method_name in {"toString", "equals", "hashCode", "getClass", "metaClass", "with", "tap"}:
            return True, None
        suggestion = COMMON_BEAN_METHOD_FIXES.get((bean_name, method_name))
        if not suggestion:
            lowered = method_name.lower()
            for candidate in sorted(info.methods):
                if lowered in candidate.lower() or candidate.lower() in lowered:
                    suggestion = candidate
                    break
        return False, suggestion

    def validate_builder_method(self, simple_name: str, method_name: str) -> tuple[bool, list[str]]:
        fqcn = self.preferred_fqcn_for_simple_name(simple_name)
        if not fqcn:
            return True, []
        info = self.v2_classes.get(fqcn)
        if not info or not info.builder_methods:
            return True, []
        if method_name in info.builder_methods or method_name in {"build", "but", "toString"}:
            return True, sorted(info.builder_methods)
        return False, sorted(info.builder_methods)

    def summary(self) -> dict[str, Any]:
        return {
            "v2JarLoaded": self.has_v2_jar,
            "sourceJars": self.source_jars,
            "v2PackageCount": len(self.v2_packages),
            "v2ClassCount": len(self.v2_classes),
            "v1ClassCount": len(self.v1_classes),
            "docPackageCount": len(self.doc_packages),
            "workflowApiBeans": sorted(self.bean_to_api_class.keys()),
            "builtInWorkflowBeans": sorted(WORKFLOW_BUILT_IN_BEANS.keys()),
            "v2Packages": sorted(self.v2_packages),
        }

    def render_prompt_reference(self, query: str = "", max_chars: int = 4500) -> str:
        tokens = {tok for tok in re.findall(r"[a-z][a-z0-9]{2,}", (query or "").lower())}
        lines = [
            "Authoritative Collibra Java API v2 Catalog (verified from dgc-core API v2 JAR & official package docs):",
            f"- Available injected workflow API beans: {', '.join(sorted(self.bean_to_api_class.keys()))}",
            f"- Built-in workflow beans/helpers: {', '.join(sorted(WORKFLOW_BUILT_IN_BEANS.keys()))}, string2Uuid(str), uuid2String(uuid)",
            "- Workflow namespace MUST be: targetNamespace=\"http://www.collibra.com/apiv2\"",
            "- Never import deprecated API v1 packages (com.collibra.dgc.core.component.*, com.collibra.dgc.core.dto.*, com.collibra.dgc.core.workflow.activiti.*).",
            "- Never use javax.mail/javax.servlet/javax.ws.rs/javax.xml.bind (Collibra 2024.02+ uses jakarta.*).",
            "",
            "Relevant API v2 Beans & DTO Builders:",
        ]
        scored_beans: list[tuple[int, str, JavaClassInfo]] = []
        for bean_name, info in self.bean_to_api_class.items():
            score = 0
            low_bean = bean_name.lower()
            for tok in tokens:
                if tok in low_bean or tok in info.fqcn.lower():
                    score += 6
                if any(tok in m.lower() for m in info.methods):
                    score += 2
            if bean_name in {"assetApi", "attributeApi", "relationApi", "responsibilityApi", "userApi", "workflowInstanceApi", "loggerApi"}:
                score += 1
            scored_beans.append((score, bean_name, info))
        scored_beans.sort(key=lambda item: (-item[0], item[1]))
        for _, bean_name, info in scored_beans[:10]:
            methods = ", ".join(sorted(info.methods)[:10])
            lines.append(f"- {bean_name} ({info.fqcn}): {methods}")

        scored_dtos: list[tuple[int, JavaClassInfo]] = []
        for fqcn, info in self.v2_classes.items():
            if not info.builder_methods:
                continue
            score = 0
            low = fqcn.lower()
            for tok in tokens:
                if tok in low:
                    score += 5
            if info.simple_name in {
                "AddAssetRequest",
                "ChangeAssetRequest",
                "FindAssetsRequest",
                "AddAttributeRequest",
                "AddRelationRequest",
                "FindRelationsRequest",
                "AddResponsibilityRequest",
                "FindResponsibilitiesRequest",
                "AddCommentRequest",
                "FindUsersRequest",
                "StartWorkflowInstancesRequest",
            }:
                score += 2
            if score > 0:
                scored_dtos.append((score, info))
        scored_dtos.sort(key=lambda item: (-item[0], item[1].simple_name))
        lines.append("")
        lines.append("Verified DTO Imports & Builder Methods:")
        for _, info in scored_dtos[:16]:
            bmethods = ", ".join(m for m in sorted(info.builder_methods) if m not in {"build", "but", "toString"})
            req = REQUIRED_BUILDER_FIELDS.get(info.simple_name)
            req_note = f" [required: {', '.join(req)}]" if req else ""
            lines.append(f"- import {info.fqcn} -> builder(): {bmethods}{req_note}")

        rendered = "\n".join(lines)
        return rendered[:max_chars]


def build_collibra_api_catalog(config: Settings = settings) -> CollibraApiCatalog:
    catalog = CollibraApiCatalog()
    jars_dir = config.paths.jars_dir
    if jars_dir.exists():
        for jar_path in sorted(jars_dir.glob("*.jar")):
            name_lower = jar_path.name.lower()
            if "apiv2" in name_lower or ("dgc-api" in name_lower and "v1" not in name_lower):
                _load_v2_jar(jar_path, catalog)
            elif "apiv1" in name_lower:
                _load_v1_jar(jar_path, catalog)
    _load_doc_packages(config, catalog)
    # Build injected workflow bean lookup from all com.collibra.dgc.core.api.component.*.*Api interfaces
    for fqcn, info in catalog.v2_classes.items():
        if ".component." in fqcn and info.simple_name.endswith("Api"):
            bean_name = info.simple_name[0].lower() + info.simple_name[1:]
            catalog.bean_to_api_class[bean_name] = info
    return catalog


@lru_cache(maxsize=4)
def _cached_catalog(jars_dir: str, docs_dir: str) -> CollibraApiCatalog:
    return build_collibra_api_catalog(settings)


def get_collibra_api_catalog(config: Settings = settings) -> CollibraApiCatalog:
    if config is settings:
        return _cached_catalog(str(config.paths.jars_dir), str(config.paths.docs_dir))
    return build_collibra_api_catalog(config)


def _load_v2_jar(jar_path: Path, catalog: CollibraApiCatalog) -> None:
    catalog.source_jars.append(jar_path.name)
    try:
        with zipfile.ZipFile(jar_path) as archive:
            names = archive.namelist()
            builders_by_parent: dict[str, dict[str, list[str]]] = {}
            for member in names:
                if not member.endswith(".class"):
                    continue
                if member.endswith("$Builder.class"):
                    parent_fqcn = member[: -len("$Builder.class")].replace("/", ".")
                    builders_by_parent[parent_fqcn] = _parse_public_methods(archive.read(member))
                    continue
                if "$" in member:
                    continue
                fqcn = member[:-6].replace("/", ".")
                package, _, simple_name = fqcn.rpartition(".")
                if not package:
                    continue
                methods = _parse_public_methods(archive.read(member))
                info = JavaClassInfo(
                    fqcn=fqcn,
                    package=package,
                    simple_name=simple_name,
                    methods=methods,
                    jar_source=jar_path.name,
                )
                catalog.v2_classes[fqcn] = info
                catalog.v2_packages.add(package)
                bucket = catalog.v2_by_simple_name.setdefault(simple_name, [])
                if fqcn not in bucket:
                    bucket.append(fqcn)
            for parent_fqcn, builder_methods in builders_by_parent.items():
                if parent_fqcn in catalog.v2_classes:
                    catalog.v2_classes[parent_fqcn].builder_methods = builder_methods
    except zipfile.BadZipFile:
        return


def _load_v1_jar(jar_path: Path, catalog: CollibraApiCatalog) -> None:
    catalog.source_jars.append(jar_path.name)
    try:
        with zipfile.ZipFile(jar_path) as archive:
            for member in archive.namelist():
                if not member.endswith(".class") or "$" in member:
                    continue
                fqcn = member[:-6].replace("/", ".")
                package, _, _ = fqcn.rpartition(".")
                if package:
                    catalog.v1_classes.add(fqcn)
                    catalog.v1_packages.add(package)
    except zipfile.BadZipFile:
        return


def _load_doc_packages(config: Settings, catalog: CollibraApiCatalog) -> None:
    docs_dir = config.paths.rag_official_docs_dir
    if not docs_dir.exists():
        return
    for md_file in docs_dir.glob("All_Packages_dgc-api*.md"):
        text = md_file.read_text(encoding="utf-8", errors="ignore")
        for match in re.finditer(r"\b(com\.collibra\.dgc\.core\.api(?:\.[a-z0-9_]+)+)\b", text):
            pkg = match.group(1)
            catalog.doc_packages.add(pkg)
            catalog.v2_packages.add(pkg)


def _parse_public_methods(data: bytes) -> dict[str, list[str]]:
    """Pure-Python JVM bytecode parser extracting public method names and descriptors."""
    methods: dict[str, list[str]] = {}
    if len(data) < 24 or data[:4] != b"\xca\xfe\xba\xbe":
        return methods
    try:
        pos = 8  # magic (4) + minor (2) + major (2)
        cp_count = struct.unpack_from(">H", data, pos)[0]
        pos += 2
        cp: list[Any] = [None] * cp_count
        idx = 1
        while idx < cp_count:
            tag = data[pos]
            pos += 1
            if tag == 1:  # CONSTANT_Utf8
                length = struct.unpack_from(">H", data, pos)[0]
                pos += 2
                cp[idx] = data[pos : pos + length].decode("utf-8", errors="replace")
                pos += length
            elif tag in (3, 4):  # Integer, Float
                pos += 4
            elif tag in (5, 6):  # Long, Double (occupy 2 slots)
                pos += 8
                idx += 1
            elif tag in (7, 8, 16, 19, 20):
                cp[idx] = struct.unpack_from(">H", data, pos)[0]
                pos += 2
            elif tag in (9, 10, 11, 12, 17, 18):
                pos += 4
            elif tag == 15:  # MethodHandle
                pos += 3
            else:
                return methods
            idx += 1
        pos += 6  # access_flags, this_class, super_class
        iface_count = struct.unpack_from(">H", data, pos)[0]
        pos += 2 + 2 * iface_count
        field_count = struct.unpack_from(">H", data, pos)[0]
        pos += 2
        for _ in range(field_count):
            pos += 6
            attr_count = struct.unpack_from(">H", data, pos)[0]
            pos += 2
            for _ in range(attr_count):
                attr_len = struct.unpack_from(">I", data, pos + 2)[0]
                pos += 6 + attr_len
        method_count = struct.unpack_from(">H", data, pos)[0]
        pos += 2
        for _ in range(method_count):
            access_flags, name_idx, desc_idx = struct.unpack_from(">HHH", data, pos)
            pos += 6
            attr_count = struct.unpack_from(">H", data, pos)[0]
            pos += 2
            for _ in range(attr_count):
                attr_len = struct.unpack_from(">I", data, pos + 2)[0]
                pos += 6 + attr_len
            name = cp[name_idx] if name_idx < cp_count else None
            desc = cp[desc_idx] if desc_idx < cp_count else None
            if (access_flags & 0x0001) and isinstance(name, str) and name not in {"<init>", "<clinit>"}:
                if not name.startswith("$") and not name.startswith("lambda$"):
                    methods.setdefault(name, []).append(str(desc or ""))
    except (struct.error, IndexError):
        return methods
    return methods
