import "server-only";
import fs from "node:fs";
import path from "node:path";

/**
 * The handful of colours the link-preview image needs, read from tokens.css.
 *
 * A generated image is a server-rendered PNG, so it cannot read a CSS variable
 * at paint time the way every other surface does. Writing the hex values here
 * would make this the second place a colour is defined, and the two would drift
 * the first time the palette moved. So the stylesheet is parsed instead, and
 * tokens.css stays the only file where a colour is written down.
 *
 * The day palette is used: a link preview has no viewer theme to follow, and
 * the salmon paper is what makes a card recognisably this site's. It is the
 * stylesheet's first block; night is an override further down.
 */
const TOKENS = path.join(process.cwd(), "styles", "tokens.css");

function read(): Record<string, string> {
  const css = fs.readFileSync(TOKENS, "utf8");
  // Only the first block. The night edition's opens a line of its own; the
  // newline matters, because the file's header comment names the selector in
  // a sentence and cutting there left this with no tokens at all.
  const night = css.indexOf("\n[data-theme");
  const root = css.slice(0, night > 0 ? night : css.length);
  const out: Record<string, string> = {};
  for (const [, name, value] of root.matchAll(/--([\w-]+):\s*([^;]+);/g)) {
    if (!(name in out)) out[name] = value.trim();
  }
  return out;
}

let cached: Record<string, string> | null = null;

/**
 * The share cards' lookup. It was a second palette when the site shipped
 * dark and the cards were set on paper; day is the first block now, so the
 * two are one, and this name is kept for the cards that already use it.
 */
export function paperToken(name: string): string {
  return token(name);
}

export function token(name: string): string {
  if (!cached) cached = read();
  const value = cached[name];
  if (!value) {
    throw new Error(
      `tokens.css has no --${name}. The preview image reads its palette from ` +
      `the stylesheet so there is only one place a colour is written; a missing ` +
      `token should fail here rather than silently pick some other colour.`,
    );
  }
  return value;
}
