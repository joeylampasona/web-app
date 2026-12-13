"use client";

import { createContext, useContext } from "react";
import { openAsk } from "./AskBox";

/** Whether Ask is switched on for this site, set once in the providers. */
export const AskOnContext = createContext(false);

/**
 * "Ask about this": opens Ask with a starting question about the page the
 * reader is on. Nothing when Ask is off. The question is sent as soon as the
 * panel opens; a reader who is not a subscriber sees what Ask is instead.
 */
export function AskAbout({ question, label = "Ask about this" }: { question: string; label?: string }) {
  const on = useContext(AskOnContext);
  if (!on) return null;
  return (
    <button type="button" className="control ask-about" onClick={() => openAsk(question)}
            title={`Opens Ask with: ${question}`}>
      <span aria-hidden className="masthead-ask-dot" />{label}
    </button>
  );
}
