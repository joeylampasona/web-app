import { InstallGuide } from "@/components/InstallGuide";
import { SITE_NAME } from "@/lib/copy";

export const metadata = {
  title: `Add the app · ${SITE_NAME}`,
  description: "Put The Tape on your phone's home screen: the steps for iPhone and Android, with pictures.",
};

/** /app: the one address to hand somebody who wants The Tape on their phone.
 *  It needs no market data, so it stands on a night the data does not. */
export default function AppPage() {
  return (
    <div className="page stack sector-page" style={{ gap: "var(--pad-xl)" }}>
      <header className="sx-hero">
        <h1 className="sx-title">Add the app</h1>
        <p className="sx-dek">
          Put The Tape on your home screen. It opens full screen like any other app and keeps your
          place when you step away. Free, with nothing to download from a store.
        </p>
      </header>
      <InstallGuide />
    </div>
  );
}
