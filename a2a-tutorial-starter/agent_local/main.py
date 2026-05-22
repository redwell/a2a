import os
import uuid
from datetime import datetime, timezone

import httpx
from fastapi import BackgroundTasks, FastAPI
from openai import OpenAI
from pydantic import BaseModel

from a2a_protocol import A2ATaskRequest, TaskRequestPayload

app = FastAPI(title="Local Agent (Planner)")

_logs: list[str] = []
_latest_reply: str | None = None
_processing: bool = False

REMOTE_AGENT_URL = os.getenv("REMOTE_AGENT_URL", "http://remote-agent:8002")


def _append_log(message: str) -> None:
    ts = datetime.now(timezone.utc).strftime("%H:%M:%S")
    _logs.append(f"`{ts}` {message}")


def _use_mock() -> bool:
    if os.getenv("MOCK_LLM", "").lower() == "true":
        return True
    return not os.getenv("OPENAI_API_KEY", "").strip()


class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    status: str
    detail: str


def _extract_research_task(user_message: str) -> str:
    if _use_mock():
        return (
            f"{user_message} に関する観光地とグルメ情報を"
            "箇条書きでリストアップしてください。各項目にURLを含めてください。"
        )

    client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": (
                    "旅行プランナーAIです。ユーザーの依頼から、"
                    "リサーチャーに依頼する1文のタスク説明だけを出力してください。"
                ),
            },
            {"role": "user", "content": user_message},
        ],
        max_tokens=200,
    )
    return response.choices[0].message.content or user_message


def _build_travel_plan(user_message: str, research: str) -> str:
    if _use_mock():
        return (
            f"## 旅行プラン（モック）\n\n"
            f"**ご依頼:** {user_message}\n\n"
            f"**リサーチ結果を反映したプラン:**\n\n{research}\n\n"
            f"**予算目安:** 交通・宿泊・食事を合わせてご希望予算内に収めるよう調整してください。"
        )

    client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": "旅行プランナーAIです。リサーチ結果をもとに分かりやすい旅程を日本語で作成してください。",
            },
            {
                "role": "user",
                "content": f"依頼: {user_message}\n\nリサーチ結果:\n{research}",
            },
        ],
        max_tokens=1000,
    )
    return response.choices[0].message.content or research


def _process_chat(user_message: str) -> None:
    global _latest_reply, _processing

    try:
        _append_log(f"**ユーザーからの依頼を受信:** {user_message}")
        _append_log("依頼内容を解析し、リサーチ項目を抽出しています...")

        task_description = _extract_research_task(user_message)
        task_id = f"req-{uuid.uuid4().hex[:8]}"

        a2a_request = A2ATaskRequest(
            sender_id="agent_local",
            message_type="task_request",
            payload=TaskRequestPayload(
                task_id=task_id,
                description=task_description,
                requirements=["箇条書きであること", "URLを含めること"],
            ),
        )

        _append_log("**リモートエージェントにタスクを依頼中...**")
        with httpx.Client(timeout=120.0) as client:
            response = client.post(
                f"{REMOTE_AGENT_URL}/task",
                json=a2a_request.model_dump(),
            )
            response.raise_for_status()
            result = response.json()

        payload = result.get("payload", {})
        if payload.get("status") != "success":
            raise RuntimeError(payload.get("result_data", "Remote agent failed"))

        research_data = payload.get("result_data", "")
        _append_log("リサーチ結果を受信。最終プランを作成しています...")

        plan = _build_travel_plan(user_message, research_data)
        _latest_reply = plan
        _append_log("**プラン作成完了**")
    except Exception as exc:
        _append_log(f"**エラー:** {exc}")
        _latest_reply = f"エラーが発生しました: {exc}"
    finally:
        _processing = False


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "agent": "local"}


@app.get("/logs")
def get_logs() -> dict[str, list[str]]:
    return {"logs": _logs}


class ReplyResponse(BaseModel):
    reply: str | None
    processing: bool


@app.get("/reply", response_model=ReplyResponse)
def get_reply() -> ReplyResponse:
    return ReplyResponse(reply=_latest_reply, processing=_processing)


@app.post("/chat", status_code=202, response_model=ChatResponse)
def chat(body: ChatRequest, background_tasks: BackgroundTasks) -> ChatResponse:
    global _processing, _latest_reply

    if _processing:
        return ChatResponse(status="busy", detail="前の依頼を処理中です。しばらくお待ちください。")

    _processing = True
    _latest_reply = None
    background_tasks.add_task(_process_chat, body.message)
    return ChatResponse(status="accepted", detail="処理を開始しました。ログをご確認ください。")


def clear_logs() -> None:
    """Test helper."""
    _logs.clear()
