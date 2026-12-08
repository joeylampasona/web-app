import Link from "next/link";
import { SCREENS } from "@/lib/nav";
import { screenClass } from "@/lib/screenColour";
import { DirectionArrow, ScreenGlyph } from "./ScreenGlyph";

/**
 * The thirteen screens as a row of chips, each with its shape.
 *
 * They were thirteen entries in the sidebar. A reader on one screen's page
 * wants the other twelve one tap away and nowhere else, so they sit here, on
 * the Setups pages, and the sidebar that carried them is gone. `counts` puts
 * tonight's fresh breakouts beside each name when the caller has them.
 */
export function ScreenPicker({ current, counts }: {
  current?: string;
  counts?: Record<string, number>;
}) {
  return (
    <nav className="screen-picker" aria-label="Screens">
      {SCREENS.map((s) => {
        const href = `/stocks/setups/${s.key}`;
        return (
          <Link key={s.key} href={href} title={s.blurb}
                aria-current={s.key === current ? "page" : undefined}>
            <span className={screenClass(s.key)} style={{ display: "flex" }}>
              <ScreenGlyph href={href} size={18} />
            </span>
            {s.title}
            <DirectionArrow href={href} />
            {counts?.[s.key] ? <span className="mono screen-picker-n">{counts[s.key]}</span> : null}
          </Link>
        );
      })}
    </nav>
  );
}
