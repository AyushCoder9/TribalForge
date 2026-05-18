import type { Metadata } from "next";
import { Inter, IBM_Plex_Mono } from "next/font/google";
import { Nav } from "@/components/shell/Nav";
import { Footer } from "@/components/shell/Footer";
import { ThemeProvider } from "@/components/shell/ThemeProvider";
import "./globals.css";

const sans = Inter({
  subsets: ["latin"],
  variable: "--font-sans",
  display: "swap",
});

const mono = IBM_Plex_Mono({
  subsets: ["latin"],
  weight: ["400", "500"],
  variable: "--font-mono",
  display: "swap",
});

export const metadata: Metadata = {
  title: "TribalForge — auditable industrial diagnosis",
  description:
    "Domain-specific RAG + agent for industrial equipment diagnosis. Every diagnosis is auditable. Every release is eval-gated.",
};

// Inline theme script to prevent flash of wrong theme
const themeScript = `
(function() {
  try {
    var stored = localStorage.getItem('tf-theme');
    var theme = stored || (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
    if (theme === 'dark') document.documentElement.classList.add('dark');
  } catch (e) {}
})();
`;

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className={`${sans.variable} ${mono.variable}`}>
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeScript }} />
      </head>
      <body className="bg-bg text-ink min-h-screen antialiased">
        <ThemeProvider>
          <Nav />
          <main className="relative">{children}</main>
          <Footer />
        </ThemeProvider>
      </body>
    </html>
  );
}
