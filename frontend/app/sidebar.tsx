"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Icon } from "./icons";

const items = [
  { href: "/dashboard", label: "Dashboard", icon: "dashboard" },
  { href: "/", label: "Write reply", icon: "mail" },
  { href: "/drafts", label: "Drafts", icon: "drafts" },
] as const;

export function Sidebar() {
  const pathname = usePathname();
  return (
    <aside className="sidebar">
      <Link href="/dashboard" className="brand"><span className="brand-icon"><Icon name="mail" size={20} /></span><span>Email Assistant</span></Link>
      <nav className="side-nav" aria-label="Main navigation">
        {items.map((item) => {
          const active = item.href === "/" ? pathname === "/" || /^\/drafts\/[0-9a-f-]{36}$/i.test(pathname) : item.href === "/drafts" ? pathname === "/drafts" : pathname.startsWith(item.href);
          return <Link key={item.href} href={item.href} className={`nav-link${active ? " active" : ""}`} aria-current={active ? "page" : undefined}>
            <Icon name={item.icon} className="nav-icon" size={18} />{item.label}
          </Link>;
        })}
      </nav>
      <p className="sidebar-note">Drafts stay here until you’re ready to copy a reply.</p>
    </aside>
  );
}
