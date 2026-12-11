import { useEffect, useRef, useState } from "react";

const EXAMPLES = [
  "Wi-Fi is not working in Chennai",
  "Printer not printing in Delhi, Windows",
  "Cannot send email in Pune, E1234",
];

export default function ChatWindow({ messages, busy, status, error, onSend, children }) {
  const [text, setText] = useState("");
  const endRef = useRef(null);
  const lastText = messages[messages.length - 1]?.text || "";

  useEffect(() => {
    endRef.current?.scrollIntoView?.({ behavior: "smooth" });
  }, [messages.length, lastText, busy, status, error]);

  const submit = e => {
    e.preventDefault();
    if (text.trim() && !busy) {
      onSend(text.trim());
      setText("");
    }
  };

  return (
    <div className="chat">
      <div className="chat-scroll">
        {!messages.length && (
          <div className="welcome-box">
            <p className="welcome-title">How can I help with your IT issue?</p>
            <p className="welcome-hint">Describe the problem, your city and your operating system.</p>
            <div className="quick-chips">
              {EXAMPLES.map(ex => (
                <button key={ex} type="button" className="chip-btn" disabled={busy} onClick={() => onSend(ex)}>
                  {ex}
                </button>
              ))}
            </div>
          </div>
        )}
        {messages.map((m, i) => (
          <div key={i} className={`msg-row ${m.who}`}>
            <span className="msg-sender">{m.who === "you" ? "You" : "IT Advisor"}</span>
            <p className={`msg-bubble ${m.who}${m.streaming ? " streaming" : ""}`}>{m.text}</p>
          </div>
        ))}
        {children}
        {busy && status && (
          <p className="status-row" role="status">
            <span className="pulse-dot" aria-hidden="true" />
            {status}
          </p>
        )}
        {error && <p className="alert-box" role="alert">{error}</p>}
        <div ref={endRef} />
      </div>
      <form className="composer" onSubmit={submit}>
        <input
          value={text}
          onChange={e => setText(e.target.value)}
          maxLength={2000}
          aria-label="Message"
          placeholder="Describe your issue, city, OS, or employee ID (e.g. E1234)..."
        />
        <button className="btn-send" disabled={busy}>Send</button>
      </form>
    </div>
  );
}
