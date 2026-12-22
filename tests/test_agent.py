"""Tests run without any API key: the LLM call is replaced by a fake response."""
import json
from reglens import extract as ex, llm
from reglens.verify import verify, quote_found
from reglens.report import to_markdown, checklist_frame
from reglens.fetch import clean

TEXT = clean(open("tests/fixture_circular.txt", encoding="utf-8").read())

FAKE = {
    "circular_number": "RBI/2026-27/999", "date_of_issue": "2026-12-01", "title": "Customer grievance reporting",
    "applies_to": ["Commercial Banks", "Small Finance Banks"], "effective_date": "2027-04-01",
    "summary": "Banks must report digital complaints to the Board and resolve complaints within 30 days.",
    "key_changes": [{"change": "Quarterly Board reporting of digital complaints",
                     "evidence": "Banks shall report all customer complaints received through digital channels to the Board every quarter."}],
    "deadlines": [{"what": "Directions in force", "date": "2027-04-01",
                   "evidence": "These directions shall come into force from April 1, 2027."}],
    "action_checklist": [{"action": "Set up 30-day complaint resolution", "owner": "Operations",
                          "evidence": "Banks shall put in place a system to resolve complaints within 30 days of receipt."},
                         {"action": "Invented step", "owner": "IT",
                          "evidence": "Banks must migrate all servers to the cloud by June 2027."}],
    "supersedes_or_amends": [],
}


def test_parse_json_handles_code_fences():
    assert llm.parse_json('```json\n{"a": 1}\n```') == {"a": 1}


def test_quote_found_exact_and_fuzzy():
    assert quote_found("resolve complaints within 30 days of receipt", TEXT)
    assert quote_found("Banks shall put in place a system to resolve complaints within 30 days of receipt", TEXT)
    assert not quote_found("Banks must migrate all servers to the cloud by June 2027", TEXT)


def test_pipeline_flags_invented_evidence(monkeypatch):
    monkeypatch.setattr(llm, "complete_json", lambda prompt: json.loads(json.dumps(FAKE)))
    brief = verify(ex.extract(TEXT), TEXT)
    assert brief["grounding"] == {"verified": 3, "total": 4, "rate": 0.75}
    assert brief["action_checklist"][1]["evidence_verified"] is False
    md = to_markdown(brief)
    assert "evidence not found" in md and "Customer grievance reporting" in md
    assert len(checklist_frame(brief)) == 2
