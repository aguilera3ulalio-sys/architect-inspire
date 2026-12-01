"""LLM provider interface.

The rest of the app only talks to `LLMProvider`, never to a specific vendor SDK.
That gives me three things:
  1. I can switch or add providers (Gemini, Azure, ...) by writing one new class or
     just changing .env, without touching the endpoints.
  2. Tests can use a fake provider, so they run without an API key or network.
  3. Rate limits or outages in one provider don't force changes across the codebase.

This paid off early: the project started on GitHub Models, GitHub retired it on
2026-07-30, and moving to Gemini only took config changes.
"""

from typing import Protocol

from openai import OpenAI

from app.config import Settings


class LLMError(RuntimeError):
    """Raised when the LLM provider is misconfigured or the call fails.

    I use my own error type so the API layer can turn it into a clean HTTP error
    instead of leaking SDK-specific exceptions to the user.
    """


class LLMProvider(Protocol):
    # A Protocol is Python's version of an interface: any class with a matching
    # `complete` method counts as an LLMProvider, no inheritance needed.
    def complete(self, prompt: str, system: str | None = None) -> str:
        """Send a prompt and return the model's text answer."""
        ...


class OpenAICompatibleProvider:
    """LLM provider for any service that speaks the OpenAI chat-completions format.

    The OpenAI request/response format has become a de facto standard: Gemini, Azure,
    Groq, OpenRouter and local servers like Ollama all accept it. So I use the official
    openai SDK and only change base_url, the API key and the model name.
    """

    def __init__(self, settings: Settings) -> None:
        # Fail early with a helpful message instead of a confusing 401 from the API later.
        if not settings.llm_api_key:
            raise LLMError("LLM_API_KEY is not set. Add it to your .env file.")
        self._client = OpenAI(base_url=settings.llm_base_url, api_key=settings.llm_api_key)
        self._model = settings.llm_model

    def complete(self, prompt: str, system: str | None = None) -> str:
        # Chat models take a list of messages. The optional "system" message sets the
        # model's role and tone; the "user" message is the actual question.
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        try:
            response = self._client.chat.completions.create(model=self._model, messages=messages)
        except Exception as exc:  # network errors, bad key, rate limits (429), etc.
            raise LLMError(f"LLM call failed: {exc}") from exc

        # Guard against endpoints that answer with something that is not a chat
        # completion. This is exactly how the retired GitHub Models URL behaved: it
        # returned a plain-text "OK" instead of an error.
        if not getattr(response, "choices", None):
            raise LLMError(f"Unexpected LLM response: {str(response)[:200]}")

        # The model can return several alternatives ("choices"); I only ask for one.
        return response.choices[0].message.content or ""


def get_llm_provider(settings: Settings) -> LLMProvider:
    # Single place that decides which provider to use. Later this is where I'll add
    # fallback logic (e.g. try Gemini, then another provider if it's rate limited).
    return OpenAICompatibleProvider(settings)
