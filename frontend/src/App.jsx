// Root application managing incident thread state, streaming replies, and layout.

import { useEffect, useState } from "react";
import { getThread, sendMessageStream } from "./api";
import ChatWindow from "./components/ChatWindow";
import OutageBanner from "./components/OutageBanner";
import SourceList from "./components/SourceList";
import StepCard from "./components/StepCard";
import SummaryPanel from "./components/SummaryPanel";
import TicketCard from "./components/TicketCard";

export default function App() {
  const [id, setId] = useState(() => sessionStorage.getItem("thread") || crypto.randomUUID());
  const [messages, setMessages] = useState([]);
  const [info, setInfo] = useState({});
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState("");
  const [error, setError] = useState("");

  // Restore the active thread after a page refresh if still in LangGraph memory.
  useEffect(() => {
    const saved = sessionStorage.getItem("thread");
    if (!saved) return;

    getThread(saved)
      .then(data => {
        if (!data) {
          setError("Your session expired. Start a new incident.");
          return;
        }
        setInfo(data);
        setMessages((data.messages || []).flatMap((msg, idx, all) =>
          idx === all.length - 1 ? [msg, { who: "agent", text: data.reply }] : [msg]));
      })
      .catch(err => setError(err.message));
  }, []);

  async function send(text) {
    sessionStorage.setItem("thread", id);
    setBusy(true);
    setStatus("Checking…");
    setError("");
    setMessages(prev => [...prev, { who: "you", text }]);

    try {
      const data = await sendMessageStream(id, text, {
        onStatus: label => setStatus(label),
        onToken: chunk => {
          setStatus("");
          setMessages(prev => {
            const last = prev[prev.length - 1];
            if (last?.streaming) {
              return [...prev.slice(0, -1), { ...last, text: last.text + chunk }];
            }
            return [...prev, { who: "agent", text: chunk, streaming: true }];
          });
        },
      });
      setInfo(data);
      setMessages(prev => {
        const last = prev[prev.length - 1];
        if (last?.streaming) {
          return [...prev.slice(0, -1), { who: "agent", text: data.reply }];
        }
        return [...prev, { who: "agent", text: data.reply }];
      });
    } catch (err) {
      setMessages(prev => prev.filter(msg => !msg.streaming));
      setError(err.message);
    }

    setStatus("");
    setBusy(false);
  }

  const reset = () => {
    sessionStorage.removeItem("thread");
    setId(crypto.randomUUID());
    setMessages([]);
    setInfo({});
    setStatus("");
    setError("");
  };

  return (
    <main className="app-shell">
      <header className="topbar">
        <div className="brand">
          <div className="brand-icon" aria-hidden="true">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
              <path d="m9 12 2 2 4-4" />
            </svg>
          </div>
          <div className="brand-text">
            <h1>IT Advisory</h1>
            <p className="brand-subtitle">Incident Resolution Assistant</p>
          </div>
        </div>
        <button className="btn-new" onClick={reset} disabled={busy}>New incident</button>
      </header>
      <OutageBanner outage={info.outage} />
      <section className="workspace">
        <ChatWindow messages={messages} busy={busy} status={status} error={error} onSend={send}>
          {!busy && <StepCard step={info.current_step} busy={busy} onSend={send} />}
          {!busy && <SourceList step={info.current_step} />}
          <TicketCard ticket={info.ticket} />
        </ChatWindow>
        <SummaryPanel info={info} onSelectService={text => !busy && send(text)} />
      </section>
    </main>
  );
}
