from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from src.workflow.bpmn import BpmnModel, SequenceFlow
from src.workflow.form import FormModel


@dataclass(slots=True)
class SimulationStep:
    node_id: str
    node_type: str
    name: str
    status: str
    detail: str


@dataclass(slots=True)
class SimulationResult:
    steps: list[SimulationStep] = field(default_factory=list)
    variables: dict[str, Any] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)


class WorkflowSimulator:
    def simulate(
        self,
        model: BpmnModel,
        forms: list[FormModel] | None = None,
        variables: dict[str, Any] | None = None,
        max_steps: int = 100,
    ) -> SimulationResult:
        forms_by_key = {form.key: form for form in (forms or [])}
        state: dict[str, Any] = {}
        # Seed startEvent configuration variable defaults
        for node in model.nodes:
            if node.type == "startEvent":
                for prop in getattr(node, "form_properties", []) or []:
                    if prop.default not in (None, ""):
                        state.setdefault(prop.id, prop.default)
        state.update(variables or {})
        result = SimulationResult(variables=state)
        errors = model.validate()
        if errors:
            result.errors.extend(errors)
            return result
        current = next(node for node in model.nodes if node.type == "startEvent")
        visited = 0
        while visited < max_steps:
            visited += 1
            detail = ""
            status = "completed"
            if current.type == "userTask" and current.form_key:
                form = forms_by_key.get(current.form_key)
                if form:
                    missing = [f.id for f in form.fields if f.required and f.id not in state]
                    status = "waiting" if missing else "completed"
                    detail = f"Form {form.name}; missing required: {', '.join(missing) or 'none'}"
                    for f in form.fields:
                        if f.default is not None:
                            state.setdefault(f.id, f.default)
                else:
                    status = "error"
                    detail = f"Missing form {current.form_key}"
                    result.errors.append(detail)
            elif current.type == "scriptTask":
                detail = "Groovy script would execute in Collibra workflow context."
            elif current.type == "serviceTask":
                detail = "Service/API task would execute asynchronously when configured."
            elif current.type == "callActivity":
                called = (current.properties or {}).get("calledElement", "subworkflow")
                detail = f"Call activity invokes child workflow '{called}'."
            result.steps.append(
                SimulationStep(
                    node_id=current.id,
                    node_type=current.type,
                    name=current.name,
                    status=status,
                    detail=detail,
                )
            )
            if current.type == "endEvent" or status in {"error", "waiting"}:
                return result
            outgoing = [flow for flow in model.flows if flow.source_ref == current.id]
            if not outgoing:
                result.errors.append(f"No outgoing sequence flow from {current.id}.")
                return result
            chosen = _choose_flow(outgoing, state)
            if chosen is None:
                result.errors.append(f"No outgoing sequence flow matched at {current.id}.")
                return result
            next_node = model.find_node(chosen.target_ref)
            if next_node is None:
                result.errors.append(f"Sequence flow {chosen.id} points to missing node {chosen.target_ref}.")
                return result
            current = next_node
        result.errors.append(f"Simulation exceeded max_steps={max_steps}; possible cycle.")
        return result


def _choose_flow(flows: list[SequenceFlow], state: dict[str, Any]) -> SequenceFlow | None:
    """Flowable-accurate gateway routing: evaluate conditional flows first, then unconditional, then default."""
    if len(flows) == 1:
        return flows[0]
    default_flows = [f for f in flows if f.is_default]
    non_default = [f for f in flows if not f.is_default]

    # 1. Check conditional non-default flows first
    for flow in non_default:
        if flow.condition and _condition_matches(flow.condition, state):
            return flow
    # 2. Check unconditional non-default flows
    for flow in non_default:
        if not flow.condition:
            return flow
    # 3. Check default flow (if default also has a condition, honor it or fall back)
    if default_flows:
        return default_flows[0]
    # 4. Fallback to first flow so simulation can progress if variables weren't supplied
    return flows[0]


def _condition_matches(condition: str, state: dict[str, Any]) -> bool:
    expression = condition.strip()
    if expression.startswith("${") and expression.endswith("}"):
        expression = expression[2:-1].strip()
    if not expression:
        return True
    return _eval_juel_or(expression, state)


def _eval_juel_or(expr: str, state: dict[str, Any]) -> bool:
    parts = _split_top_level(expr, "||")
    if len(parts) > 1:
        return any(_eval_juel_and(part, state) for part in parts)
    parts = _split_word_op(expr, "or")
    if len(parts) > 1:
        return any(_eval_juel_and(part, state) for part in parts)
    return _eval_juel_and(expr, state)


def _eval_juel_and(expr: str, state: dict[str, Any]) -> bool:
    parts = _split_top_level(expr, "&&")
    if len(parts) > 1:
        return all(_eval_juel_atom(part, state) for part in parts)
    parts = _split_word_op(expr, "and")
    if len(parts) > 1:
        return all(_eval_juel_atom(part, state) for part in parts)
    return _eval_juel_atom(expr, state)


