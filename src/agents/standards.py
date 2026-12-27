from __future__ import annotations

import re
from dataclasses import dataclass, field

from src.collibra.api_catalog import (
    COMMON_BEAN_METHOD_FIXES,
    DEPRECATED_JAVAX_EE_PREFIXES,
    REQUIRED_BUILDER_FIELDS,
    CollibraApiCatalog,
    get_collibra_api_catalog,
)


@dataclass(slots=True)
class StandardsIssue:
    code: str
    message: str
    severity: str = "error"


@dataclass(slots=True)
class GroovyStandardsReport:
    issues: list[StandardsIssue] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return not any(issue.severity == "error" for issue in self.issues)


class CollibraGroovyStandards:
    GENERIC_IMPORT_RE = re.compile(r"^\s*import\s+[\w.]+\.\*\s*;?\s*$", re.MULTILINE)
    IMPORT_RE = re.compile(r"^\s*import\s+(?:static\s+)?([\w.]+)\s*;?\s*$", re.MULTILINE)
    INVALID_UUID_IMPORT_RE = re.compile(
        r"^\s*import\s+(?!java\.util\.UUID\b)(?:uuid|UUID|[\w.]*\.uuid(?:\.[\w.*]+)?)\s*;?\s*$",
        re.MULTILINE | re.IGNORECASE,
    )
    JAVA_CLASS_WRAPPER_RE = re.compile(
        r"^\s*(?:public\s+)?class\s+\w+\b|public\s+static\s+void\s+main\s*\(",
        re.MULTILINE,
    )
    BEAN_CALL_RE = re.compile(r"\b([a-z][A-Za-z0-9]*Api)\s*\.\s*([A-Za-z_]\w*)\s*\(")
    BUILDER_CHAIN_RE = re.compile(
        r"\b([A-Z][A-Za-z0-9]*Request)\s*\.\s*builder\s*\(\s*\)((?:\s*\.\s*[A-Za-z_]\w*\s*\([^;{}]*?\))*)\s*\.\s*build\s*\(\s*\)",
        re.DOTALL,
    )
    DTO_USAGE_RE = re.compile(r"\b([A-Z][A-Za-z0-9]*(?:Request|Type|Mode|Status|EventType|Exclusivity))\s*\.\s*(?:builder\s*\(|[A-Z_][A-Za-z0-9_]*\b)")

    def __init__(self, catalog: CollibraApiCatalog | None = None) -> None:
        self._catalog = catalog

    @property
    def catalog(self) -> CollibraApiCatalog:
        if self._catalog is None:
            self._catalog = get_collibra_api_catalog()
        return self._catalog

    def lint(self, script: str) -> GroovyStandardsReport:
        issues: list[StandardsIssue] = []
        imports = self.IMPORT_RE.findall(script)
        imported_simple_names = {imp.rsplit(".", 1)[-1] for imp in imports}

        if self.JAVA_CLASS_WRAPPER_RE.search(script):
            issues.append(
                StandardsIssue(
                    "java_class_wrapper",
                    "Collibra script tasks must be Groovy snippets, not Java classes or public static main programs.",
                )
            )
        if self.INVALID_UUID_IMPORT_RE.search(script):
            issues.append(
                StandardsIssue(
                    "invalid_uuid_import",
                    "Collibra UUIDs are identifier values; do not import uuid packages. Use string2Uuid(...) when conversion is required.",
                )
            )
        if "com.collibra.dgc.core.api" in script and not imports:
            issues.append(
                StandardsIssue("missing_imports", "Collibra API classes are referenced without explicit imports.")
            )
        if self.GENERIC_IMPORT_RE.search(script):
            issues.append(
                StandardsIssue("generic_import", "Use explicit imports instead of package wildcard imports.")
            )

        # Validate imports against authoritative Collibra Java API v2 catalog & Jakarta EE rules
        catalog = self.catalog
        for imp in imports:
            if any(imp == prefix or imp.startswith(prefix + ".") for prefix in DEPRECATED_JAVAX_EE_PREFIXES):
                jakarta_alt = "jakarta" + imp[len("javax") :]
                issues.append(
                    StandardsIssue(
                        "deprecated_javax_ee_import",
                        f"Deprecated Javax EE import '{imp}' fails in Collibra 2024.02+ (Jakarta EE). Use '{jakarta_alt}' instead.",
                    )
                )
                continue
            if catalog.is_deprecated_v1_import(imp):
                suggestion = catalog.suggest_v2_import(imp)
                hint = f" Suggested API v2 import: '{suggestion}'." if suggestion else " Migrate to Collibra Java API v2."
                issues.append(
                    StandardsIssue(
                        "deprecated_api_v1_import",
                        f"Deprecated Collibra Java API v1 import '{imp}' is blocked in API v2 workflows (http://www.collibra.com/apiv2).{hint}",
                    )
                )
                continue
            if catalog.has_v2_jar and catalog.is_core_v2_namespace(imp) and not catalog.is_known_v2_class(imp):
                suggestion = catalog.suggest_v2_import(imp)
                hint = f" Did you mean '{suggestion}'?" if suggestion else " Verify class exists in Collibra Java API v2."
                issues.append(
                    StandardsIssue(
                        "unknown_collibra_api_class",
                        f"Collibra Java API v2 class '{imp}' was not found in the installed dgc-core API v2 JAR.{hint}",
                    )
                )

        # Check for Collibra API v2 DTOs used without explicit imports
        if catalog.has_v2_jar:
            for match in self.DTO_USAGE_RE.finditer(script):
                simple = match.group(1)
                if simple in imported_simple_names:
                    continue
                fqcn = catalog.preferred_fqcn_for_simple_name(simple)
                if fqcn and fqcn not in script:
                    issues.append(
                        StandardsIssue(
                            "missing_collibra_import",
                            f"Collibra API v2 type '{simple}' is used without an explicit import. Add 'import {fqcn}'.",
                        )
                    )

        # Validate method names called on injected Collibra API v2 workflow beans
        if catalog.has_v2_jar:
            for bean_name, method_name in self.BEAN_CALL_RE.findall(script):
                ok, suggestion = catalog.validate_bean_method(bean_name, method_name)
                if not ok:
                    hint = f" Use '{bean_name}.{suggestion}(...)' instead." if suggestion else ""
                    issues.append(
                        StandardsIssue(
                            "invalid_api_bean_method",
                            f"Method '{bean_name}.{method_name}(...)' does not exist on Collibra Java API v2 bean '{bean_name}'.{hint}",
                        )
                    )

        # Validate builder chains on known Collibra DTO requests (tracking paren depth so nested calls like .trim() are ignored)
        if catalog.has_v2_jar:
            for dto_name, called_methods in _extract_builder_chains(script):
                for method_name in called_methods:
                    ok, allowed = catalog.validate_builder_method(dto_name, method_name)
                    if not ok:
                        sample = ", ".join(allowed[:10])
                        issues.append(
                            StandardsIssue(
                                "invalid_builder_method",
                                f"Builder method '{dto_name}.builder().{method_name}(...)' is not valid in Collibra API v2. Available methods: {sample}.",
                            )
                        )
                required_fields = REQUIRED_BUILDER_FIELDS.get(dto_name, ())
                missing_req = [req for req in required_fields if req not in called_methods]
                if missing_req:
                    issues.append(
                        StandardsIssue(
                            "missing_required_builder_field",
                            f"{dto_name}.builder() is missing required Collibra field(s): {', '.join(missing_req)}.",
                            "warning",
                        )
                    )

        script_without_java_uuid_import = re.sub(r"(?m)^\s*import\s+java\.util\.UUID\s*;?\s*$", "", script)
        if "import java.util.UUID" in script and not re.search(
            r"\b(UUID\.|UUID[ \t]+[A-Za-z_]\w*)", script_without_java_uuid_import
        ):
            issues.append(
                StandardsIssue(
                    "unused_uuid_import",
                    "Avoid java.util.UUID imports unless the snippet actually declares UUID variables or calls UUID methods.",
                    "warning",
                )
            )
        if "UUID.fromString" in script:
            issues.append(
                StandardsIssue(
                    "java_uuid_conversion",
                    "Organization standards prefer Collibra workflow string2Uuid(...) conversion over UUID.fromString(...).",
                    "warning",
                )
            )
        if "execution.getVariable(" not in script and "execution.setVariable(" not in script:
            issues.append(
                StandardsIssue(
                    "no_process_variables",
                    "Script does not read or write workflow process variables; confirm this is intentional.",
                    "warning",
                )
            )
        if "println " in script or "System.out" in script:
            issues.append(
                StandardsIssue("stdout_logging", "Use Collibra workflow logging (loggerApi.info/warn) instead of stdout.", "warning")
            )
        return GroovyStandardsReport(issues)


