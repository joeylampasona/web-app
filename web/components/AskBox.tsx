"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { Locked } from "@/components/Locked";
import { useAuth } from "@/lib/auth";
import { client } from "@/lib/supabase";
import { useSubscription } from "@/lib/useSubscription";

/**
 * Ask The Tape.
 *
 * A subscriber types a question and the site answers it from its own pages
 * for the last close, with a link to each page the answer came from. It is a
 * way into the site: the answer is short on purpose and ends by saying where
 * to look.
 *
 * Nothing is decided here. The server asks the database whether the reader
 * is a subscriber and whether they have questions left today, and this
 * renders what comes back.
 */
const EXAMPLES = [
  "Top leading semis right now",
  "What cleared a pivot today?",
  "Is the tape paying for breakouts?",
  "Which bases are closest to breaking out?",
  "What reports earnings this week?",
];
const MAX_QUESTION = 400;
/** Earlier exchanges sent with a follow-up so "and software?" makes sense. */
const CARRIED = 3;

interface Turn { id: number; question: string; answer?: string; problem?: string; pending?: boolean }

const PROBLEMS: Record<string, string> = {
  off: "Ask is not switched on yet.",
  refused: "That one cannot be answered here. Try asking about a stock, a group or the market.",
  too_long: "That took more looking up than one question allows. Ask it a narrower way.",
  failed: "The answer did not come back. Try it again in a moment.",
  long: `Keep a question under ${MAX_QUESTION} characters.`,
  bad: "That did not read as a question. Try it again.",
};

/** Bold, and links that stay on this site. Anything else is plain text: the
 *  answer is written by a model, and nothing it writes is trusted as markup. */
function inline(text: string, key: string): React.ReactNode[] {
  const out: React.ReactNode[] = [];
  const pattern = /\[([^\]\n]{1,80})\]\((\/[^\s)]{0,200})\)|\*\*([^*\n]{1,200})\*\*/g;
  let last = 0;
  let match: RegExpExecArray | null;
  let n = 0;
  while ((match = pattern.exec(text)) !== null) {
    if (match.index > last) out.push(text.slice(last, match.index));
    if (match[1] !== undefined && match[2] !== undefined && !match[2].startsWith("//")) {
      out.push(<Link key={`${key}-${n}`} href={match[2]}>{match[1]}</Link>);
    } else if (match[3] !== undefined) {
      out.push(<strong key={`${key}-${n}`}>{match[3]}</strong>);
    } else {
      out.push(match[0]);
    }
    n += 1;
    last = pattern.lastIndex;
  }
  if (last < text.length) out.push(text.slice(last));
  return out;
}

