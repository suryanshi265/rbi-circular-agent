"""Summarise one or more RBI circulars into compliance briefs.

Examples:
    python run.py https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=12345
    python run.py --list eval/circulars.csv          # runs every URL in the 'url' column
"""
import argparse
import json
import os
import re
import time
import pandas as pd
from reglens.fetch import load
from reglens.extract import extract
from reglens.verify import verify
from reglens.report import to_markdown, checklist_frame


def slug(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "_", s)[-60:].strip("_")


def process(source: str, out: str) -> dict:
    text = load(source)
    brief = verify(extract(text), text)
    brief["source"] = source
    name = slug(source)
    with open(os.path.join(out, f"{name}.json"), "w", encoding="utf-8") as f:
        json.dump(brief, f, indent=2, ensure_ascii=False)
    with open(os.path.join(out, f"{name}.md"), "w", encoding="utf-8") as f:
        f.write(to_markdown(brief, source))
    return brief


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sources", nargs="*")
    ap.add_argument("--list", help="CSV with a 'url' column")
    ap.add_argument("--out", default="outputs")
    ap.add_argument("--pause", type=float, default=5, help="seconds between calls (free-tier friendly)")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    sources = list(a.sources)
    if a.list:
        sources += pd.read_csv(a.list)["url"].dropna().tolist()
    briefs = []
    for i, s in enumerate(sources, 1):
        print(f"[{i}/{len(sources)}] {s}")
        try:
            b = process(s, a.out)
            g = b["grounding"]
            print(f"   -> {b.get('title')} | evidence verified {g['verified']}/{g['total']}")
            briefs.append(b)
        except Exception as e:
            print(f"   !! failed: {e}")
        time.sleep(a.pause)
    if briefs:
        pd.concat([checklist_frame(b) for b in briefs]).to_excel(os.path.join(a.out, "compliance_tracker.xlsx"), index=False)
        print(f"Saved {len(briefs)} briefs and compliance_tracker.xlsx to {a.out}/")


if __name__ == "__main__":
    main()
