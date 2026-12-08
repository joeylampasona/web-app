import { AlertsPanel } from "@/components/AlertsPanel";
import { SITE_NAME } from "@/lib/copy";

export const metadata = {
  title: `Alerts · ${SITE_NAME}`,
  description: "An email when a stock on your watchlist closes above its pivot.",
};

export default function AlertsPage() {
  return (
    <div className="page stack" style={{ gap: "var(--pad-lg)" }}>
      <div>
        <div className="eyebrow">You · alerts</div>
        <h1>Alerts</h1>
        <p className="muted" style={{ margin: 0, maxWidth: "62ch" }}>
          Star a stock and be told the night it closes above its pivot.
        </p>
      </div>
      <AlertsPanel />
    </div>
  );
}
