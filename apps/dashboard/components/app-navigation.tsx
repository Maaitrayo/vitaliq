"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Activity, Database, HeartPulse, LayoutDashboard, Moon } from "lucide-react";

const pages = [
  { href: "/", label: "Overview", icon: LayoutDashboard },
  { href: "/data-management", label: "Data management", icon: Database },
  { href: "/heart", label: "Heart", icon: HeartPulse },
  { href: "/sleep", label: "Sleep", icon: Moon },
  { href: "/activity", label: "Activity", icon: Activity },
];

export function AppNavigation() {
  const path = usePathname();

  return (
    <header className="shell-header">
      <div className="wordmark">
        <span className="brand-mark" aria-hidden="true" />
        VITALIQ
      </div>
      <nav aria-label="Main navigation">
        {pages.map(({ href, label, icon: Icon }) => (
          <Link key={href} href={href} prefetch={false} aria-current={
            path === href ? "page" : path.startsWith(`${href}/`) ? "location" : undefined
          }>
            <Icon size={18} aria-hidden="true" />
            {label}
          </Link>
        ))}
      </nav>
    </header>
  );
}
