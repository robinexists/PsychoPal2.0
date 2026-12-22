"""Preclinical (animal / in vitro) papers rank below human studies; buzzed ones that miss the cut come back."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pytest
from psychopal import scoring, extras, chatter

def rec(title, abstract=""):
    return {"title": title, "abstract": abstract, "venue": "", "groups": set(), "source": "pubmed", "authors": [], "pubtypes": [],
            "date": "2026-12-18", "sources": ["pubmed"]}

@pytest.mark.parametrize("title,abstract,pre", [
    ("Psilocybin increases dendritic spine density in mouse frontal cortex", "", True),
    ("Microglia drive stress-induced anxiety", "Male C57BL/6 mice underwent chronic stress. Mice showed microglial activation and in vitro assays confirmed it.", True),
    ("Psilocybin for treatment-resistant depression: a randomised trial", "Patients received psilocybin; participants improved. Mouse work had suggested this.", False),
    ("Ketamine and EEG complexity in healthy volunteers", "Twenty healthy volunteers received ketamine.", False),
    ("Inflammation and depression in a population cohort", "In a cohort of 5000 people, CRP predicted depression; rodent studies agree.", False),
])
def test_is_preclinical(title, abstract, pre):
    assert scoring.is_preclinical(rec(title, abstract)) is pre

def test_preclinical_ranks_lower():
    cfg, prof = scoring.load_config(), scoring.Profile(["x"])
    a = "Psilocybin increased dendritic spine density in the frontal cortex and reduced depressive-like behaviour."
    human = scoring.score_record(cfg, rec("Psilocybin and frontal plasticity in patients", a.replace("behaviour", "symptoms in patients")), prof)
    mouse = scoring.score_record(cfg, rec("Psilocybin and frontal plasticity in mice", a), prof)
    assert mouse["parts"].get("preclinical") == cfg["scoring"]["preclinical_penalty"] < 0 and "preclinical" not in human["parts"]
    assert mouse["stream"] == "psychedelics"

def test_buzzed_preclinical_papers_come_back(monkeypatch):
    def fake(c, since, errors):
        n = {"a": 5, "b": 0, "c": 1}[c["id"]]
        return {"buzz": n, "bsky_human_posters": n, "hn": [], "bsky_posts": []}
    monkeypatch.setattr(chatter, "check", fake)
    reserve = [{"id": i, "title": i, "stream": "psychedelics"} for i in "abc"]
    out, st = extras.buzz_preclinical(reserve, "2026-12-14", {"preclinical_buzz_max": 3, "preclinical_buzz_min_posts": 2})
    assert [c["id"] for c in out] == ["a"] and out[0]["reason"] == "BEING DISCUSSED" and st["checked"] == 3

def test_rodent_behaviour_terms_and_dataset_deposits():
    assert scoring.is_preclinical(rec("Maternal glucocorticoid exposure induces long-lasting depression-like behaviour", "Offspring of dams showed despair."))
    cfg, prof = scoring.load_config(), scoring.Profile(["x"])
    s = scoring.score_record(cfg, rec('Replication data for: "Psilocybin as a fast-acting antidepressant"', "Data set."), prof)
    assert s["parts"].get("repository") == cfg["scoring"]["repository_penalty"]
