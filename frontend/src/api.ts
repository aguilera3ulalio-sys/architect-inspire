// Small typed client for the backend API.
// Every call to the server goes through this file, so components never build URLs or
// parse responses themselves. If an endpoint changes, I only update it here.

// Vite exposes env variables that start with VITE_ to the browser code.
// Docker Compose sets VITE_API_URL; when running locally without it I fall back to
// the default uvicorn address.
export const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

// These types mirror the Pydantic models in backend/app/api/routes.py.
// Keeping them in sync means TypeScript catches mistakes like a misspelled field.
export type Health = { status: string; service: string }
export type AskResponse = { answer: string; model: string }

// Generic helper: does the fetch, checks the status code, and returns typed JSON.
// <T> lets each caller say what shape of data it expects back.
//
// timeoutMs: fetch has no timeout by default. If the server is frozen (for example
// paused with Ctrl+Z) the port still accepts the connection but never answers, and
// the page would wait forever. AbortSignal.timeout cancels the request after the
// limit so I can show an error instead.
async function request<T>(path: string, init?: RequestInit, timeoutMs = 10_000): Promise<T> {
  let res: Response
  try {
    res = await fetch(`${API_URL}${path}`, {
      headers: { 'Content-Type': 'application/json' },
      signal: AbortSignal.timeout(timeoutMs),
      ...init,
    })
  } catch (err) {
    // TimeoutError = the server took too long; anything else = couldn't connect at all.
    if ((err as Error).name === 'TimeoutError') {
      throw new Error(`No response after ${timeoutMs / 1000}s`)
    }
    throw new Error('Cannot connect to the API')
  }

  // fetch only throws on network failures, not on 4xx/5xx responses, so I check
  // res.ok myself. FastAPI puts the error message in a "detail" field, which I show
  // to the user when it's there.
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    throw new Error(body.detail ?? `HTTP ${res.status}`)
  }
  return res.json() as Promise<T>
}

// GET /health - is the API running? Health checks should be instant, so 5s is plenty.
export const getHealth = () => request<Health>('/health', undefined, 5_000)

// POST /ask - send a question to the AI architect and get its answer.
// LLM calls are slow (several seconds is normal), so this one gets a longer timeout.
export const ask = (question: string) =>
  request<AskResponse>(
    '/ask',
    { method: 'POST', body: JSON.stringify({ question }) },
    60_000,
  )
