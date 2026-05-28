from fastapi import APIRouter, Depends

from app.api.schemas.assistant_schema import (
    AssistantChatRequest,
    AssistantChatResponse,
)
from app.application.assistant.assistant_service import AssistantService
from app.bootstrap.dependencies import get_assistant_service

# AI 助手對話端點
# POST /assistant/chat
# Request Body: { messages: [{role, content}], population: str }
# Response: { reply, intent, recommended_foods, follow_up_suggestions, quality_warnings }
#
# messages 格式遵循 OpenAI ChatCompletion 格式（role: "user"|"assistant"）
# 前端維護完整對話歷史，每次請求都傳送完整對話（無伺服器端 Session）
# 這是「無狀態（Stateless）」設計：後端不儲存任何對話狀態

router = APIRouter(prefix="/assistant", tags=["assistant"])

@router.post("/chat", response_model=AssistantChatResponse)
def assistant_chat(
    request: AssistantChatRequest,
    service: AssistantService = Depends(get_assistant_service),
) -> AssistantChatResponse:
    return service.chat(
        messages=request.messages,
        population=request.population,
    )