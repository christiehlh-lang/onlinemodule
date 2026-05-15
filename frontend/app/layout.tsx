import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "SHeLL Health Literacy Editor",
  description:
    "Automated assessment of written health information: readability, complex language, passive voice, and text structure.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <a href="#main" className="skip-link">
          Skip to main content
        </a>
        {children}
      </body>
    </html>
  );
}
