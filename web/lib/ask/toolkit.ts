/**
 * What a lookup is, to the Ask box.
 *
 * A lookup has a name, a description written for the model that decides
 * whether to use it, a schema for its arguments and a function that reads the
 * published tree. Nothing in this file knows what the lookups are or where
 * their data lives.
 *
 * These were written for a public door that let a reader's own AI ask the
 * site (an MCP server, 2026-11). The door was closed in 2026-12: it was the
 * tidiest way to take the site's data in bulk, and the same questions are now
 * asked on the site itself, by a subscriber, through /api/ask.
 */

/** The subset of JSON Schema the tools' inputs are written in, and the only
 *  subset `problems` below understands. Kept this small on purpose: a schema
 *  the server publishes and then does not enforce is worse than none. */
export interface InputSchema {
  type: "object";
  properties: Record<string, {
    type: "string" | "integer" | "number" | "boolean";
    description: string;
    enum?: string[];
    pattern?: string;
    maxLength?: number;
    minimum?: number;
    maximum?: number;
  }>;
  required?: string[];
  additionalProperties: false;
}

export interface ToolResult {
  content: { type: "text"; text: string }[];
  isError?: boolean;
}

/** What a lookup is handed besides its arguments. */
export interface AskContext {
  /** False for a free account: its answers draw on the free pages only. */
  subscriber?: boolean;
  /** One of the subscriber's documents, read with the asker's own token so
   *  the database decides whether they may have it. Null when they may not,
   *  or when there is no such document. */
  gated: (path: string) => Promise<unknown | null>;
  /** The asker's own watchlist, read with their token. Empty when they have
   *  none or it could not be read. */
  watchlist?: () => Promise<string[]>;
}

export interface Tool {
  name: string;
  /** A short name a person would read in a client's list of tools. */
  title: string;
  /** Written for the model that will decide whether to call it. */
  description: string;
  inputSchema: InputSchema;
  run: (args: Record<string, unknown>, context: AskContext) => Promise<ToolResult> | ToolResult;
}

export function failed(message: string): ToolResult {
  return { content: [{ type: "text", text: message }], isError: true };
}

/** What is wrong with a tool's arguments, in a sentence a model can act on,
 *  or null when nothing is. */
export function problems(schema: InputSchema, args: Record<string, unknown>): string | null {
  for (const key of Object.keys(args)) {
    if (!(key in schema.properties)) {
      const known = Object.keys(schema.properties);
      return `Unknown argument "${key}". This tool takes ${
        known.length ? known.map((k) => `"${k}"`).join(", ") : "no arguments"}.`;
    }
  }
  for (const key of schema.required ?? []) {
    if (args[key] === undefined || args[key] === null) return `Missing required argument "${key}".`;
  }
  for (const [key, rule] of Object.entries(schema.properties)) {
    const value = args[key];
    if (value === undefined || value === null) continue;
    if (rule.type === "string") {
      if (typeof value !== "string") return `"${key}" must be a string.`;
      if (rule.maxLength !== undefined && value.length > rule.maxLength) {
        return `"${key}" is longer than ${rule.maxLength} characters.`;
      }
      if (rule.enum && !rule.enum.includes(value)) {
        return `"${key}" must be one of: ${rule.enum.join(", ")}.`;
      }
      if (rule.pattern && !new RegExp(rule.pattern).test(value)) {
        return `"${key}" is not in the expected form. ${rule.description}`;
      }
    } else if (rule.type === "integer") {
      if (typeof value !== "number" || !Number.isInteger(value)) return `"${key}" must be a whole number.`;
      if (rule.minimum !== undefined && value < rule.minimum) return `"${key}" must be at least ${rule.minimum}.`;
      if (rule.maximum !== undefined && value > rule.maximum) return `"${key}" must be at most ${rule.maximum}.`;
    } else if (rule.type === "number") {
      if (typeof value !== "number" || !Number.isFinite(value)) return `"${key}" must be a number.`;
      if (rule.minimum !== undefined && value < rule.minimum) return `"${key}" must be at least ${rule.minimum}.`;
      if (rule.maximum !== undefined && value > rule.maximum) return `"${key}" must be at most ${rule.maximum}.`;
    } else if (rule.type === "boolean") {
      if (typeof value !== "boolean") return `"${key}" must be true or false.`;
    }
  }
  return null;
}
