// HTTP & SSE client for communicating with the FastAPI backend.

const API_BASE = "http://localhost:8000";

export async function sendMessage(thread_id, message) {
  const response = await fetch(`${API_BASE}/api/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ thread_id, message }),
  });
  const data = await response.json();
  if (!response.ok) {
    throw new Error(typeof data.detail === "string" ? data.detail : "Invalid message");
  }
  return data;
}

export async function sendMessageStream(thread_id, message, { onStatus, onToken } = {}) {
  const response = await fetch(`${API_BASE}/api/chat/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ thread_id, message }),
  });

  const contentType = response.headers?.get?.("content-type") || "";
  if (!response.ok || !response.body?.getReader || !contentType.includes("text/event-stream")) {
    const data = await response.json();
    if (!response.ok) {
      throw new Error(typeof data.detail === "string" ? data.detail : "Invalid message");
    }
    return data;
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let finalData = null;

  const processLines = lines => {
    for (const raw of lines) {
      const line = raw.trim();
      if (!line.startsWith("data:")) continue;
      const evt = JSON.parse(line.slice(5).trim());
      if (evt.type === "status") onStatus?.(evt.text);
      else if (evt.type === "token") onToken?.(evt.text);
      else if (evt.type === "done") finalData = evt.data;
      else if (evt.type === "error") throw new Error(evt.detail || "Assistant unavailable");
    }
  };

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const parts = buffer.split(/\r?\n\r?\n/);
    buffer = parts.pop() || "";
    for (const part of parts) {
      processLines(part.split(/\r?\n/));
    }
  }

  if (buffer.trim()) {
    processLines(buffer.split(/\r?\n/));
  }
  if (!finalData) {
    throw new Error("Stream ended before a response completed");
  }
  return finalData;
}

export async function getThread(id) {
  const response = await fetch(`${API_BASE}/api/threads/${id}`);
  if (response.status === 404) return null;
  if (!response.ok) throw new Error("Could not restore the chat");
  return response.json();
}
