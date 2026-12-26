import type { Metadata } from "next";
import type { ReactNode } from "react";
import Nav from "@/lib/Nav";
import "maplibre-gl/dist/maplibre-gl.css";
import "./globals.css";

export const metadata: Metadata = {
  title: "CityPulse",
  description: "What is normal traffic, what is not, and how much an event changed it",
};

export default function Layout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>
        <header>
          <div>
            <strong>CityPulse</strong>
            <Nav />
          </div>
        </header>
        <main>{children}</main>
      </body>
    </html>
  );
}
