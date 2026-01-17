from fastapi.testclient import TestClient
from app.main import app


client = TestClient(app)

def test_wrapper_grief_routes_to_journal():
    payload = {
        "session_id": "s1",
        "vertical": "b2c",
        "user_input": "My father passed away and I can't stop crying",
        "memory_snapshot": {},
        "last_events": []
    }
    r = client.post("/v1/chat", json=payload)
    assert r.status_code == 200
    data = r.json()
    assert data["decision"]["user_state"] == "GRIEF_LOSS"
    tools = [a["tool"] for a in data["final_ui_actions"]]
    assert "JOURNAL_DUMP" in tools

def test_wrapper_resistance_no_tools():
    payload = {
        "session_id": "s2",
        "vertical": "b2c",
        "user_input": "Leave me alone",
        "last_events": [{"type": "RESISTANT"}],
        "memory_snapshot": {}
    }
    r = client.post("/v1/chat", json=payload)
    assert r.status_code == 200
    data = r.json()
    assert data["decision"]["response_mode"] in ["SILENCE", "TALK_ONLY"]
    assert len(data["final_ui_actions"]) == 0
