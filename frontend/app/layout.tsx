import type { Metadata } from "next";
import Link from "next/link";
import "./styles.css";

export const metadata: Metadata = {
  title: "Email Drafting Assistant",
  description: "Prepare and save a draft for an incoming email.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>
        <header className="site-header">
          <nav className="header-inner" aria-label="Main navigation">
            <Link href="/" className="brand">
              <span className="brand-icon" aria-hidden="true">✉</span>
              Email Drafting Assistant
            </Link>
          </nav>
        </header>
        <main className="workspace">{children}</main>
      </body>
    </html>
  );
}
