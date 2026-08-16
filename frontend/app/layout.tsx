import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Marble Visual Search",
  description: "Find visually similar marble slabs from your inventory.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body>{children}</body></html>;
}
