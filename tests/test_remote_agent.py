from fastapi.testclient import TestClient


def test_logs_empty(remote_client: TestClient):
    assert remote_client.get("/logs").json() == {"logs": []}


def test_task_success(remote_client: TestClient):
    payload = {
        "sender_id": "agent_local",
        "message_type": "task_request",
        "payload": {
            "task_id": "req-001",
            "description": "京都の観光地とグルメ",
            "requirements": ["箇条書きであること"],
        },
    }
    response = remote_client.post("/task", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["message_type"] == "task_result"
    assert body["payload"]["status"] == "success"
    assert "伏見稲荷" in body["payload"]["result_data"]

    logs = remote_client.get("/logs").json()["logs"]
    assert len(logs) >= 3
    assert any("A2Aタスクを受信" in log for log in logs)


def test_task_invalid_type(remote_client: TestClient):
    payload = {
        "sender_id": "agent_local",
        "message_type": "task_result",
        "payload": {
            "task_id": "req-002",
            "description": "invalid",
            "requirements": [],
        },
    }
    response = remote_client.post("/task", json=payload)
    assert response.status_code == 422
