import type { Metadata, Viewport } from "next";
import Link from "next/link";

import "./globals.css";

export const metadata: Metadata = {
  title: { default: "SignalStack: AI, tech & Bangladesh news in 5 minutes", template: "%s · SignalStack" },
  description: "An AI-curated newsletter: the stories that matter in AI, tech, world and Bangladesh news, summarised.",
  openGraph: { title: "SignalStack", description: "Five minutes. Everything that matters.", type: "website" },
};

export const viewport: Viewport = { themeColor: "#070b14", width: "device-width", initialScale: 1 };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body id="top">
        <header className="topbar">
          <div className="wrap">
            <Link href="/" className="brand">SignalStack</Link>
            <nav>
              <Link href="/#pricing">Pricing</Link>
            </nav>
          </div>
        </header>
        {children}
        <footer className="footer">
          <div className="wrap">
            <span>© {new Date().getFullYear()} SignalStack by Trivora Dev</span>
          </div>
        </footer>
      </body>
    </html>
  );
}