export function AskAnswer({ text }: { text: string }) {
  const blocks: React.ReactNode[] = [];
  let items: string[] = [];
  const flush = () => {
    if (!items.length) return;
    const held = items;
    items = [];
    blocks.push(
      <ul key={`l${blocks.length}`}>
        {held.map((item, i) => <li key={i}>{inline(item, `l${blocks.length}-${i}`)}</li>)}
      </ul>);
  };
  for (const raw of text.split("\n")) {
    const line = raw.trim();
    const bullet = /^(?:[-*•]|\d{1,2}[.)])\s+(.*)$/.exec(line);
    if (bullet) { items.push(bullet[1]); continue; }
    flush();
    if (line) blocks.push(<p key={`p${blocks.length}`}>{inline(line.replace(/^#{1,4}\s+/, ""), `p${blocks.length}`)}</p>);
  }
  flush();
  return <div className="ask-answer">{blocks}</div>;
}

export function AskBox({ session }: { session: string | null }) {
  const { ready: authReady } = useAuth();
  const { ready, active } = useSubscription();
  const [turns, setTurns] = useState<Turn[]>([]);
  const [draft, setDraft] = useState("");
  const [left, setLeft] = useState<number | null>(null);
  const [limit, setLimit] = useState<number | null>(null);
  const [spent, setSpent] = useState(false);
  const [denied, setDenied] = useState(false);
  const busy = turns.some((turn) => turn.pending);
  const input = useRef<HTMLTextAreaElement>(null);
  const end = useRef<HTMLDivElement>(null);
  const counter = useRef(0);
  const turnsRef = useRef<Turn[]>([]);
  turnsRef.current = turns;

  const ask = useCallback(async (text: string) => {
    const question = text.trim().slice(0, MAX_QUESTION);
    if (!question || turnsRef.current.some((turn) => turn.pending)) return;
    counter.current += 1;
    const id = counter.current;
    const history = turnsRef.current.filter((turn) => turn.answer).slice(-CARRIED)
      .map((turn) => ({ question: turn.question, answer: turn.answer! }));
    setTurns((all) => [...all, { id, question, pending: true }]);
    setDraft("");
    const settle = (patch: Partial<Turn>) =>
      setTurns((all) => all.map((turn) => (turn.id === id ? { ...turn, pending: false, ...patch } : turn)));
    try {
      const supabase = client();
      const token = supabase ? (await supabase.auth.getSession()).data.session?.access_token : null;
      if (!token) { setDenied(true); settle({ problem: "Sign in to ask." }); return; }
      const response = await fetch("/api/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        body: JSON.stringify({ question, history }),
      });
      const body = await response.json().catch(() => ({}));
      if (typeof body.limit === "number") setLimit(body.limit);
      if (typeof body.used === "number" && typeof body.limit === "number") setLeft(Math.max(body.limit - body.used, 0));
      if (body.answer) { settle({ answer: String(body.answer) }); return; }
      if (body.error === "limit") { setSpent(true); setLeft(0); settle({ problem: "" }); return; }
      if (body.error === "subscribers") { setDenied(true); settle({ problem: "" }); return; }
      settle({ problem: PROBLEMS[body.error as string] ?? PROBLEMS.failed });
    } catch {
      settle({ problem: PROBLEMS.failed });
    }
  }, []);

  // A question handed over in the address (from the search box or Today) is
  // asked once, then taken out of the address so a reload does not ask again.
  const handed = useRef(false);
  useEffect(() => {
    if (handed.current || !authReady || !ready || !active) return;
    handed.current = true;
    let q = "";
    try {
      const url = new URL(window.location.href);
      q = url.searchParams.get("q") ?? "";
      if (q) { url.searchParams.delete("q"); window.history.replaceState(window.history.state, "", url); }
    } catch { /* no address to read */ }
    if (q.trim()) void ask(q);
  }, [authReady, ready, active, ask]);

  useEffect(() => {
    if (turns.length) end.current?.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }, [turns]);

  if (!authReady || !ready) {
    return <p className="caption dim">Checking your subscription…</p>;
  }

  if (!active || denied) {
    return (
      <div className="stack" style={{ gap: "var(--gap-md)" }}>
        <div className="stack" style={{ gap: 6 }}>
          <div className="label-caps caption muted">The kind of thing you can ask</div>
          <div className="row wrap" style={{ gap: 6 }}>
            {EXAMPLES.map((example) => <span key={example} className="badge">{example}</span>)}
          </div>
        </div>
        <Locked what="Asking the site a question, and having it answered from tonight's pages," />
      </div>
    );
  }

  return (
    <div className="ask stack" style={{ gap: "var(--gap-lg)" }}>
      {turns.length === 0 && (
        <div className="stack" style={{ gap: 6 }}>
          <div className="label-caps caption muted">Try one</div>
          <div className="row wrap" style={{ gap: 6 }}>
            {EXAMPLES.map((example) => (
              <button key={example} type="button" className="badge ask-example" onClick={() => void ask(example)}>
                {example}
              </button>
            ))}
          </div>
        </div>
      )}

      {turns.length > 0 && (
        <div className="ask-thread" aria-live="polite">
          {turns.map((turn) => (
            <article key={turn.id} className="ask-turn">
              <h2 className="ask-question">{turn.question}</h2>
              {turn.pending && <p className="caption dim ask-pending">Reading tonight&rsquo;s pages…</p>}
              {turn.answer && <AskAnswer text={turn.answer} />}
              {turn.problem && <p className="footnote" style={{ margin: 0, color: "var(--loss)" }}>{turn.problem}</p>}
            </article>
          ))}
          <div ref={end} />
        </div>
      )}

      {spent ? (
        <div className="card footnote muted">
          That is today&rsquo;s {limit ?? ""} questions. They come back at midnight, New York time.
        </div>
      ) : (
        <form className="ask-form" onSubmit={(event) => { event.preventDefault(); void ask(draft); }}>
          <label htmlFor="ask-input" className="label-caps">
            {turns.length ? "Ask a follow-up" : "Ask a question"}
          </label>
          <div className="ask-form-row">
            <textarea id="ask-input" ref={input} rows={2} value={draft} maxLength={MAX_QUESTION}
                      placeholder="Top leading semis right now" enterKeyHint="send"
                      onChange={(event) => setDraft(event.target.value)}
                      onKeyDown={(event) => {
                        if (event.key === "Enter" && !event.shiftKey) { event.preventDefault(); void ask(draft); }
                      }} />
            <button type="submit" className="control primary" disabled={busy || !draft.trim()}>
              {busy ? "Asking…" : "Ask"}
            </button>
          </div>
          <p className="caption dim" style={{ margin: 0 }}>
            Answered from The Tape&rsquo;s own pages{session ? ` for the ${session} close` : " for the last close"}, not live prices.
            {left !== null && limit !== null ? ` ${left} of ${limit} questions left today.` : ""}
            {" "}A description of what the data shows, not advice.
          </p>
        </form>
      )}
    </div>
  );
}

/** One line on Today that hands a question to the Ask page. */
export function AskStrip() {
  const [draft, setDraft] = useState("");
  const go = (event: React.FormEvent) => {
    event.preventDefault();
    const q = draft.trim();
    window.location.assign(q ? `/ask?q=${encodeURIComponent(q.slice(0, MAX_QUESTION))}` : "/ask");
  };
  return (
    <form className="ask-strip" onSubmit={go}>
      <label htmlFor="ask-strip" className="label-caps">Ask The Tape</label>
      <input id="ask-strip" type="text" value={draft} maxLength={MAX_QUESTION} enterKeyHint="go"
             placeholder="Top leading semis right now" onChange={(event) => setDraft(event.target.value)} />
      <button type="submit" className="control">Ask</button>
    </form>
  );
}
