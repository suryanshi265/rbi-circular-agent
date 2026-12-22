"""Score the agent against hand-checked facts (eval/gold_labels.csv).

gold_labels.csv columns: url, circular_number, date_of_issue, effective_date, applies_to
(applies_to: entity types separated by ';'; effective_date: YYYY-MM-DD, 'immediate' or 'not stated')
"""
import glob
import json
import re
import pandas as pd

SYNONYMS = {
    "scheduled commercial banks": "commercial banks", "all commercial banks": "commercial banks",
    "banks": "commercial banks", "nbfc": "nbfcs", "non-banking financial companies": "nbfcs",
    "urban co-operative banks": "ucbs", "urban cooperative banks": "ucbs", "ucb": "ucbs",
    "small finance banks": "sfbs", "all banks": "all banks",
    "authorised dealers": "ad banks", "ad category-i banks": "ad banks", "authorised dealer category-i banks": "ad banks",
    "persons resident outside india": "prois", "persons resident outside india (prois)": "prois",
    "rural co-operative banks": "rcbs", "rural cooperative banks": "rcbs", "payments banks": "payments banks", "regional rural banks": "rrbs",
}


def norm_entity(e: str) -> str:
    e = re.sub(r"\s+", " ", e.lower().strip().replace("–", "-"))
    return SYNONYMS.get(e, e)


def norm_date(d) -> str:
    if d is None or (isinstance(d, float) and pd.isna(d)):
        return "not stated"
    d = str(d).lower()
    if "immediate" in d:
        return "immediate"
    if "gazette" in d:
        return "gazette"
    m = re.search(r"\d{4}-\d{2}-\d{2}", d)
    return m.group(0) if m else d.strip()


def norm_ref(r) -> str:
    return re.sub(r"[^a-z0-9]", "", str(r or "").lower())


def main():
    gold = pd.read_csv("eval/gold_labels.csv")
    preds = {}
    for p in glob.glob("outputs/*.json"):
        b = json.load(open(p, encoding="utf-8"))
        preds[b.get("source")] = b
    rows = []
    for _, g in gold.iterrows():
        b = preds.get(g["url"])
        if not b:
            continue
        ge = {norm_entity(x) for x in str(g["applies_to"]).split(";") if x.strip()}
        pe = {norm_entity(x) for x in b.get("applies_to") or []}
        gref, pref = norm_ref(g["circular_number"]), norm_ref(b.get("circular_number"))
        rows.append({
            "url": g["url"],
            "circular_number": bool(pref) and (gref in pref or pref in gref),
            "date_of_issue": norm_date(g["date_of_issue"]) == norm_date(b.get("date_of_issue")),
            "effective_date": norm_date(g["effective_date"]) == norm_date(b.get("effective_date")),
            "applies_to_recall": len(ge & pe) / len(ge) if ge else None,
            "applies_to_precision": len(ge & pe) / len(pe) if pe else None,
            "grounding_rate": b.get("grounding", {}).get("rate"),
        })
    res = pd.DataFrame(rows)
    if res.empty:
        print("No matching outputs. Run run.py --list eval/circulars.csv first.")
        return
    summary = {
        "circulars scored": len(res),
        "circular number correct": f"{res['circular_number'].mean():.0%}",
        "issue date correct": f"{res['date_of_issue'].mean():.0%}",
        "effective date correct": f"{res['effective_date'].mean():.0%}",
        "applies-to recall": f"{res['applies_to_recall'].mean():.0%}",
        "applies-to precision": f"{res['applies_to_precision'].mean():.0%}",
        "evidence quotes verified": f"{res['grounding_rate'].mean():.0%}",
    }
    for k, v in summary.items():
        print(f"{k:28s} {v}")
    res.to_csv("outputs/evaluation_detail.csv", index=False)
    pd.Series(summary).to_csv("outputs/evaluation_summary.csv", header=["value"])


if __name__ == "__main__":
    main()
