"""Protocol safety validator for BioPrep Validator.

This is a *rule-based keyword matcher* over ``data/safety_rules.json``,
not an AI model — the function names and docstrings say so honestly.
It checks (a) whether any selected reagents are mutually incompatible
and (b) whether the draft protocol text describes a dangerous mixing
order (e.g. adding water to concentrated acid).

Severity levels come straight from the JSON: HIGH / MEDIUM / LOW.
Overall status is RED, YELLOW, ADVISORY, NO_RULE_MATCHES, or
NOT_ASSESSED. No status means a protocol is safe.
"""

from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

_DEFAULT_JSON = Path(__file__).resolve().parent.parent / "data" / "safety_rules.json"

_SEVERITIES = ("HIGH", "MEDIUM", "LOW")


def load_safety_rules(json_path: str | Path | None = None) -> dict:
    """Load ``safety_rules.json``.

    Returns ``{"incompatibility_rules": [...], "mixing_order_rules": [...]}``.
    Raises FileNotFoundError if the file does not exist, ValueError if
    it is not valid JSON with the expected top-level keys.
    """
    path = Path(json_path) if json_path is not None else _DEFAULT_JSON
    if not path.exists():
        raise FileNotFoundError(f"Safety rules file not found: {path}")
    with path.open(encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        raise ValueError("Safety rules JSON must be an object")
    for key in ("incompatibility_rules", "mixing_order_rules"):
        if key not in data or not isinstance(data[key], list):
            raise ValueError(f"Safety rules JSON is missing '{key}' list")
    seen_ids = set()
    for key in ("incompatibility_rules", "mixing_order_rules"):
        if not data[key]:
            raise ValueError(f"Safety rules JSON '{key}' must not be empty")
        for rule in data[key]:
            rid = rule.get("rule_id")
            if not rid or rid in seen_ids:
                raise ValueError(f"Duplicate or missing safety rule_id: {rid!r}")
            seen_ids.add(rid)
            if rule.get("severity") not in _SEVERITIES:
                raise ValueError(f"Invalid severity for {rid}: {rule.get('severity')!r}")
            if not rule.get("trigger_reagents") or not rule.get("warning_message") or not rule.get("mitigation_advice"):
                raise ValueError(f"Incomplete safety rule: {rid}")
    return {
        "incompatibility_rules": list(data["incompatibility_rules"]),
        "mixing_order_rules": list(data["mixing_order_rules"]),
    }


# ---------------------------------------------------------------------------
# Name matching (shared by the incompatibility checker)
# ---------------------------------------------------------------------------

def _normalise_name(name: str) -> str:
    """Lower-case, strip, collapse whitespace, remove punctuation noise."""
    text = str(name).lower().strip()
    text = re.sub(r"\s+", " ", text)
    return text


def _base_name(name: str) -> str:
    """Name without a parenthetical alias, e.g. 'sodium hypochlorite'."""
    return _normalise_name(re.sub(r"\([^)]*\)", "", str(name))).strip()


_ALIASES = {
    "bleach": "sodium hypochlorite",
    "naocl": "sodium hypochlorite",
    "hcl": "hydrochloric acid",
    "nan3": "sodium azide",
    "naoh": "sodium hydroxide",
    "aps": "ammonium persulfate",
    "etbr": "ethidium bromide",
    "β-mercaptoethanol": "beta-mercaptoethanol",
    "bme": "beta-mercaptoethanol",
    "ammonium hydroxide": "ammonia",
    "copper sulfate": "copper",
    "copper sulphate": "copper",
    "cuso4": "copper",
}


def _canonical_name(name: str) -> str:
    base = _base_name(name)
    return _ALIASES.get(base, base)


def _names_match(trigger: str, selected: str) -> bool:
    """Exact canonical-name or curated-alias match; never substring match."""
    return _canonical_name(trigger) == _canonical_name(selected)


def _make_alert(rule: dict, matched_reagents: list[str]) -> dict:
    """Build a standardised alert dict from a rule."""
    return {
        "rule_id": rule.get("rule_id"),
        "severity": rule.get("severity"),
        "warning_message": rule.get("warning_message"),
        "mitigation_advice": rule.get("mitigation_advice"),
        "trigger_reagents": list(rule.get("trigger_reagents") or []),
        "matched_reagents": list(matched_reagents),
    }


# ---------------------------------------------------------------------------
# Incompatibility check
# ---------------------------------------------------------------------------

def check_incompatibility(selected_reagents: list[str] | None) -> list[dict]:
    """Check selected reagents against the incompatibility rules.

    A rule fires when at least 2 of its trigger reagents are selected,
    or — for single-trigger rules — when that one reagent is selected.
    Matching is case-insensitive and alias-aware (see ``_names_match``).
    Returns a list of alert dicts (empty when nothing matches).
    """
    if not selected_reagents:
        return []
    selected = [str(r).strip() for r in selected_reagents if str(r).strip()]
    if not selected:
        return []
    rules = load_safety_rules()
    alerts: list[dict] = []
    for rule in rules["incompatibility_rules"]:
        triggers = rule.get("trigger_reagents") or []
        matched: list[str] = []
        satisfied = 0
        for trigger in triggers:
            hits = [sel for sel in selected if _names_match(trigger, sel)]
            if hits:
                satisfied += 1
                for hit in hits:
                    if hit not in matched:
                        matched.append(hit)
        needed = 1 if len(triggers) <= 1 else 2
        if satisfied >= needed:
            alerts.append(_make_alert(rule, matched))
    return alerts


# ---------------------------------------------------------------------------
# Mixing-order check (keyword / phrase matching over the protocol text)
# ---------------------------------------------------------------------------

# Each mixing-order rule maps to regexes that describe the *dangerous*
# direction only. Correct directions (e.g. 'add acid to water') must NOT
# match. Patterns are matched on lower-cased, whitespace-normalised text.
_MIXING_PATTERNS: dict[str, list[str]] = {
    "MIX-01": [
        r"\bwater\s+to\s+(concentrated\s+)?(acid|hcl|hydrochloric\s+acid)\b",
        r"\badd(?:ing)?\s+water\s+to\s+.*\bacid\b",
        r"\bpour(?:ing)?\s+water\s+(?:into|to|on(?:to)?)\s+.*\bacid\b",
        r"\bwater\s+into\s+(concentrated\s+)?acid\b",
        r"\badd(?:ing)?\s+water\s+into\s+(?:concentrated\s+)?(?:hcl|hydrochloric\s+acid|acid)\b",
    ],
    "MIX-02": [
        r"\bwater\s+to\s+(naoh|sodium\s+hydroxide)\b",
        r"\badd(?:ing)?\s+water\s+(?:to|into)\s+.*\b(?:naoh|sodium\s+hydroxide)\b",
        r"\bpour(?:ing)?\s+water\s+(?:onto|on)\s+(?:naoh|sodium\s+hydroxide)\b",
        r"\b(?:naoh|sodium\s+hydroxide)\b.{0,40}\bpellets?\b.{0,40}\b(?:too fast|quickly|all at once)\b",
        r"\badd(?:ing)?\s+(?:naoh|sodium\s+hydroxide)\s+pellets?\s+(?:too fast|quickly|all at once)\b",
    ],
    "MIX-03": [
        r"\benzyme\b.{0,40}\b(?:first|before\s+buffer)\b",
        r"\badd(?:ing)?\s+(?:lysozyme|proteinase\s*k|enzyme)\s+(?:first|before)\b",
        r"\b(?:lysozyme|proteinase\s*k)\s+(?:first|before\s+buffer)\b",
        r"\benzyme\s+before\s+buffer\b",
    ],
    "MIX-04": [
        r"\badd(?:ing)?\s+(?:temed|aps|ammonium\s+persulfate)\s+(?:first|before\s+(?:acrylamide|buffer|mix))\b",
        r"\b(?:temed|aps|ammonium\s+persulfate)\b.{0,30}\bbefore\s+(?:acrylamide|buffer|mix)\b",
        r"\badd(?:ing)?\s+ammonium\s+persulfate\s+first\b",
    ],
    "MIX-05": [
        r"\badd(?:ing)?\s+sds\s+(?:first|before)\b",
        r"\bshake\s+.{0,20}\bsds\b",
        r"\bsds\b.{0,30}\bbefore\s+(?:buffer|salts?)\b",
        r"\badd(?:ing)?\s+sds\s+before\s+.*\bdissolv",
    ],
    "MIX-06": [
        r"\badd(?:ing)?\s+ethanol\s+(?:first|before\s+(?:sodium\s+acetate|acetate))\b",
        r"\bethanol\s+before\s+(?:sodium\s+acetate|acetate)\b",
        r"\badd(?:ing)?\s+ethanol\s+before\s+.*\bacetate\b",
    ],
    "MIX-07": [
        r"\badd(?:ing)?\s+(?:hcl|hydrochloric\s+acid|acid)\s+before\s+tris\b",
        r"\b(?:hcl|hydrochloric\s+acid)\b.{0,30}\bbefore\s+tris\b",
        r"\btitrat\w*\s+before\s+dissolv",
    ],
    "MIX-08": [
        r"\badd(?:ing)?\s+edta\s+before\s+(?:mgcl2|magnesium)\b",
        r"\bedta\s+before\s+(?:mgcl2|magnesium\s+chloride)\b",
    ],
    "MIX-10": [
        r"\badd(?:ing)?\s+glycerol\s+(?:first|before)\b",
        r"\bglycerol\s+(?:first|before)\b",
    ],
    "MIX-11": [
        r"\badd(?:ing)?\s+(?:beta[-\s]?mercaptoethanol|dtt)\s+(?:first|before|early)\b",
        r"\bheat(?:ing)?\s+.{0,30}\b(?:dtt|beta[-\s]?mercaptoethanol)\b",
        r"\badd(?:ing)?\s+reducing\s+agent\s+(?:first|before|early)\b",
        r"\b(?:beta[-\s]?mercaptoethanol|dtt)\s+(?:first|before)\b",
    ],
    "MIX-12": [
        r"\badd(?:ing)?\s+(?:ethidium\s+bromide|etbr|sybr\s+safe|dye)\s+to\s+(?:boiling|hot)\s+agarose\b",
        r"\b(?:ethidium\s+bromide|etbr|sybr\s+safe)\b.{0,30}\bboiling\s+agarose\b",
        r"\bdye\s+to\s+boiling\s+agarose\b",
    ],
}


def check_mixing_order(protocol_text: str | None) -> list[dict]:
    """Detect dangerous mixing orders described in *protocol_text*.

    Rule-based keyword/phrase matching (lower-cased, whitespace
    normalised) — not an AI model. Returns a list of alert dicts,
    empty when the text is empty or describes no dangerous order.
    """
    if not protocol_text or not str(protocol_text).strip():
        return []
    raw_clauses = re.split(r"[.;\n]+", str(protocol_text).lower())
    clauses = []
    for clause in raw_clauses:
        clause = re.sub(r"\s+", " ", clause).strip()
        if not clause:
            continue
        if re.search(r"\b(never|do not|don't|avoid|must not)\b", clause):
            continue
        clauses.append(clause)
    text = " ".join(clauses)
    rules = load_safety_rules()
    by_id = {r.get("rule_id"): r for r in rules["mixing_order_rules"]}
    alerts: list[dict] = []
    for rule_id, patterns in _MIXING_PATTERNS.items():
        rule = by_id.get(rule_id)
        if rule is None:
            continue
        if any(re.search(p, clause) for clause in clauses for p in patterns):
            matched = [t for t in (rule.get("trigger_reagents") or []) if _normalise_name(t) in text]
            alerts.append(_make_alert(rule, matched))
    return alerts


# ---------------------------------------------------------------------------
# Combined validation + report
# ---------------------------------------------------------------------------

def validate_protocol(
    selected_reagents: list[str] | None,
    protocol_text: str | None,
) -> dict:
    """Validate reagents + protocol text together.

    Returns ``{"alerts": [...], "summary": {"HIGH": n, "MEDIUM": n,
    "LOW": n, "total": n}, "overall_status": "RED"/"YELLOW"/"GREEN",
    "safe": bool}``. Empty inputs give GREEN with 0 alerts.
    """
    selected = [str(r).strip() for r in (selected_reagents or []) if str(r).strip()]
    text = str(protocol_text or "").lower()
    recognised = []
    rules = load_safety_rules()
    names = {trigger for rule in rules["incompatibility_rules"] for trigger in rule["trigger_reagents"]}
    names.update(_ALIASES.keys())
    for name in sorted(names, key=len, reverse=True):
        if re.search(r"(?<![a-z0-9])" + re.escape(name.lower()) + r"(?![a-z0-9])", text):
            recognised.append(name)
    alerts = check_incompatibility(selected + recognised) + check_mixing_order(protocol_text)
    # De-duplicate by rule_id, keeping the first occurrence.
    seen: set[str] = set()
    unique: list[dict] = []
    for alert in alerts:
        rid = alert.get("rule_id")
        if rid in seen:
            continue
        seen.add(rid)
        unique.append(alert)
    summary = {"HIGH": 0, "MEDIUM": 0, "LOW": 0, "total": len(unique)}
    for alert in unique:
        sev = alert.get("severity")
        if sev in summary:
            summary[sev] += 1
    if not selected and not str(protocol_text or "").strip():
        overall = "NOT_ASSESSED"
    elif summary["HIGH"] > 0:
        overall = "RED"
    elif summary["MEDIUM"] > 0:
        overall = "YELLOW"
    elif summary["LOW"] > 0:
        overall = "ADVISORY"
    else:
        overall = "NO_RULE_MATCHES"
    return {
        "alerts": unique,
        "summary": summary,
        "overall_status": overall,
        "safe": False,
        "recognised_reagents": recognised,
    }


def generate_markdown_report(
    selected_reagents: list[str] | None,
    protocol_text: str | None,
    validation_result: dict | None = None,
) -> str:
    """Generate a downloadable Markdown protocol safety report.

    Includes title, date, selected reagents, protocol text, a per-severity
    summary, every alert with its mitigation advice, and a disclaimer
    that this is an aid, not a replacement for SDS / EHS assessment.
    """
    result = validation_result if validation_result is not None else validate_protocol(
        selected_reagents, protocol_text
    )
    summary = result.get("summary", {"HIGH": 0, "MEDIUM": 0, "LOW": 0, "total": 0})
    overall = result.get("overall_status", "NOT_ASSESSED")
    status_label = {"RED": "🔴 RED — STOP", "YELLOW": "🟡 YELLOW — REVIEW REQUIRED", "ADVISORY": "🔵 ADVISORY", "NO_RULE_MATCHES": "⚪ NO RULE MATCHES — SAFETY NOT ESTABLISHED", "NOT_ASSESSED": "⚪ NOT ASSESSED"}.get(
        overall, overall
    )
    reagents = [str(r).strip() for r in (selected_reagents or []) if str(r).strip()]
    lines: list[str] = []
    lines.append("# BioPrep Validator — Protocol Safety Report")
    lines.append("")
    lines.append(f"**Date:** {date.today().isoformat()}")
    lines.append(f"**Overall status:** {status_label}")
    lines.append("")
    lines.append("## Selected reagents")
    lines.append("")
    if reagents:
        for r in reagents:
            lines.append(f"- {r}")
    else:
        lines.append("_No reagents selected._")
    lines.append("")
    lines.append("## Draft protocol steps")
    lines.append("")
    lines.append(str(protocol_text).strip() if protocol_text and str(protocol_text).strip() else "_No protocol text provided._")
    lines.append("")
    lines.append("## Summary")
    lines.append("")
    lines.append(f"- HIGH alerts: {summary.get('HIGH', 0)}")
    lines.append(f"- MEDIUM alerts: {summary.get('MEDIUM', 0)}")
    lines.append(f"- LOW alerts: {summary.get('LOW', 0)}")
    lines.append(f"- Total alerts: {summary.get('total', 0)}")
    lines.append("")
    lines.append("## Alerts")
    lines.append("")
    alerts = result.get("alerts", [])
    if not alerts:
        lines.append("No matching warnings were found in the selected reagents and recognised protocol phrases. Chemical safety has not been established. Review the SDS and institutional procedures.")
    else:
        for alert in alerts:
            lines.append(f"### {alert.get('rule_id')} — {alert.get('severity')}")
            lines.append("")
            lines.append(f"**Warning:** {alert.get('warning_message')}")
            lines.append("")
            triggers = alert.get("trigger_reagents") or []
            if triggers:
                lines.append(f"**Trigger reagents:** {', '.join(triggers)}")
                lines.append("")
            matched = alert.get("matched_reagents") or []
            if matched:
                lines.append(f"**Matched in your selection/text:** {', '.join(matched)}")
                lines.append("")
            lines.append(f"**Mitigation:** {alert.get('mitigation_advice')}")
            lines.append("")
    lines.append("## Disclaimer")
    lines.append("")
    lines.append(
        "This report is a rule-based aid generated from BioPrep Validator's "
        "reagents database and safety rules. It is NOT a substitute for "
        "reading the Safety Data Sheet (SDS) for each reagent, your lab's "
        "standard operating procedures, or a formal EHS risk assessment. "
        "When in doubt, ask your supervisor or EHS officer before proceeding."
    )
    lines.append("")
    return "\n".join(lines)
