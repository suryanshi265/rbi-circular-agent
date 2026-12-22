"""Write the brief as Markdown and the checklist as an Excel tracker."""
import pandas as pd


def to_markdown(b: dict, source: str = "") -> str:
    tick = lambda x: "" if x.get("evidence_verified", True) else "  ⚠️ *evidence not found in circular, check manually*"
    lines = [f"# {b.get('title') or 'RBI circular'}", "",
             f"**Circular:** {b.get('circular_number') or 'n/a'}  ",
             f"**Issued:** {b.get('date_of_issue') or 'n/a'}  ",
             f"**Applies to:** {', '.join(b.get('applies_to') or []) or 'n/a'}  ",
             f"**Effective:** {b.get('effective_date') or 'not stated'}  "]
    if source:
        lines.append(f"**Source:** {source}  ")
    lines += ["", "## Summary", b.get("summary", ""), "", "## What changes"]
    lines += [f"- {c['change']}{tick(c)}" for c in b.get("key_changes", [])] or ["- None stated"]
    lines += ["", "## Deadlines"]
    lines += [f"- **{d.get('date')}**: {d.get('what')}{tick(d)}" for d in b.get("deadlines", [])] or ["- None stated"]
    lines += ["", "## Action checklist", "", "| # | Action | Owner |", "|---|---|---|"]
    lines += [f"| {i} | {a['action']}{tick(a)} | {a.get('owner', '')} |" for i, a in enumerate(b.get("action_checklist", []), 1)]
    if b.get("supersedes_or_amends"):
        lines += ["", "## Amends / supersedes"] + [f"- {x}" for x in b["supersedes_or_amends"]]
    g = b.get("grounding", {})
    lines += ["", f"*Evidence check: {g.get('verified')}/{g.get('total')} quotes found word for word in the circular.*"]
    if b.get("truncated_input"):
        lines.append("*Note: the circular was long and only the first part was analysed.*")
    return "\n".join(lines)


def checklist_frame(b: dict) -> pd.DataFrame:
    rows = [{"circular": b.get("circular_number"), "title": b.get("title"), "action": a.get("action"),
             "owner": a.get("owner"), "evidence": a.get("evidence"), "evidence_verified": a.get("evidence_verified"),
             "status": "Open"} for a in b.get("action_checklist", [])]
    return pd.DataFrame(rows)
