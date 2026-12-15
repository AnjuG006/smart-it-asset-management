"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const LINKS = [["/", "Dashboard"], ["/employees", "Employees"], ["/assets", "IT Assets"], ["/subscriptions", "Subscriptions"]];

export default function Nav() {
  const path = usePathname();
  return (
    <nav className="nav">
      <strong>TechTrack</strong>
      {LINKS.map(([href, label]) => {
        const active = href === "/" ? path === "/" : path.startsWith(href);
        return <Link key={href} href={href} className={active ? "active" : ""}>{label}</Link>;
      })}
    </nav>
  );
}
