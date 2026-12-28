import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";
import { Inter } from "next/font/google";
import BackofficeNavigation from "@/components/BackofficeNavigation";
import ClientLayout from "@/components/ClientLayout";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
  weight: "400",
  display: "swap",
});

export const metadata: Metadata = {
  title: "HealthCore — Backoffice",
  description: "Internal administration dashboard for HealthCore operations.",
  icons: {
    icon: "/favicon.svg",
  },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html
      lang="en"
      className={`${inter.variable} h-full antialiased`}
    >
      <body className="min-h-full flex flex-col bg-gray-50">
        <header className="sticky top-0 z-10 border-b border-gray-200 bg-white shadow-sm">
          <div className="mx-auto flex h-14 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
            <Link
              href="/"
              className="flex items-center gap-3"
              aria-label="HC HealthCore Staff — backoffice home"
            >
              <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#0016a2] text-sm font-bold text-white">
                HC
              </span>
              <span className="text-sm font-semibold text-[#0016a2]">HealthCore</span>
              <span className="rounded-full bg-amber-200 px-2 py-0.5 text-[11px] font-medium text-amber-900">
                Staff
              </span>
            </Link>
            <BackofficeNavigation />
          </div>
        </header>

        <main className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
          <ClientLayout>{children}</ClientLayout>
        </main>

        <footer className="border-t border-gray-200 bg-white mt-auto">
          <div className="mx-auto max-w-7xl px-4 py-6 sm:px-6 lg:px-8">
            <p className="text-xs text-gray-500">
              &copy; 2026 HealthCore Digital &mdash; Internal backoffice
            </p>
          </div>
        </footer>
      </body>
    </html>
  );
}