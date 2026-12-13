"use client";

import { AuthProvider } from "@/lib/auth";
import { AskOnContext } from "@/components/AskAbout";
import { ResumePlace } from "@/components/ResumePlace";
import { Shell } from "@/components/Shell";
import { StockDrawerProvider } from "@/components/StockDrawer";
import { BarsProvider } from "@/lib/useBars";
import { QuotesProvider } from "@/lib/useQuotes";
import { WatchlistProvider } from "@/lib/useWatchlist";
import type { TapeData } from "@/lib/tape";

export function Providers({ children, tape, ask }: {
  children: React.ReactNode; tape: TapeData | null; ask: boolean;
}) {
  return (
    <AskOnContext.Provider value={ask}>
    <AuthProvider>
      <ResumePlace />
      <WatchlistProvider>
        <BarsProvider>
          <QuotesProvider>
            <StockDrawerProvider>
              <Shell tape={tape} ask={ask}>{children}</Shell>
            </StockDrawerProvider>
          </QuotesProvider>
        </BarsProvider>
      </WatchlistProvider>
    </AuthProvider>
    </AskOnContext.Provider>
  );
}
