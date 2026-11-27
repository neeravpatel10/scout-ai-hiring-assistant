"use client";
import { Suspense } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Briefcase, Compass, Download, Inbox, LayoutDashboard, Mail, MailCheck, MessagesSquare, ScrollText } from "lucide-react";

const NAV = [
  { href: "/", label: "Overview", icon: LayoutDashboard },
  { href: "/inbox", label: "Inbox", icon: Inbox },
  { href: "/jobs", label: "Jobs", icon: Briefcase },
  { href: "/compare", label: "Compare", icon: MessagesSquare },
  { href: "/approvals", label: "Approvals", icon: MailCheck },
  { href: "/export", label: "Export", icon: Download },
  { href: "/audit", label: "Audit", icon: ScrollText },
  { href: "/settings/gmail", label: "Gmail", icon: Mail },
];

function Links({ path }: { path: string | null }) {
  const active = (href: string) => path !== null && (href === "/" ? path === "/" : path.startsWith(href));
  return (
    <ul className="flex flex-col gap-1">
      {NAV.map(({ href, label, icon: Icon }) => (
        <li key={href}>
          <Link
            href={href}
            aria-current={active(href) ? "page" : undefined}
            className={`flex items-center gap-3 rounded-lg px-3 py-2.5 font-medium transition ${
              active(href) ? "bg-accent-soft text-accent" : "text-slate-700 hover:bg-slate-100"
            }`}
          >
            <Icon size={20} aria-hidden /> {label}
          </Link>
        </li>
      ))}
    </ul>
  );
}

// The path is runtime data under Cache Components: the links prerender without a highlight, then it streams in.
function ActiveLinks() {
  return <Links path={usePathname()} />;
}

export function Sidebar() {
  return (
    <nav aria-label="Main" className="sticky top-0 flex h-screen w-60 flex-col px-3 py-5">
      <Link href="/" className="mb-6 flex items-center gap-2 px-3 text-2xl font-bold tracking-tight">
        <Compass className="text-accent" size={28} aria-hidden /> Scout
      </Link>
      <Suspense fallback={<Links path={null} />}>
        <ActiveLinks />
      </Suspense>
      <p className="mt-auto px-3 text-sm leading-snug text-muted">
        Code ranks. The model reads and scores. A person approves every email.
      </p>
    </nav>
  );
}
