"""HTTP endpoints.

An endpoint is an HTTP method + a path (like GET /health or POST /ask) that the server
knows how to answer. In FastAPI each endpoint is just a Python function with a decorator
that says which method and path it handles.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.config import Settings, get_settings
from app.llm.provider import LLMError, LLMProvider, get_llm_provider

# A router groups related endpoints. main.py plugs it into the app.
# As the project grows I'll split routes into several routers (designs, cost, etc.).
router = APIRouter()


# --- Request / response schemas ---
# Pydantic models describe the exact shape of the JSON going in and out.
# FastAPI uses them to validate input automatically (bad input -> 422 error before my
# code even runs) and to generate the interactive docs at /docs.


class HealthResponse(BaseModel):
    status: str
    service: str


class AskRequest(BaseModel):
    # min_length rejects empty questions; max_length protects against huge prompts
    # that would waste free-tier tokens.
    question: str = Field(min_length=1, max_length=2000)


class AskResponse(BaseModel):
    answer: str
    model: str  # returned so the frontend (and I) can see which model answered


# --- Dependencies ---


def llm_dependency(settings: Annotated[Settings, Depends(get_settings)]) -> LLMProvider:
    """Give an endpoint a ready-to-use LLM provider.

    This is dependency injection: endpoints declare "I need an LLM" with Depends(...)
    instead of building one themselves. In tests I override this function with a fake
    LLM, so tests never call the real API.
    """
    try:
        return get_llm_provider(settings)
    except LLMError as exc:
        # 503 Service Unavailable: the server is up, but the AI part isn't configured.
        raise HTTPException(status_code=503, detail=str(exc)) from exc


# --- Endpoints ---


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    # Simple liveness check. The frontend, Docker and later Azure use it to know the
    # API is running. It deliberately doesn't touch the LLM or the database.
    return HealthResponse(status="ok", service="architect-inspire")


@router.post("/ask", response_model=AskResponse)
def ask(
    body: AskRequest,  # FastAPI parses and validates the JSON body into this model
    llm: Annotated[LLMProvider, Depends(llm_dependency)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AskResponse:
    # First AI endpoint: proves the whole chain works (frontend -> API -> LLM -> back).
    # Later phases replace this with the Requirements Agent and the design pipeline.
    try:
        answer = llm.complete(
            body.question,
            system="You are Architect Inspire, a friendly AI home architect. Answer briefly.",
        )
    except LLMError as exc:
        # 502 Bad Gateway: my server is fine, but the upstream service (the LLM) failed.
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return AskResponse(answer=answer, model=settings.llm_model)