def repair_collibra_groovy(script: str, catalog: CollibraApiCatalog | None = None) -> str:
    """Deterministically repair Collibra Groovy scripts using the authoritative API v2 catalog."""
    active_catalog = catalog or get_collibra_api_catalog()
    repaired = str(script or "").replace("\r\n", "\n").replace("\r", "\n").strip()
    repaired = re.sub(r"```(?:groovy|java|text)?\s*(.*?)```", r"\1", repaired, flags=re.DOTALL | re.IGNORECASE).strip()

    # Remove wildcard and bogus UUID imports
    repaired = re.sub(r"(?m)^\s*import\s+[\w.]+\.\*\s*;?\s*\n?", "", repaired)
    repaired = re.sub(
        r"(?m)^\s*import\s+(?:package\s+)?(?:uuid|UUID|[\w.]*\.uuid(?:\.[\w.*]+)?)\s*;?\s*\n?",
        "",
        repaired,
        flags=re.IGNORECASE,
    )
    repaired = re.sub(r"(?m)^\s*import\s+java\.util\.UUID\s*;?\s*\n?", "", repaired)

    # Convert Java UUID style to Collibra string2Uuid(...)
    repaired = repaired.replace("UUID.randomUUID()", "java.util.UUID.randomUUID()")
    repaired = re.sub(r"\bUUID\.fromString\s*\(", "string2Uuid(", repaired)
    repaired = re.sub(r"\bUUID\s+([A-Za-z_]\w*)\s*=", r"def \1 =", repaired)

    # Strip accidental Java class / main wrappers
    if re.search(r"(?m)^\s*(?:public\s+)?class\s+\w+\s*\{", repaired):
        repaired = re.sub(r"(?m)^\s*(?:public\s+)?class\s+\w+\s*\{\s*", "", repaired)
        repaired = re.sub(r"(?m)^\s*public\s+static\s+void\s+main\s*\([^)]*\)\s*\{\s*", "", repaired)
        while repaired.count("}") > repaired.count("{") and repaired.rstrip().endswith("}"):
            repaired = repaired.rstrip()[:-1].rstrip()

    # Migrate deprecated Javax EE imports -> Jakarta EE (Collibra 2024.02+)
    for prefix in DEPRECATED_JAVAX_EE_PREFIXES:
        jakarta_prefix = "jakarta" + prefix[len("javax") :]
        repaired = re.sub(
            rf"(?m)^(\s*import\s+){re.escape(prefix)}\b",
            rf"\1{jakarta_prefix}",
            repaired,
        )

    # Fix wrong / deprecated Collibra import package paths using the real API v2 JAR catalog
    if active_catalog.has_v2_jar:
        def _fix_import_line(match: re.Match[str]) -> str:
            prefix_kw = match.group(1)
            fqcn = match.group(2)
            if active_catalog.is_deprecated_v1_import(fqcn) or (
                active_catalog.is_core_v2_namespace(fqcn) and not active_catalog.is_known_v2_class(fqcn)
            ):
                suggestion = active_catalog.suggest_v2_import(fqcn)
                if suggestion:
                    return f"{prefix_kw}{suggestion}"
            return match.group(0)

        repaired = re.sub(
            r"(?m)^(\s*import\s+(?:static\s+)?)(com\.collibra\.[\w.]+)\s*;?\s*$",
            _fix_import_line,
            repaired,
        )

        # Fix common hallucinated API v2 bean method names
        for (bean_name, bad_method), good_method in COMMON_BEAN_METHOD_FIXES.items():
            repaired = re.sub(
                rf"\b{re.escape(bean_name)}\s*\.\s*{re.escape(bad_method)}\s*\(",
                f"{bean_name}.{good_method}(",
                repaired,
            )

        # Ensure AddResponsibilityRequest.builder() includes resourceType(...)
        def _fix_responsibility_builder(match: re.Match[str]) -> str:
            block = match.group(0)
            if ".resourceType(" in block:
                return block
            return block.replace(".build()", "\n        .resourceType(ResourceType.Asset)\n        .build()", 1)

        repaired = re.sub(
            r"AddResponsibilityRequest\s*\.\s*builder\s*\(\s*\)[^;{}]*?\.build\s*\(\s*\)",
            _fix_responsibility_builder,
            repaired,
            flags=re.DOTALL,
        )

        # Auto-add missing explicit imports for all known Collibra API v2 DTOs & models referenced in the script
        existing_imports = set(CollibraGroovyStandards.IMPORT_RE.findall(repaired))
        imported_simple = {imp.rsplit(".", 1)[-1] for imp in existing_imports}
        needed_imports: list[str] = []
        for match in CollibraGroovyStandards.DTO_USAGE_RE.finditer(repaired):
            simple = match.group(1)
            if simple in imported_simple:
                continue
            fqcn = active_catalog.preferred_fqcn_for_simple_name(simple)
            if fqcn and fqcn not in existing_imports and fqcn not in needed_imports:
                needed_imports.append(fqcn)
                imported_simple.add(simple)
        if needed_imports:
            repaired = _insert_imports(repaired, needed_imports)

    repaired = repaired.rstrip()
    if repaired and not repaired.lstrip().startswith("// #importFile NONE"):
        repaired = "// #importFile NONE\n" + repaired.lstrip()
    return repaired


