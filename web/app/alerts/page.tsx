import { AlertsPanel } from "@/components/AlertsPanel";
import { PushPanel } from "@/components/PushPanel";
import { SITE_NAME } from "@/lib/copy";

export const metadata = {
  title: `Alerts · ${SITE_NAME}`,
  description: "Be told when a stock on your watchlist reaches a price you set or its pivot, on your phone or by email.",
};

export default function AlertsPage() {
  return (
    <div className="page stack" style={{ gap: "var(--pad-lg)" }}>
      <div>
        <div className="eyebrow">You · alerts</div>
        <h1>Alerts</h1>
        <p className="muted" style={{ margin: 0, maxWidth: "62ch" }}>
          Star a stock and be told, on your phone or by email, when it reaches a price you set or
          its pivot, and by email on a night something worth knowing is filed about it.
        </p>
      </div>
      <PushPanel />
      <AlertsPanel />
    </div>
  );
}
