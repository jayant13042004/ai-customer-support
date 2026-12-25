import React, { useState, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  AudioLines,
  ArrowUp,
  ArrowUpRight,
  Plus,
  Headphones,
  Truck,
  Undo2,
  BookOpen,
  MessagesSquare,
  LayoutDashboard,
  History,
  PanelLeftClose,
  Menu,
} from "lucide-react";
import "./style.css";

const base =
  (import.meta.env.VITE_API_URL || "http://localhost:8042") + "/api/v1/";
async function api(path, key = "", data, method = data ? "POST" : "GET") {
  const res = await fetch(base + path, {
    method,
    headers: {
      "Content-Type": "application/json",
      Authorization: "Bearer " + key,
    },
    body: JSON.stringify(data),
    signal: AbortSignal.timeout(65000),
  });
  if (!res.ok) {
    if (res.status === 401) sessionStorage.removeItem("session");
    const reason = (await res.json().catch(() => ({}))).detail;
    throw Error(
      typeof reason === "string" ? reason : "Check the request and try again.",
    );
  }
  return res.json();
}
const examples = [
  [Truck, "Track a delivery", "Where is ORD-1043?"],
  [Undo2, "Review a return", "Refund ORD-1042"],
  [Headphones, "Explore products", "How long does the Arc battery last?"],
  [BookOpen, "Check a policy", "What is the return policy?"],
];
function Mark() {
  return (
    <span className="mark">
      <AudioLines size={23} />
    </span>
  );
}
function Admin() {
  const [key, setKey] = useState(""),
    [data, setData] = useState(null),
    [err, setErr] = useState(""),
    [filter, setFilter] = useState("all");
  async function load(ticket, status) {
    setErr("");
    try {
      if (ticket)
        await api("admin/tickets/" + ticket, key, { status }, "PATCH");
      setData(
        await Promise.all(
          ["tickets", "analytics", "audit"].map((p) => api("admin/" + p, key)),
        ),
      );
    } catch (e) {
      setErr(e.message);
      setData(null);
    }
  }
  return (
    <section className="admin">
      <h1>Review queue</h1>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          load();
        }}
      >
        <input
          aria-label="Admin token"
          required
          type="password"
          placeholder="Admin token"
          value={key}
          onChange={(e) => {
            setKey(e.target.value);
            setData(null);
          }}
        />
        <button className="dark">Load dashboard</button>
      </form>
      {err && <p role="alert">{err}</p>}
      {data && (
        <>
          <div className="stats">
            {Object.entries(data[1].totals).map(([k, v]) => (
              <div key={k}>
                {k}
                <strong>
                  {v ?? "—"}
                  {k === "latency" ? " ms" : ""}
                </strong>
              </div>
            ))}
          </div>
          <p>
            {data[1].intents
              .map((x) => x.intent.replaceAll("_", " ") + " · " + x.n)
              .join(" / ")}
          </p>
          {data[1].usage.map((x) => (
            <p key={x.model}>
              {x.model} · {x.calls} calls · {x.tokens || 0} tokens
            </p>
          ))}
          <select
            aria-label="Ticket filter"
            onChange={(e) => setFilter(e.target.value)}
          >
            {["all", "open", "reviewing", "closed"].map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>
          {!data[0].length && <p>No tickets yet.</p>}
          {data[0]
            .filter((t) => filter === "all" || filter === t.status)
            .map((t) => (
              <article key={t.id}>
                <b>
                  #{t.id} · {t.category}
                </b>{" "}
                <select
                  aria-label={"Status " + t.id}
                  value={t.status}
                  onChange={(e) => load(t.id, e.target.value)}
                >
                  {["open", "reviewing", "closed"].map((s) => (
                    <option key={s}>{s}</option>
                  ))}
                </select>
                <p>{t.summary}</p>
                <small>{t.conversation}</small>
              </article>
            ))}
          <h2>Decision history</h2>
          {data[2].map((a) => (
            <details key={a.id}>
              <summary>
                {a.event.tool || a.event.decision || a.event.status} ·{" "}
                {a.conversation.slice(0, 8)}
              </summary>
              <pre>{JSON.stringify(a.event, null, 2)}</pre>
            </details>
          ))}
        </>
      )}
    </section>
  );
}
function App() {
  const [admin, setAdmin] = useState(false),
    [provider, setProvider] = useState("fake"),
    [apiKey, setApiKey] = useState(""),
    [session, setSession] = useState(null),
    [cid, setCid] = useState(""),
    [history, setHistory] = useState([]),
    [messages, setMessages] = useState([]),
    [draft, setDraft] = useState(""),
    [busy, setBusy] = useState(false),
    [error, setError] = useState(""),
    [show, setShow] = useState(false);
  const end = useRef(null),
    pending = useRef(null);
  async function run(work) {
    setError("");
    setBusy(true);
    try {
      await work();
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }
  useEffect(() => {
    run(async () => {
      let s =
        JSON.parse(sessionStorage.getItem("session") || "null") ||
        (await api("sessions/demo", "", {}));
      sessionStorage.setItem("session", JSON.stringify(s));
      setSession(s);
      setHistory(await api("conversations", s.token));
    });
  }, []);
  useEffect(() => {
    end.current?.scrollIntoView({ block: "nearest" });
  }, [messages, busy]);
  function open(id = "") {
    setShow(false);
    setAdmin(false);
    setDraft("");
    pending.current = null;
    run(async () => {
      const items = id ? await api("conversations/" + id, session.token) : [];
      setCid(id);
      setMessages(items);
    });
  }
  function send(text) {
    if (!text.trim() || busy || !session) return;
    run(async () => {
      const conversation =
        cid || (await api("conversations", session.token, {})).id;
      setCid(conversation);
      const req =
        pending.current?.message === text
          ? pending.current
          : { conversation, message: text, request_id: crypto.randomUUID() };
      pending.current = req;
      setDraft(text);
      const response = await api("chat", session.token, {
        ...req,
        provider,
        ...(provider !== "fake" ? { api_key: apiKey } : {}),
      });
      pending.current = null;
      setMessages((m) => [...m, { body: text, response }]);
      setDraft("");
      setHistory(await api("conversations", session.token));
    });
  }
  return (
    <div className="shell">
      <aside className={show ? "show" : ""}>
        <div className="brand">
          <Mark />
          SupportFlow
          <button
            className="mobile"
            aria-label="Close"
            onClick={() => setShow(false)}
          >
            <PanelLeftClose />
          </button>
        </div>
        <button className="dark" disabled={busy} onClick={() => open()}>
          <Plus /> New conversation
        </button>
        <h4>
          <History /> Recent chats
        </h4>
        <nav>
          {!history.length && <small>Your chats will appear here.</small>}
          {history.map((h) => (
            <button
              disabled={busy}
              className={cid === h.id && !admin ? "active" : ""}
              key={h.id}
              onClick={() => open(h.id)}
            >
              <MessagesSquare />
              {(h.summary.split(" | ")[0] || "New chat").replaceAll(
                "_",
                " ",
              )}{" "}
              <small>{h.id.slice(0, 4)}</small>
            </button>
          ))}
        </nav>
        <button
          onClick={() => {
            setAdmin(!admin);
            setShow(false);
          }}
        >
          <LayoutDashboard />
          {admin ? "Back to chat" : "Admin dashboard"}
        </button>
        <footer>
          <i>SD</i>
          <div>
            Sam Demo<small>Fictional customer</small>
          </div>
        </footer>
      </aside>
      <main>
        <header>
          <button
            className="mobile"
            aria-label="Menu"
            onClick={() => setShow(true)}
          >
            <Menu />
          </button>
          {admin ? "Operations" : "Store assistant"}
          <span>
            {provider === "fake" ? "Offline demo" : provider + " AI"} · Demo
          </span>
        </header>
        {admin ? (
          <Admin />
        ) : (
          <>
            <section className="thread">
              {!messages.length ? (
                <div className="welcome">
                  <Mark />
                  <h1>How can I help today?</h1>
                  <p>Ask about a demo order, a product or store policy.</p>
                  <div className="grid">
                    {examples.map(([Icon, title, q]) => (
                      <button
                        key={q}
                        disabled={busy || !session}
                        onClick={() => send(q)}
                      >
                        <Icon />
                        <ArrowUpRight />
                        <b>{title}</b>
                        <small>{q}</small>
                      </button>
                    ))}
                  </div>
                </div>
              ) : (
                messages.map(({ body, response: r }, i) => (
                  <div key={i}>
                    <p className="mine">{body}</p>
                    <div className="reply">
                      <Mark />
                      <div>
                        {r.answer}
                        <small>
                          {r.citations.map((c) => c.title + " · ")}
                          {r.outcome} · {r.elapsed_ms} ms
                        </small>
                      </div>
                    </div>
                  </div>
                ))
              )}
              {busy && <p role="status">Working…</p>}
              <div ref={end} />
            </section>
            <div className="composer">
              <div className="model-choice">
                <select
                  aria-label="AI provider"
                  value={provider}
                  onChange={(e) => setProvider(e.target.value)}
                >
                  <option value="fake">Offline demo</option>
                  <option value="groq">Groq with your key</option>
                  <option value="gemini">Gemini with your key</option>
                </select>
                {provider !== "fake" && (
                  <input
                    aria-label="Provider API key"
                    type="password"
                    autoComplete="off"
                    placeholder="Paste your provider API key"
                    value={apiKey}
                    onChange={(e) => setApiKey(e.target.value)}
                  />
                )}
              </div>
              {provider !== "fake" && (
                <small>
                  Your key is sent to this demo server and the selected AI
                  provider for each request. It stays in this tab's memory until
                  you reload or close it.
                </small>
              )}
              {error && (
                <p role="alert">
                  {error}{" "}
                  <button onClick={() => location.reload()}>Reload</button>
                </p>
              )}
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  send(draft);
                }}
              >
                <input
                  aria-label="Message"
                  maxLength="1200"
                  value={draft}
                  disabled={busy || !session}
                  onChange={(e) => setDraft(e.target.value)}
                  placeholder="Ask a support question…"
                />
                <button
                  className="dark"
                  aria-label="Send"
                  disabled={
                    !draft.trim() ||
                    busy ||
                    (provider !== "fake" && apiKey.length < 15)
                  }
                >
                  <ArrowUp />
                </button>
              </form>
              <small>
                Demo only · Use fictional details. No real transactions.
              </small>
            </div>
          </>
        )}
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")).render(<App />);
