import type { Metadata } from "next";
import { AskBox } from "@/components/AskBox";
import { SITE_NAME } from "@/lib/copy";
import { getMeta } from "@/lib/data";
import { longDate } from "@/lib/format";

export const metadata: Metadata = {
  title: `Ask — ${SITE_NAME}`,
  description: "Ask a question about the market or a stock and have it answered from the site's own pages for the last close.",
};

/**
 * Ask The Tape.
 *
 * Replaced the public door that let a reader's own AI query the site
 * (2026-12). The same lookups, asked here instead: by a subscriber, on the
 * site, with a daily count, and with every answer pointing back at a page.
 */
export default function AskPage() {
  const meta = getMeta();
  return (
    <div className="page stack" style={{ gap: "var(--pad-lg)" }}>
      <div>
        <div className="eyebrow">You · ask</div>
        <h1>Ask The Tape</h1>
        <p className="muted" style={{ margin: 0, maxWidth: "64ch" }}>
          Ask about a stock, a group or the market in your own words. The answer is read from
          tonight&rsquo;s pages and says where on the site to look next.
        </p>
      </div>
      {process.env.ANTHROPIC_API_KEY ? (
        <AskBox session={meta?.as_of ? longDate(meta.as_of) : null} />
      ) : (
        <div className="card muted footnote">Ask is not switched on yet.</div>
      )}
    </div>
  );
}