def _extract_builder_chains(script: str) -> list[tuple[str, list[str]]]:
    """Extract (DtoRequestName, [top_level_chained_method_names]) respecting nested parentheses."""
    chains: list[tuple[str, list[str]]] = []
    start_re = re.compile(r"\b([A-Z][A-Za-z0-9]*Request)\s*\.\s*builder\s*\(\s*\)")
    length = len(script)
    for match in start_re.finditer(script):
        dto_name = match.group(1)
        pos = match.end()
        methods: list[str] = []
        while pos < length:
            # Skip whitespace & single-line comments
            while pos < length and script[pos].isspace():
                pos += 1
            if pos >= length or script[pos] != ".":
                break
            pos += 1
            while pos < length and script[pos].isspace():
                pos += 1
            m_id = re.match(r"([A-Za-z_]\w*)\s*\(", script[pos:])
            if not m_id:
                break
            method_name = m_id.group(1)
            pos += m_id.end()
            # Walk to matching closing parenthesis
            depth = 1
            in_quote: str | None = None
            escaped = False
            while pos < length and depth > 0:
                ch = script[pos]
                if escaped:
                    escaped = False
                elif ch == "\\":
                    escaped = True
                elif in_quote:
                    if ch == in_quote:
                        in_quote = None
                elif ch in ("'", '"'):
                    in_quote = ch
                elif ch == "(":
                    depth += 1
                elif ch == ")":
                    depth -= 1
                pos += 1
            if method_name == "build":
                chains.append((dto_name, methods))
                break
            methods.append(method_name)
    return chains


def _insert_imports(script: str, fqcns: list[str]) -> str:
    lines = script.splitlines()
    insert_at = 0
    if lines and lines[0].strip().startswith("// #importFile"):
        insert_at = 1
    while insert_at < len(lines) and lines[insert_at].strip().startswith("import "):
        insert_at += 1
    import_lines = [f"import {fqcn}" for fqcn in sorted(fqcns)]
    updated = lines[:insert_at] + import_lines + lines[insert_at:]
    return "\n".join(updated)
