"""Optional language-model summary: grounding check, gating, persistence, failure handling."""
import pytest

from app.config import settings
from app.services import llm

NOTE = "Patient in bed four. Heart rate 118, oxygen saturation 90 percent. Give ceftriaxone 1 g IV at 10 pm."


@pytest.fixture()
def llm_on():
    settings.llm_enabled = True
    yield
    settings.llm_enabled = False
    llm.set_generator(None)


def test_grounding_flags_invented_numbers():
    assert llm.check_grounding("Heart rate 118.", NOTE) == []
    w = llm.check_grounding("Heart rate 118 and temperature 39.", NOTE)
    assert len(w) == 1 and "39" in w[0]


def test_disabled_by_default(client, nurse):
    assert client.get("/api/ai-summary/status", headers=nurse).json()["enabled"] is False
    assert client.post("/api/ai-summary", json={"transcript": NOTE}, headers=nurse).status_code == 503


def test_summary_endpoint_with_stub(client, nurse, llm_on):
    llm.set_generator(lambda t: "Heart rate 118, saturation 90. Temperature 39 recorded.")
    r = client.post("/api/ai-summary", json={"transcript": NOTE}, headers=nurse)
    assert r.status_code == 200
    assert r.json()["summary"].startswith("Heart rate 118")
    assert any("39" in w for w in r.json()["warnings"])


def test_doctor_cannot_generate(client, doctor, llm_on):
    assert client.post("/api/ai-summary", json={"transcript": NOTE}, headers=doctor).status_code == 403


def test_unreachable_model_gives_readable_503(client, nurse, llm_on):
    def boom(_):
        raise llm.LLMUnavailable("Could not reach the language model")
    llm.set_generator(boom)
    r = client.post("/api/ai-summary", json={"transcript": NOTE}, headers=nurse)
    assert r.status_code == 503 and "language model" in r.json()["detail"]


def test_reviewed_summary_is_saved_with_handoff(client, nurse, db):
    pid = client.get("/api/patients", headers=nurse).json()[0]["id"]
    r = client.post(f"/api/patients/{pid}/handoffs", headers=nurse,
                    data={"transcript": NOTE, "ai_summary": "Short reviewed summary.", "ai_model": "llama3.2:3b"})
    assert r.status_code == 201
    assert r.json()["ai_summary"] == "Short reviewed summary." and r.json()["ai_model"] == "llama3.2:3b"
    # without a summary nothing AI-related is stored
    r2 = client.post(f"/api/patients/{pid}/handoffs", headers=nurse, data={"transcript": NOTE, "ai_model": "x"})
    assert r2.json()["ai_summary"] == "" and r2.json()["ai_model"] == ""
