import type { Metadata } from "next";
import { Sidebar } from "./sidebar";
import "./styles.css";

export const metadata: Metadata = {
  title: "Email Drafting Assistant",
  description: "Prepare and save a draft for an incoming email.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>
        <div className="app-shell"><Sidebar /><main className="workspace">{children}</main></div>
      </body>
    </html>
  );
}
