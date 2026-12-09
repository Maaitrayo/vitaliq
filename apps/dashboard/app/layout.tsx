import type { Metadata } from "next";
import type { ReactNode } from "react";
import { AppNavigation } from "../components/app-navigation";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "VITALIQ", template: "%s | VITALIQ" },
  description: "Your personal health dashboard.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>
        <a className="skip-link" href="#main-content">Skip to content</a>
        <div className="app-shell">
          <AppNavigation />
          <main className="main-content" id="main-content" tabIndex={-1}>
            {children}
          </main>
        </div>
      </body>
    </html>
  );
}
