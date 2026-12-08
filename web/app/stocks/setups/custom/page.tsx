import { CustomScreenPanel } from "@/components/CustomScreenPanel";
import { DataBanner, NoData } from "@/components/DataBanner";
import { EAGER_CHARTS, barsFor, getAllLearn, getAllScreens, getMeta, hasData } from "@/lib/data";
import { ViewSwitch } from "@/components/ViewSwitch";

export default function CustomScreenPage() {
  if (!hasData()) return <NoData />;
  const files = getAllScreens();
  const symbols = files.flatMap((file) =>
    Object.values(file.setups).flat().map((setup) => setup.symbol));
  return (
    <div className="page">
      <ViewSwitch set="setups" />
      <DataBanner meta={getMeta()} />
      <div className="eyebrow">Stocks · setups</div>
      <h1 style={{ marginBottom: "var(--gap-sm)" }}>Move the dials yourself</h1>
      <p className="muted footnote">
        Every dial below is generated from the same schema the detectors read, so what
        you see here is exactly what the code checks.
      </p>
      <CustomScreenPanel learn={getAllLearn()} files={files}
                         bars={barsFor([...new Set(symbols)].slice(0, EAGER_CHARTS))} />
    </div>
  );
}
