import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import "./globals.css";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "AI Personal Assistant",
  description: "Your AI personal assistant platform",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="en"
      className={`${geistSans.variable} ${geistMono.variable} h-full antialiased`}
    >
      <body className="min-h-full flex flex-col">
        <header className="border-b border-border bg-card/80 backdrop-blur-sm">
          <div className="mx-auto max-w-7xl px-4 py-3 flex items-center gap-6">
            <a href="/" className="font-semibold text-foreground flex items-center gap-2">
              <span className="text-lg">🤖</span>
              <span>AI Assistant</span>
            </a>
            <nav className="flex items-center gap-4 text-sm">
              <a href="/" className="text-muted-foreground hover:text-foreground transition-colors">
                Dashboard
              </a>
              <a href="/conversations" className="text-muted-foreground hover:text-foreground transition-colors">
                Conversations
              </a>
              <a href="/memories" className="text-muted-foreground hover:text-foreground transition-colors">
                Memories
              </a>
              <a href="/tool-invocations" className="text-muted-foreground hover:text-foreground transition-colors">
                Tools
              </a>
            </nav>
          </div>
        </header>
        <main className="flex-1">
          {children}
        </main>
        <footer className="border-t border-border px-4 py-3 text-center text-xs text-muted-foreground">
          AI Personal Assistant
        </footer>
      </body>
    </html>
  );
}
