from typing import Literal

from pydantic import BaseModel, Field


class TaskRequestPayload(BaseModel):
    task_id: str
    description: str
    requirements: list[str] = Field(default_factory=list)


class TaskResultPayload(BaseModel):
    task_id: str
    status: Literal["success", "error"]
    result_data: str


class A2ATaskRequest(BaseModel):
    sender_id: str
    message_type: Literal["task_request"]
    payload: TaskRequestPayload


class A2ATaskResult(BaseModel):
    sender_id: str
    message_type: Literal["task_result"]
    payload: TaskResultPayload
