import os
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException
from openai import OpenAI

from a2a_protocol import A2ATaskRequest, A2ATaskResult, TaskResultPayload

app = FastAPI(title="Remote Agent (Researcher)")

_logs: list[str] = []


def _append_log(message: str) -> None:
    ts = datetime.now(timezone.utc).strftime("%H:%M:%S")
    _logs.append(f"`{ts}` {message}")


def _use_mock() -> bool:
    if os.getenv("MOCK_LLM", "").lower() == "true":
        return True
    return not os.getenv("OPENAI_API_KEY", "").strip()


def _research(description: str) -> str:
    if _use_mock():
        return (
            "1. 伏見稲荷大社（無料・早朝がおすすめ）\n"
            "   https://inari.jp/\n"
            "2. 清水寺（拝観料400円）\n"
            "   https://www.kiyomizudera.or.jp/\n"
            "3. 南禅寺 湯豆腐（昼 約3,000円）\n"
            "4. 錦市場（食べ歩き 予算2,000円程度）\n"
            "※モックモード: OPENAI_API_KEY 未設定のためサンプルデータを返しています。"
        )

    client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": (
                    "あなたは旅行リサーチャーAIです。"
                    "観光地とグルメを箇条書きで、各項目に参考URLを含めて回答してください。"
                ),
            },
            {"role": "user", "content": description},
        ],
        max_tokens=800,
    )
    return response.choices[0].message.content or ""


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "agent": "remote"}


@app.get("/logs")
def get_logs() -> dict[str, list[str]]:
    return {"logs": _logs}


@app.post("/task", response_model=A2ATaskResult)
def handle_task(request: A2ATaskRequest) -> A2ATaskResult:
    if request.message_type != "task_request":
        raise HTTPException(status_code=400, detail="message_type must be task_request")

    task_id = request.payload.task_id
    description = request.payload.description
    _append_log(f"**Local AgentからのA2Aタスクを受信:** {description[:80]}...")

    _append_log(f"**{description[:30]}...** について検索中...")
    try:
        result_data = _research(description)
        _append_log("**タスク完了、結果を返信**")
        return A2ATaskResult(
            sender_id="agent_remote",
            message_type="task_result",
            payload=TaskResultPayload(
                task_id=task_id,
                status="success",
                result_data=result_data,
            ),
        )
    except Exception as exc:
        _append_log(f"**エラー:** {exc}")
        return A2ATaskResult(
            sender_id="agent_remote",
            message_type="task_result",
            payload=TaskResultPayload(
                task_id=task_id,
                status="error",
                result_data=str(exc),
            ),
        )


def clear_logs() -> None:
    """Test helper."""
    _logs.clear()
