"""Grounding check: does each evidence quote really appear in the circular?"""
import re
from difflib import SequenceMatcher


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", re.sub(r"\s+", " ", (s or "").lower())).strip()


def quote_found(quote: str, source: str, threshold: float = 0.85) -> bool:
    """True if the quote appears in the source exactly or almost exactly (PDF line breaks, punctuation)."""
    q, s = _norm(quote), _norm(source)
    if not q:
        return False
    if q in s:
        return True
    # slide a window of the quote's length over the source and keep the best match
    n, best = len(q), 0.0
    step = max(1, n // 4)
    for i in range(0, max(1, len(s) - n + 1), step):
        r = SequenceMatcher(None, q, s[i:i + n]).ratio()
        if r > best:
            best = r
            if best >= threshold:
                return True
    return False


def verify(brief: dict, source: str) -> dict:
    checked = total = 0
    for section in ("key_changes", "deadlines", "action_checklist"):
        for item in brief.get(section, []) or []:
            ok = quote_found(item.get("evidence", ""), source)
            item["evidence_verified"] = ok
            checked += ok
            total += 1
    brief["grounding"] = {"verified": checked, "total": total,
                          "rate": round(checked / total, 3) if total else None}
    return brief
