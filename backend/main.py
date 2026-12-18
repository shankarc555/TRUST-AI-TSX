from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from ollama import Client
import logging

app = FastAPI(
    title="TSX Trust AI Assistant",
    description="Local AI-powered customer assistance",
    version="0.1.0"
)

MODEL_NAME = "phi4-mini"
OLLAMA_URL = "http://localhost:11434"

client = Client(host=OLLAMA_URL)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)


class ChatResponse(BaseModel):
    answer: str
    model: str
    local_inference: bool


@app.get("/")
def root():
    return {
        "application": "TSX Trust AI Assistant",
        "status": "running",
        "version": "0.1.0"
    }


@app.get("/health")
def health():
    try:
        models = client.list()
        available = any(
            model.model == MODEL_NAME or model.model.startswith(MODEL_NAME + ":")
            for model in models.models
        )

        return {
            "api": "healthy",
            "ollama": "connected",
            "model": MODEL_NAME,
            "model_available": available
        }

    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Ollama unavailable: {str(exc)}"
        )


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    try:
        response = client.chat(
            model=MODEL_NAME,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a helpful customer support assistant. "
                        "Answer clearly and concisely. "
                        "Do not invent company policies, procedures, "
                        "financial facts or legal requirements. "
                        "If verified information is unavailable, "
                        "clearly state that you cannot confirm it. "
                        "This is a public information assistant, "
                        "not a financial or legal advisor."
                    )
                },
                {
                    "role": "user",
                    "content": request.question
                }
            ],
            stream=False
        )

        return ChatResponse(
            answer=response.message.content,
            model=MODEL_NAME,
            local_inference=True
        )

    except Exception as exc:
        logger.exception("Chat generation failed")
        raise HTTPException(
            status_code=503,
            detail=f"AI generation failed: {str(exc)}"
        )
