"""API tests.

TestClient lets me call the app like a real HTTP client, but in-process: no server
needs to be running, which keeps the tests fast and lets CI run them anywhere.
"""

from fastapi.testclient import TestClient

from app.api.routes import llm_dependency
from app.main import app

client = TestClient(app)


class FakeLLM:
    """Stand-in for the real LLM provider.

    It echoes the prompt back, so tests are deterministic, free, and don't need a
    API key or internet access. It works because the endpoint only depends on
    the LLMProvider interface, not on a specific vendor.
    """

    def complete(self, prompt: str, system: str | None = None) -> str:
        return f"echo: {prompt}"


def test_health():
    # The health check should always answer with the same small JSON payload.
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "architect-inspire"}


def test_ask_uses_llm_provider():
    # Swap the real LLM for the fake one for this test only.
    app.dependency_overrides[llm_dependency] = lambda: FakeLLM()
    try:
        response = client.post("/ask", json={"question": "hello"})
    finally:
        # Always undo the override so it can't leak into other tests.
        app.dependency_overrides.clear()
    assert response.status_code == 200
    assert response.json()["answer"] == "echo: hello"


def test_ask_rejects_empty_question():
    # Pydantic's min_length=1 should reject this before my endpoint code runs.
    # 422 = "Unprocessable Entity", FastAPI's standard validation error.
    app.dependency_overrides[llm_dependency] = lambda: FakeLLM()
    try:
        response = client.post("/ask", json={"question": ""})
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 422


def test_cors_allows_frontend_origin():
    # When the browser sends an Origin header from the React dev server, the API must
    # echo it back in Access-Control-Allow-Origin, otherwise the browser blocks the call.
    response = client.get("/health", headers={"Origin": "http://localhost:5173"})
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
