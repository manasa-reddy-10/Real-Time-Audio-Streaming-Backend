
from typing import Literal

from pydantic import BaseModel, Field
class StartMessage(BaseModel):
    type: Literal["start"] = "start"
    token: str
    sample_rate: int = Field(default=16000, gt=0)


class StopMessage(BaseModel):
    type: Literal["stop"]

class ReadyMessage(BaseModel):
    type: Literal["ready"] = "ready"
    session_id: str


class StoppedMessage(BaseModel):
    type: Literal["stopped"] = "stopped"


class ErrorMessage(BaseModel):
    type: Literal["error"] = "error"
    code: str
    detail: str