def _eval_juel_atom(expr: str, state: dict[str, Any]) -> bool:
    text = expr.strip()
    while text.startswith("(") and text.endswith(")") and _parens_wrap_whole(text):
        text = text[1:-1].strip()
    if text.startswith("!") and not text.startswith("!="):
        return not _eval_juel_atom(text[1:].strip(), state)
    if text.lower().startswith("not "):
        return not _eval_juel_atom(text[4:].strip(), state)

    # vars:equals(varName, 'literal')
    m_vars = re.fullmatch(r"vars:equals\s*\(\s*([A-Za-z_]\w*)\s*,\s*['\"]([^'\"]*)['\"]\s*\)", text)
    if m_vars:
        return _norm_str(state.get(m_vars.group(1))) == m_vars.group(2)

    # 'literal'.equals(var) or var.equals('literal')
    m_eq1 = re.fullmatch(r"['\"]([^'\"]*)['\"]\s*\.equals\(\s*([A-Za-z_][\w.]*)\s*\)", text)
    if m_eq1:
        return _norm_str(_lookup(state, m_eq1.group(2))) == m_eq1.group(1)
    m_eq2 = re.fullmatch(r"([A-Za-z_][\w.]*)\s*\.equals\(\s*['\"]([^'\"]*)['\"]\s*\)", text)
    if m_eq2:
        return _norm_str(_lookup(state, m_eq2.group(1))) == m_eq2.group(2)

    for operator in ("==", "!=", ">=", "<=", ">", "<"):
        idx = _find_operator(text, operator)
        if idx >= 0:
            left_raw = text[:idx].strip()
            right_raw = text[idx + len(operator) :].strip()
            left_val = _resolve_operand(left_raw, state)
            right_val = _resolve_operand(right_raw, state)
            if operator == "==":
                return _juel_equals(left_val, right_val)
            if operator == "!=":
                return not _juel_equals(left_val, right_val)
            try:
                lf, rf = float(left_val), float(right_val)
                if operator == ">=":
                    return lf >= rf
                if operator == "<=":
                    return lf <= rf
                if operator == ">":
                    return lf > rf
                if operator == "<":
                    return lf < rf
            except (TypeError, ValueError):
                return False

    val = _resolve_operand(text, state)
    if isinstance(val, str):
        return val.lower() not in {"", "false", "0", "null", "none"}
    return bool(val)


def _resolve_operand(token: str, state: dict[str, Any]) -> Any:
    raw = token.strip()
    if (raw.startswith("'") and raw.endswith("'")) or (raw.startswith('"') and raw.endswith('"')):
        return raw[1:-1]
    if raw.lower() == "true":
        return True
    if raw.lower() == "false":
        return False
    if raw.lower() == "null":
        return None
    try:
        return int(raw) if "." not in raw else float(raw)
    except ValueError:
        pass
    return _lookup(state, raw)


def _lookup(state: dict[str, Any], key: str) -> Any:
    if key in state:
        return state[key]
    parts = key.split(".")
    cur: Any = state
    for part in parts:
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return None
    return cur


def _juel_equals(left: Any, right: Any) -> bool:
    if left == right:
        return True
    if isinstance(left, bool) or isinstance(right, bool):
        return _to_bool_str(left) == _to_bool_str(right)
    if left is None or right is None:
        return left is None and right is None
    return str(left) == str(right)


def _to_bool_str(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value).strip().lower()


def _norm_str(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def _split_top_level(expr: str, sep: str) -> list[str]:
    parts: list[str] = []
    depth = 0
    in_quote: str | None = None
    start = 0
    i = 0
    while i < len(expr):
        ch = expr[i]
        if in_quote:
            if ch == in_quote:
                in_quote = None
        elif ch in ("'", '"'):
            in_quote = ch
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth = max(0, depth - 1)
        elif depth == 0 and expr[i : i + len(sep)] == sep:
            parts.append(expr[start:i].strip())
            i += len(sep)
            start = i
            continue
        i += 1
    parts.append(expr[start:].strip())
    return parts


def _split_word_op(expr: str, word: str) -> list[str]:
    return _split_top_level(expr, f" {word} ")


def _find_operator(expr: str, op: str) -> int:
    depth = 0
    in_quote: str | None = None
    i = 0
    while i < len(expr):
        ch = expr[i]
        if in_quote:
            if ch == in_quote:
                in_quote = None
        elif ch in ("'", '"'):
            in_quote = ch
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth = max(0, depth - 1)
        elif depth == 0 and expr[i : i + len(op)] == op:
            if op in (">", "<") and i + 1 < len(expr) and expr[i + 1] == "=":
                i += 2
                continue
            return i
        i += 1
    return -1


def _parens_wrap_whole(text: str) -> bool:
    depth = 0
    for idx, ch in enumerate(text):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0 and idx < len(text) - 1:
                return False
    return depth == 0
