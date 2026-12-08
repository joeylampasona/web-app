import "server-only";
import { createClient } from "@supabase/supabase-js";

const PROJECT_URL = process.env.NEXT_PUBLIC_SUPABASE_URL;
const ANON = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;

/**
 * Whether the reader making this request has a subscription.
 *
 * Asked the same way everything else behind the paywall is: the reader's own
 * token goes to Postgres, and the policy on gated_content decides. A reader
 * who can read one row of it is a subscriber; one who cannot is not. Nothing
 * here knows what a subscription is, so there is no second rule to keep in
 * step with the first.
 *
 * "unknown" is a third answer and is not "no": the paywall is not configured,
 * or it could not be asked.
 */
export async function entitled(request: Request): Promise<"yes" | "no" | "unknown"> {
  if (!PROJECT_URL || !ANON) return "unknown";
  const authorization = request.headers.get("authorization") ?? "";
  if (!authorization) return "no";
  try {
    const supabase = createClient(PROJECT_URL, ANON, {
      global: { headers: { Authorization: authorization } },
      auth: { persistSession: false, autoRefreshToken: false },
    });
    const { data, error } = await supabase.from("gated_content").select("path").limit(1);
    if (error) return "unknown";
    return data && data.length > 0 ? "yes" : "no";
  } catch {
    return "unknown";
  }
}
