"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";

const PAGES = [
  ["/", "Mobility overview"],
  ["/signatures", "Mobility signatures"],
  ["/anomalies", "Anomaly explorer"],
  ["/impact", "Event impact"],
  ["/regions", "Regional reports"],
];

export default function Nav() {
  const here = usePathname();
  return (
    <nav aria-label="Main">
      {PAGES.map(([href, name]) => (
        <Link key={href} href={href} aria-current={here === href ? "page" : undefined}>
          {name}
        </Link>
      ))}
    </nav>
  );
}
