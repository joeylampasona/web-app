import type { Metadata, Viewport } from "next";
import "./globals.css";
import { Providers } from "./providers";
import { SITE_NAME, TAGLINE } from "@/lib/copy";
import { hasData } from "@/lib/data";
import { buildTape } from "@/lib/tape";

/**
 * The address the site is served from, so relative preview-image URLs resolve.
 * Vercel supplies VERCEL_URL per deployment; the explicit variable wins so a
 * custom domain can override it, and localhost is the fallback for development.
 */
const SITE_URL =
  process.env.NEXT_PUBLIC_SITE_URL ??
  (process.env.VERCEL_PROJECT_PRODUCTION_URL
    ? `https://${process.env.VERCEL_PROJECT_PRODUCTION_URL}`
    : process.env.VERCEL_URL
      ? `https://${process.env.VERCEL_URL}`
      : "http://localhost:3000");

/** Whether the Ask box has been given a key to ask with. Until it has, the
 *  site does not show a way in to something that would only say "not yet". */
const ASK_ON = Boolean(process.env.ANTHROPIC_API_KEY);

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  title: SITE_NAME,
  description: TAGLINE,
  // The banner is a fixed image rather than a generated one, so it is named
  // here instead of by app/opengraph-image. Drawn as the pink sheet's front
  // page (2026-12). A new banner takes a new file name: sites that show
  // previews keep a picture by its address.
  openGraph: {
    type: "website",
    siteName: SITE_NAME,
    title: SITE_NAME,
    description: TAGLINE,
    images: [{ url: "/banner-pink-sheet.png", width: 1200, height: 630,
               alt: "The Tape: the market, read after every close" }],
  },
  twitter: { card: "summary_large_image", title: SITE_NAME,
             description: TAGLINE, images: ["/banner-pink-sheet.png"] },
  manifest: "/manifest.webmanifest",
  // The version on the end of each address is there because a browser and a
  // home screen keep the picture they were given, by address, so a new icon
  // needs a new address.
  // A tab wants a small icon and a search engine a multiple of 48, so each
  // is given its own size instead of one large picture to shrink. The .ico is
  // also at /favicon.ico, the address a browser tries without being told to,
  // which answered 404 and left desktops showing whatever they had kept.
  icons: {
    icon: [
      { url: "/favicon.ico?v=3", sizes: "48x48" },
      { url: "/icon-32.png?v=3", type: "image/png", sizes: "32x32" },
      { url: "/icon-48.png?v=3", type: "image/png", sizes: "48x48" },
      { url: "/icon-192.png?v=3", type: "image/png", sizes: "192x192" },
    ],
    shortcut: "/favicon.ico?v=3",
    apple: "/apple-touch-icon.png?v=2",
  },
  appleWebApp: { capable: true, statusBarStyle: "default", title: SITE_NAME },
  other: { "apple-mobile-web-app-capable": "yes" },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  viewportFit: "cover",
  // The page canvas, --surface-0, for each edition. Browser chrome cannot read
  // a CSS variable, so tokens.css repeats these as --theme-color.
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#FFF1E5" },
    { media: "(prefers-color-scheme: dark)", color: "#15110E" },
  ],
};

/**
 * Sets the edition before the first paint. Without it a reader on the night
 * edition saw a flash of salmon on every page load: the server can only ship
 * one theme, and the stored choice lives in the browser. Kept to a few lines
 * and free of anything that can throw past its own try.
 */
const EDITION = `try{var t=localStorage.getItem("theme");if(t!=="light"&&t!=="dark")t=matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light";document.documentElement.dataset.theme=t}catch(e){}`;

export default function RootLayout({ children }: { children: React.ReactNode }) {
  // Day is shipped as the initial state; the script above corrects it before
  // paint for a reader who chose night or whose device asks for dark.
  return (
    <html lang="en" data-theme="light" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: EDITION }} />
        {/* Four faces: Playfair Display for headlines, Newsreader for
            sentences meant to be read, Hanken Grotesk for labels and
            controls, JetBrains Mono for every figure. */}
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <link
          rel="stylesheet"
          href="https://fonts.googleapis.com/css2?family=Hanken+Grotesk:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600;700&family=Newsreader:ital,opsz,wght@0,6..72,400..600;1,6..72,400..600&family=Playfair+Display:wght@700;800;900&display=swap"
        />
      </head>
      <body>
        <Providers tape={hasData() ? buildTape() : null} ask={ASK_ON}>{children}</Providers>
      </body>
    </html>
  );
}
