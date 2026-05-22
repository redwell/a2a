from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

REMOTE_RESULT = {
    "sender_id": "agent_remote",
    "message_type": "task_result",
    "payload": {
        "task_id": "req-mock",
        "status": "success",
        "result_data": "1. 清水寺\n2. 湯豆腐",
    },
}


def test_logs_empty(local_client):
    client, _ = local_client
    assert client.get("/logs").json() == {"logs": []}


@patch("local_main.httpx.Client")
def test_chat_accepts_and_processes(mock_client_cls: MagicMock, local_client):
    client, _ = local_client
    mock_response = MagicMock()
    mock_response.json.return_value = REMOTE_RESULT
    mock_response.raise_for_status = MagicMock()
    mock_client = MagicMock()
    mock_client.__enter__.return_value = mock_client
    mock_client.post.return_value = mock_response
    mock_client_cls.return_value = mock_client

    response = client.post("/chat", json={"message": "予算5万円で京都1泊2日"})
    assert response.status_code == 202
    assert response.json()["status"] == "accepted"

    logs = client.get("/logs").json()["logs"]
    assert any("ユーザーからの依頼を受信" in log for log in logs)
    assert any("リモートエージェントにタスクを依頼" in log for log in logs)

    reply = client.get("/reply").json()
    assert reply["reply"] is not None
    assert "旅行プラン" in reply["reply"]
