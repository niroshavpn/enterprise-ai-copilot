import { useEffect, useRef, useState } from "react";
import { sendFeedback, sendMessage, type AgentReply } from "./api";
import "./App.css";

type Msg =
  | { role: "user"; text: string }
  | { role: "assistant"; text: string; reply: AgentReply; rated?: 1 | -1 };

const sessionId = `web-${Math.random().toString(36).slice(2, 10)}`;

export default function App() {
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [msgs, busy]);

  async function send(text: string) {
    const t = text.trim();
    if (!t || busy) return;
    setError(null);
    setBusy(true);
    setMsgs((m) => [...m, { role: "user", text: t }]);
    setInput("");
    try {
      const reply = await sendMessage(sessionId, t);
      setMsgs((m) => [...m, { role: "assistant", text: reply.answer, reply }]);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong");
    } finally {
      setBusy(false);
    }
  }

  async function rate(index: number, rating: 1 | -1) {
    const m = msgs[index];
    if (m.role !== "assistant" || m.rated) return;
    setMsgs((all) => all.map((x, i) => (i === index ? { ...x, rated: rating } : x)));
    try {
      await sendFeedback(sessionId, m.text, rating);
    } catch {
      setError("Could not save feedback");
    }
  }

  const last = msgs[msgs.length - 1];
  const awaiting = last?.role === "assistant" && last.reply.awaiting_confirmation;

  return (
    <div className="app">
      <header>
        <h1>Acme Policy &amp; Operations Copilot</h1>
        <p>Ask about HR, IT, and finance policies, check leave (try E1001), or open an IT ticket.</p>
      </header>

      <main className="chat">
        {msgs.length === 0 && (
          <div className="suggestions">
            {[
              "How many sick days do I get?",
              "What is the leave balance for E1001?",
              "Please open a ticket for E1001, my laptop is broken",
            ].map((s) => (
              <button key={s} onClick={() => send(s)}>
                {s}
              </button>
            ))}
          </div>
        )}

        {msgs.map((m, i) => (
          <div key={i} className={`msg ${m.role}`}>
            <div className="bubble">
              {m.text.split("\n\n").map((p, j) => (
                <p key={j}>{p}</p>
              ))}
            </div>

            {m.role === "assistant" && (
              <>
                {m.reply.tool_called && (
                  <span className="badge">tool: {m.reply.tool_called}</span>
                )}
                {m.reply.citations.length > 0 && (
                  <div className="citations">
                    {m.reply.citations.map((c) => (
                      <details key={c.id}>
                        <summary>
                          [{c.id}] {c.document}
                          {c.section ? ` - ${c.section}` : ""}
                        </summary>
                        <p>{c.snippet}</p>
                        <small>{c.source_path}</small>
                      </details>
                    ))}
                  </div>
                )}
                <div className="rate">
                  <button
                    className={m.rated === 1 ? "active" : ""}
                    onClick={() => rate(i, 1)}
                    aria-label="Helpful"
                  >
                    👍
                  </button>
                  <button
                    className={m.rated === -1 ? "active" : ""}
                    onClick={() => rate(i, -1)}
                    aria-label="Not helpful"
                  >
                    👎
                  </button>
                </div>
              </>
            )}
          </div>
        ))}

        {busy && <div className="typing">Thinking...</div>}
        {error && <div className="error">{error}</div>}
        <div ref={endRef} />
      </main>

      {awaiting && (
        <div className="confirm">
          <span>Confirm this action?</span>
          <button className="yes" onClick={() => send("yes")} disabled={busy}>
            Confirm
          </button>
          <button className="no" onClick={() => send("no")} disabled={busy}>
            Cancel
          </button>
        </div>
      )}

      <form
        onSubmit={(e) => {
          e.preventDefault();
          send(input);
        }}
      >
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask a question..."
          disabled={busy}
        />
        <button type="submit" disabled={busy || !input.trim()}>
          Send
        </button>
      </form>
    </div>
  );
}