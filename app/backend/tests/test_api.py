"""Inbox API end to end (PostgreSQL): views and counters, visibility of failed analyses, corrections with optimistic
concurrency and audit, corrections surviving re-analysis, reversible triage."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from mailflow_app.api import create_app
from mailflow_app.ingestion import ingest

from .conftest import drain


@pytest.fixture
def client(seeded, settings):
    with TestClient(create_app(settings)) as c:
        yield c


def _views(client):
    return {v["id"]: v for v in client.get("/api/views").json()}


def _ids(client, **params):
    return [m["external_id"] for m in client.get("/api/messages", params=params).json()["items"]]


def _by_ext(client, external_id):
    item = next(m for m in client.get("/api/messages").json()["items"] if m["external_id"] == external_id)
    return client.get(f"/api/messages/{item['id']}").json()


def test_views_and_counters(client):
    v = _views(client)
    assert v["tous"] == {"id": "tous", "label": "Tous les e-mails", "a_traiter": 18, "total": 18}
    assert (v["urgents"]["total"], v["devis"]["total"], v["arrets_valeur"]["total"]) == (3, 2, 2)
    assert (v["accords_irrevocables"]["total"], v["relances"]["total"], v["a_verifier"]["total"]) == (1, 2, 4)
    assert v["a_traiter"]["a_traiter"] == 18
    # multi-category messages count in each matching view, once in the total
    assert "MF-FICT-0004" in _ids(client, view="urgents") and "MF-FICT-0004" in _ids(client, view="relances")
    assert set(_ids(client, view="devis")) == {"MF-FICT-0001", "MF-FICT-0006"}


def test_failed_invalid_and_review_messages_stay_visible(client):
    everything = _ids(client, view="tous")
    assert len(everything) == 18 and {"MF-FICT-0012", "MF-FICT-0013"} <= set(everything)
    assert set(_ids(client, view="a_verifier")) == {"MF-FICT-0011", "MF-FICT-0012", "MF-FICT-0013", "MF-FICT-0015"}
    failed = _by_ext(client, "MF-FICT-0013")
    assert failed["analysis"]["status"] == "FAILED" and failed["analysis"]["error_code"] == "MOCK_PROVIDER_UNAVAILABLE"
    assert failed["priority"] is None and failed["body_text"].startswith("Bonjour")
    assert failed["review"]["reasons"] == [{"code": "ANALYSIS_FAILED", "label": "Échec de l'analyse automatique"}]
    invalid = _by_ext(client, "MF-FICT-0012")
    assert invalid["analysis"]["status"] == "INVALID" and invalid["priority"] is None
    assert invalid["analysis"]["hard_violations"] and invalid["original_prediction"]["primary_category_id"] == "CAT_INEXISTANTE"


def test_ordering_search_and_detail(client):
    ids = _ids(client)
    assert set(ids[:3]) == {"MF-FICT-0002", "MF-FICT-0004", "MF-FICT-0014"}  # P1 first
    assert _ids(client, q="fourrière") == ["MF-FICT-0002"]
    assert _ids(client, q="DOS-FICT-0142") == ["MF-FICT-0006", "MF-FICT-0001"]
    d = _by_ext(client, "MF-FICT-0015")
    assert d["review"]["required"] and d["review"]["reasons"][0]["code"] == "URGENCY_UNVERIFIED"
    assert any(e["field"] == "vehicle_immobilised" and e["verified"] for e in d["evidence"])
    assert d["facts"]["vehicle_immobilised"]["support"] == "ambiguous"
    assert d["summary_fr"] and d["attachment_count"] == 0
    att = _by_ext(client, "MF-FICT-0006")
    assert [a["filename"] for a in att["attachments"]] == ["devis_additif_0142.pdf", "carte_grise_0142.jpg"]


def test_pending_messages_are_listed_before_analysis(factory, settings, fixtures, provider, taxonomy):
    ingest(factory, fixtures[:2], max_attempts=3)
    with TestClient(create_app(settings)) as c:
        items = c.get("/api/messages").json()["items"]
        assert {m["analysis_status"] for m in items} == {"PENDING"} and len(items) == 2
        assert c.get("/api/views").json()[-1]["total"] == 2


def test_correction_with_optimistic_concurrency_audit_and_reanalysis(client, seeded, provider, taxonomy, settings):
    d = _by_ext(client, "MF-FICT-0001")
    mid, version = d["id"], d["version"]
    change = {"primary_category_id": "CAT_DEVIS", "category_ids": ["CAT_DEVIS", "CAT_DOCS_BASE"],
              "subcategory_ids": ["SUB_DEVIS_INITIAL", "SUB_CARTE_GRISE"], "priority": "P1"}
    r = client.patch(f"/api/messages/{mid}/classification", json={"version": version, "set": change})
    assert r.status_code == 200, r.text
    after = r.json()
    assert after["version"] == version + 1 and after["priority"] == "P1" and after["corrected"]
    assert after["automatic"]["priority"] == "P2" and after["corrections"]["priority"] == "P1"
    event = next(e for e in after["history"] if e["action"] == "CORRECTION")
    assert event["actor"] == "Testeur" and event["details"]["changes"]["priority"] == {"avant": "P2", "apres": "P1"}
    # stale version -> 409, nothing changed
    stale = client.patch(f"/api/messages/{mid}/classification", json={"version": version, "set": {"priority": "P4"}})
    assert stale.status_code == 409
    # invalid corrections -> 422
    bad = client.patch(f"/api/messages/{mid}/classification",
                       json={"version": after["version"], "set": {"subcategory_ids": ["SUB_ARRET_VALEURS"]}})
    assert bad.status_code == 422 and "catégorie" in bad.json()["detail"]
    assert client.patch(f"/api/messages/{mid}/classification",
                        json={"version": after["version"], "set": {"priority": "P9"}}).status_code == 422
    assert "MF-FICT-0001" in _ids(client, view="urgents")
    # automatic re-analysis: new run stored, original kept, human correction still effective
    assert client.post(f"/api/messages/{mid}/reanalyse").status_code == 200
    drain(seeded, provider, taxonomy, settings)
    again = client.get(f"/api/messages/{mid}").json()
    assert len(again["runs"]) == 2 and again["priority"] == "P1" and again["automatic"]["priority"] == "P2"
    assert again["category_ids"] == ["CAT_DEVIS", "CAT_DOCS_BASE"] and again["original_prediction"]
    # explicit revert to automatic
    reverted = client.patch(f"/api/messages/{mid}/classification",
                            json={"version": again["version"], "revert": ["priority"]}).json()
    assert reverted["priority"] == "P2" and "priority" not in reverted["corrections"]


def test_marking_reviewed_removes_it_from_a_verifier(client):
    d = _by_ext(client, "MF-FICT-0011")
    r = client.patch(f"/api/messages/{d['id']}/classification",
                     json={"version": d["version"], "set": {"review_required": False}})
    assert r.status_code == 200 and not r.json()["review"]["required"]
    assert "MF-FICT-0011" not in _ids(client, view="a_verifier") and "MF-FICT-0011" in _ids(client)


def test_triage_is_reversible_audited_and_never_hides_the_message(client):
    d = _by_ext(client, "MF-FICT-0007")
    mid = d["id"]
    r = client.post(f"/api/messages/{mid}/triage", json={"version": d["version"], "state": "TRIE"})
    assert r.status_code == 200 and r.json()["triage_state"] == "TRIE"
    v = _views(client)
    assert v["tous"]["a_traiter"] == 17 and v["tous"]["total"] == 18
    assert "MF-FICT-0007" in _ids(client) and "MF-FICT-0007" not in _ids(client, view="a_traiter")
    assert _ids(client, state="TRIE") == ["MF-FICT-0007"]
    assert client.post(f"/api/messages/{mid}/triage",
                       json={"version": d["version"], "state": "A_TRAITER"}).status_code == 409
    back = client.post(f"/api/messages/{mid}/triage", json={"version": r.json()["version"], "state": "A_TRAITER"})
    assert back.status_code == 200 and back.json()["triage_state"] == "A_TRAITER"
    actions = [(e["action"], e["details"]["apres"]) for e in back.json()["history"] if e["action"] == "TRIAGE"]
    assert actions == [("TRIAGE", "A_TRAITER"), ("TRIAGE", "TRIE")]
    assert client.post(f"/api/messages/{mid}/triage",
                       json={"version": back.json()["version"], "state": "ARCHIVE"}).status_code == 422
    assert _views(client)["tous"]["a_traiter"] == 18
