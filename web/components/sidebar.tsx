"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Bot, Briefcase, Compass, Download, FileText, Inbox, LayoutDashboard, Mail, MailCheck, MessagesSquare, Scale, ScrollText,
} from "lucide-react";
import {
  Sidebar, SidebarContent, SidebarFooter, SidebarGroup, SidebarGroupContent, SidebarGroupLabel, SidebarHeader,
  SidebarMenu, SidebarMenuButton, SidebarMenuItem, SidebarRail,
} from "@/components/ui/sidebar";
import { useIsRecruiter } from "@/lib/auth";

type Item = { href: string; label: string; icon: typeof Inbox; recruiter?: boolean };
const WORK: Item[] = [
  { href: "/", label: "Overview", icon: LayoutDashboard },
  { href: "/inbox", label: "Inbox", icon: Inbox },
  { href: "/jobs", label: "Jobs", icon: Briefcase },
  { href: "/compare", label: "Compare", icon: MessagesSquare },
  { href: "/approvals", label: "Approvals", icon: MailCheck },
  { href: "/export", label: "Export", icon: Download },
  { href: "/audit", label: "Audit", icon: ScrollText },
  { href: "/bias", label: "Bias check", icon: Scale, recruiter: true },
];
const SETTINGS: Item[] = [
  { href: "/settings/models", label: "Models & keys", icon: Bot, recruiter: true },
  { href: "/settings/templates", label: "Email templates", icon: FileText, recruiter: true },
  { href: "/settings/gmail", label: "Gmail", icon: Mail },
];
export const PAGES = [...WORK, ...SETTINGS];

function Group({ label, items, path }: { label: string; items: Item[]; path: string }) {
  const recruiter = useIsRecruiter();
  const active = (href: string) => (href === "/" ? path === "/" : path.startsWith(href));
  return (
    <SidebarGroup>
      <SidebarGroupLabel className="text-sm">{label}</SidebarGroupLabel>
      <SidebarGroupContent>
        <SidebarMenu>
          {items.filter((i) => recruiter || !i.recruiter).map(({ href, label, icon: Icon }) => (
            <SidebarMenuItem key={href}>
              <SidebarMenuButton asChild isActive={active(href)} tooltip={label} size="lg" className="text-base">
                <Link href={href} aria-current={active(href) ? "page" : undefined}>
                  <Icon aria-hidden /> <span>{label}</span>
                </Link>
              </SidebarMenuButton>
            </SidebarMenuItem>
          ))}
        </SidebarMenu>
      </SidebarGroupContent>
    </SidebarGroup>
  );
}

/** The collapsible main navigation (Ctrl/⌘+B, or the button in the header). Recruiter-only pages are hidden for others. */
export function AppSidebar() {
  const path = usePathname();
  return (
    <Sidebar collapsible="icon" aria-label="Main">
      <SidebarHeader>
        <SidebarMenu>
          <SidebarMenuItem>
            <SidebarMenuButton asChild size="lg" tooltip="Scout">
              <Link href="/" className="font-bold tracking-tight">
                <Compass className="size-7! text-primary" aria-hidden /> <span className="text-2xl">Scout</span>
              </Link>
            </SidebarMenuButton>
          </SidebarMenuItem>
        </SidebarMenu>
      </SidebarHeader>
      <SidebarContent>
        <Group label="Hiring" items={WORK} path={path} />
        <Group label="Settings" items={SETTINGS} path={path} />
      </SidebarContent>
      <SidebarFooter className="px-4 pb-4 text-sm leading-snug text-muted-foreground group-data-[collapsible=icon]:hidden">
        Code ranks. The model reads and scores. A person approves every email.
      </SidebarFooter>
      <SidebarRail />
    </Sidebar>
  );
}
