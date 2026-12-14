import { useState } from "react";

const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";
const WELCOME_MESSAGE = {
  role: "assistant",
  content: "Hi! I can help you use SmartBite AI and understand food comparisons.",
};

export default function SupportChat() {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState([WELCOME_MESSAGE]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function sendMessage(event) {
    event.preventDefault();
    const content = input.trim();
    if (!content || loading) return;

    const conversation = [...messages, { role: "user", content }].slice(-10);
    setMessages(conversation);
    setInput("");
    setError("");
    setLoading(true);

    try {
      const response = await fetch(`${API_URL}/api/support/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ messages: conversation }),
      });
      const payload = await response.json().catch(() => null);

      if (!response.ok) {
        throw new Error(
          payload?.detail || `Support request failed with HTTP ${response.status}.`
        );
      }
      if (typeof payload?.reply !== "string" || !payload.reply.trim()) {
        throw new Error("The support service returned an invalid response.");
      }

      setMessages([...conversation, { role: "assistant", content: payload.reply }]);
    } catch (requestError) {
      setError(
        requestError instanceof TypeError
          ? `Could not connect to the backend at ${API_URL}.`
          : requestError.message || "The support request failed."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <aside className="support-chat" aria-label="Customer support chat">
      {isOpen && (
        <section className="support-chat-panel" aria-labelledby="support-chat-title">
          <header className="support-chat-header">
            <div>
              <strong id="support-chat-title">SmartBite Support</strong>
              <span>Ask about search, budgets, or comparisons</span>
            </div>
            <button
              type="button"
              className="support-chat-close"
              aria-label="Close support chat"
              onClick={() => setIsOpen(false)}
            >
              ×
            </button>
          </header>

          <div className="support-chat-messages" aria-live="polite">
            {messages.map((message, index) => (
              <p
                className={`support-chat-message ${message.role}`}
                key={`${message.role}-${index}`}
              >
                {message.content}
              </p>
            ))}
            {loading && <p className="support-chat-status">Support is replying…</p>}
            {error && <p className="support-chat-error" role="alert">{error}</p>}
          </div>

          <p className="support-chat-disclaimer">
            Messages are processed by Groq. Don’t share passwords, payment details,
            one-time codes, or private account information.
          </p>

          <form className="support-chat-form" onSubmit={sendMessage}>
            <input
              aria-label="Message customer support"
              maxLength={2000}
              value={input}
              onChange={(event) => setInput(event.target.value)}
              placeholder="Type your question…"
              disabled={loading}
            />
            <button type="submit" disabled={loading || !input.trim()}>
              Send
            </button>
          </form>
        </section>
      )}

      <button
        className="support-chat-toggle"
        type="button"
        aria-expanded={isOpen}
        onClick={() => setIsOpen((open) => !open)}
      >
        {isOpen ? "Close chat" : "Customer support"}
      </button>
    </aside>
  );
}
