import { render, screen, fireEvent, cleanup } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";
import App from "./App";

afterEach(() => { cleanup(); sessionStorage.clear(); vi.unstubAllGlobals(); });

const reply = body => vi.stubGlobal("fetch", vi.fn(async () => ({ ok: true, status: 200, json: async () => body })));
const send = () => {
  fireEvent.change(screen.getByLabelText("Message"), { target: { value: "printer" } });
  fireEvent.click(screen.getByText("Send"));
};

test("send shows reply, banner, step buttons and ticket", async () => {
  reply({ reply: "Try this", outage: { status: "Unknown", warnings: [] },
    current_step: { id: "S1", text: "Restart", source: "PRN-001, page 6" },
    ticket: { ticket_id: "abc", priority: "High", status: "Open" } });
  render(<App />); send();
  await screen.findByText("Try this");
  screen.getByText("Outage status: Unknown");
  screen.getByText("abc");
  fireEvent.click(screen.getByText("Did not work"));
  await screen.findByText("did not work");
  expect(fetch).toHaveBeenCalledTimes(2);
});

test("API error is shown", async () => {
  vi.stubGlobal("fetch", vi.fn(async () => { throw new Error("Backend offline"); }));
  render(<App />); send();
  await screen.findByRole("alert");
});

test("SSE stream renders tokens and final state", async () => {
  const enc = new TextEncoder();
  const payload = [
    'data: {"type":"status","text":"Searching IT guide…"}\n\n',
    'data: {"type":"token","text":"Try "}\n\n',
    'data: {"type":"token","text":"restarting."}\n\n',
    'data: {"type":"done","data":{"reply":"Try restarting.","location":"Pune","service":"Printer"}}\n\n',
  ];
  const stream = new ReadableStream({
    start(controller) {
      payload.forEach(chunk => controller.enqueue(enc.encode(chunk)));
      controller.close();
    },
  });
  vi.stubGlobal("fetch", vi.fn(async () => ({
    ok: true,
    status: 200,
    headers: new Headers({ "content-type": "text/event-stream" }),
    body: stream,
  })));
  render(<App />); send();
  await screen.findByText("Try restarting.");
  screen.getByText("Pune");
});
