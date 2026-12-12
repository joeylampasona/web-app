"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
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
      // A bold run can hold a link: "**[FET](/stocks/FET)**" printed the
      // brackets and the path as text before this read inside it too.
      out.push(<strong key={`${key}-${n}`}>{inline(match[3], `${key}-${n}`)}</strong>);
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

/** Open the Ask panel from anywhere, with a question to ask or without. */
export const OPEN_ASK = "tape:open-ask";
export function openAsk(question = "") {
  window.dispatchEvent(new CustomEvent<string>(OPEN_ASK, { detail: question }));
}

export function AskBox({ session, panel = false, handed: handedOver, focusKey = 0 }: {
  session: string | null;
  /** In the drop-down panel: the thread scrolls inside it and the form stays put. */
  panel?: boolean;
  /** A question passed in from elsewhere on the site, asked once per `n`. */
  handed?: { text: string; n: number } | null;
  /** Changes each time the panel opens, to put the cursor in the box. */
  focusKey?: number;
}) {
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

  const asked = useRef(0);
  useEffect(() => {
    if (!handedOver || handedOver.n === asked.current || !authReady || !ready || !active) return;
    asked.current = handedOver.n;
    if (handedOver.text.trim()) void ask(handedOver.text);
  }, [handedOver, authReady, ready, active, ask]);

  useEffect(() => {
    if (focusKey && active) input.current?.focus({ preventScroll: true });
  }, [focusKey, active, ready]);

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
    <div className={panel ? "ask ask--panel" : "ask stack"} style={panel ? undefined : { gap: "var(--gap-lg)" }}>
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
          <label htmlFor={panel ? "ask-panel-input" : "ask-input"} className="label-caps">
            {turns.length ? "Ask a follow-up" : "Ask a question"}
          </label>
          <div className="ask-form-row">
            <textarea id={panel ? "ask-panel-input" : "ask-input"} ref={input} rows={2} value={draft} maxLength={MAX_QUESTION}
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

/** One line on Today that opens the Ask panel with the question in it. */
export function AskStrip() {
  const [draft, setDraft] = useState("");
  const go = (event: React.FormEvent) => {
    event.preventDefault();
    openAsk(draft.trim().slice(0, MAX_QUESTION));
    setDraft("");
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

/**
 * Ask, from anywhere.
 *
 * The panel drops down from the Ask button beside the search box. Once the
 * masthead has scrolled out of sight a small bubble takes the button's place
 * in the corner, so the question that occurs to a reader half-way down a page
 * does not cost them their place on it.
 *
 * The conversation lives here, in the frame, and not on a page: it is still
 * there after following a link in an answer, and after closing the panel.
 */
export function AskLauncher({ session }: { session: string | null }) {
  const pathname = usePathname();
  const [open, setOpen] = useState(false);
  const [used, setUsed] = useState(false);
  const [handed, setHanded] = useState<{ text: string; n: number } | null>(null);
  const [focusKey, setFocusKey] = useState(0);
  const [away, setAway] = useState(false);
  const [spot, setSpot] = useState<{ top: number; right: number } | null>(null);
  const panel = useRef<HTMLDivElement>(null);
  const onAskPage = pathname === "/ask";

  // Where the masthead's own button is, if it is on screen: the panel hangs
  // from it. Off screen, the panel rises from the corner bubble instead.
  const place = useCallback(() => {
    const button = document.querySelector<HTMLElement>(".masthead-ask");
    const box = button?.getBoundingClientRect();
    if (box && box.width > 0 && box.bottom > 0 && box.top < window.innerHeight) {
      setSpot({ top: Math.round(box.bottom + 10), right: Math.max(8, Math.round(window.innerWidth - box.right)) });
    } else {
      setSpot(null);
    }
  }, []);

  useEffect(() => {
    const onOpen = (event: Event) => {
      const question = (event as CustomEvent<string>).detail ?? "";
      // The Ask page is the same thing at full size; there the question goes
      // to the page and no panel opens over it.
      if (window.location.pathname === "/ask") {
        if (question) window.location.assign(`/ask?q=${encodeURIComponent(question)}`);
        else document.getElementById("ask-input")?.focus();
        return;
      }
      place();
      setUsed(true);
      // The button opens the panel and puts it away again; a question always opens it.
      setOpen((was) => (question ? true : !was));
      setFocusKey((n) => n + 1);
      if (question) setHanded((last) => ({ text: question, n: (last?.n ?? 0) + 1 }));
    };
    window.addEventListener(OPEN_ASK, onOpen);
    return () => window.removeEventListener(OPEN_ASK, onOpen);
  }, [place]);

  // Following a link out of an answer puts the panel away; the thread is kept.
  useEffect(() => { setOpen(false); }, [pathname]);

  useEffect(() => {
    if (!open) return;
    const onKey = (event: KeyboardEvent) => { if (event.key === "Escape") setOpen(false); };
    const onDown = (event: MouseEvent) => {
      const target = event.target as HTMLElement | null;
      if (panel.current?.contains(target) || target?.closest(".masthead-ask, .ask-bubble")) return;
      setOpen(false);
    };
    window.addEventListener("keydown", onKey);
    window.addEventListener("mousedown", onDown);
    return () => { window.removeEventListener("keydown", onKey); window.removeEventListener("mousedown", onDown); };
  }, [open]);

  useEffect(() => {
    const bar = document.querySelector(".masthead-bar");
    if (!bar || typeof IntersectionObserver === "undefined") return;
    const watch = new IntersectionObserver((entries) => {
      const entry = entries[entries.length - 1];
      if (entry) setAway(!entry.isIntersecting);
    });
    watch.observe(bar);
    return () => watch.disconnect();
  }, []);

  return (
    <>
      {away && !open && !onAskPage && (
        <button type="button" className="ask-bubble" onClick={() => openAsk()}
                aria-label="Ask The Tape" title="Ask The Tape">
          Ask
        </button>
      )}
      {used && (
        <div ref={panel} className="ask-panel" hidden={!open} role="dialog" aria-label="Ask The Tape"
             data-at={spot ? "top" : "corner"}
             style={spot ? { top: spot.top, right: spot.right } : undefined}>
          <div className="ask-panel-head">
            <span className="label-caps">Ask The Tape</span>
            <span className="row" style={{ gap: 14 }}>
              <Link href="/ask" className="caption dim" style={{ textDecoration: "underline" }}>Full page</Link>
              <button type="button" className="ask-panel-close" onClick={() => setOpen(false)} aria-label="Close">×</button>
            </span>
          </div>
          <AskBox session={session} panel handed={handed} focusKey={focusKey} />
        </div>
      )}
    </>
  );
}
