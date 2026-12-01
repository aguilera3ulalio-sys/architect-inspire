// Phase 0 page: proves the frontend can talk to the API and the API can talk to the LLM.
// The real screens (Home, Create design, My designs, Explore) come after the Figma
// wireframes in phase 0.5.

import { useEffect, useState, type FormEvent } from 'react'
import { ask, getHealth, type Health } from './api'

function App() {
  // --- State ---
  // Each useState holds one piece of data; when it changes, React re-renders the page.
  const [health, setHealth] = useState<Health | null>(null) // null = not loaded yet
  const [healthError, setHealthError] = useState<string | null>(null)
  const [question, setQuestion] = useState('') // controlled input value
  const [answer, setAnswer] = useState<string | null>(null)
  const [askError, setAskError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false) // disables the button while waiting

  // Check the API once when the page loads. The empty [] dependency list means
  // "run this effect only on the first render".
  useEffect(() => {
    getHealth()
      .then(setHealth)
      .catch((err: Error) => setHealthError(err.message))
  }, [])

  async function onSubmit(e: FormEvent) {
    // Stop the browser's default form behavior (a full page reload).
    e.preventDefault()
    if (!question.trim()) return

    // Reset the previous result and show the loading state.
    setLoading(true)
    setAskError(null)
    setAnswer(null)
    try {
      const res = await ask(question)
      setAnswer(res.answer)
    } catch (err) {
      // Covers both network errors and API errors like a missing token (503).
      setAskError((err as Error).message)
    } finally {
      // Runs on success and on error, so the button always comes back.
      setLoading(false)
    }
  }

  return (
    <main>
      <h1>Architect Inspire</h1>
      <p className="tagline">Describe your dream home. Phase 0 setup check.</p>

      {/* API status: exactly one of these three lines is shown at a time. */}
      <section>
        <h2>API status</h2>
        {health && <p className="ok">API: {health.status} ({health.service})</p>}
        {healthError && <p className="error">API unreachable: {healthError}</p>}
        {!health && !healthError && <p>Checking...</p>}
      </section>

      {/* Question box: sends the text to POST /ask and shows the model's answer. */}
      <section>
        <h2>Ask the AI architect</h2>
        <form onSubmit={onSubmit}>
          <input
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Why do courtyards help in hot climates?"
          />
          <button type="submit" disabled={loading}>
            {loading ? 'Thinking...' : 'Ask'}
          </button>
        </form>
        {answer && <p className="answer">{answer}</p>}
        {askError && <p className="error">{askError}</p>}
      </section>
    </main>
  )
}

export default App
