"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Bot, Briefcase, Download, FileText, Inbox, LayoutDashboard, Mail, MailCheck, MessagesSquare, Scale, ScrollText,
} from "@/components/icons";
import {
  Sidebar, SidebarContent, SidebarFooter, SidebarGroup, SidebarGroupContent, SidebarGroupLabel, SidebarHeader,
  SidebarMenu, SidebarMenuButton, SidebarMenuItem, SidebarRail,
} from "@/components/ui/sidebar";
import { useIsRecruiter } from "@/lib/auth";
import { LogoMark } from "./logo";
import { UserCard } from "./user-card";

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
      <SidebarGroupLabel className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">{label}</SidebarGroupLabel>
      <SidebarGroupContent>
        <SidebarMenu>
          {items.filter((i) => recruiter || !i.recruiter).map(({ href, label, icon: Icon }) => (
            <SidebarMenuItem key={href}>
              <SidebarMenuButton asChild isActive={active(href)} tooltip={label} size="lg"
                className="text-base font-medium text-foreground/85 data-[active=true]:font-semibold data-[active=true]:text-sidebar-accent-foreground [&[data-active=true]_svg]:text-primary">
                <Link href={href} aria-current={active(href) ? "page" : undefined}>
                  <Icon size={24} className="size-5!" /> <span>{label}</span>
                </Link>
              </SidebarMenuButton>
            </SidebarMenuItem>
          ))}
        </SidebarMenu>
      </SidebarGroupContent>
    </SidebarGroup>
  );
}

/** The collapsible main navigation (Ctrl/⌘+B, or the button in the top bar), the user card at the bottom. Recruiter-only pages are hidden for others. */
export function AppSidebar() {
  const path = usePathname();
  return (
    <Sidebar collapsible="icon" aria-label="Main">
      <SidebarHeader>
        <SidebarMenu>
          <SidebarMenuItem>
            <SidebarMenuButton asChild size="lg" tooltip="Scout">
              <Link href="/" className="gap-2.5">
                <LogoMark size={30} /> <span className="font-[family-name:var(--font-heading)] text-2xl font-extrabold tracking-tight">Scout</span>
              </Link>
            </SidebarMenuButton>
          </SidebarMenuItem>
        </SidebarMenu>
      </SidebarHeader>
      <SidebarContent>
        <Group label="Hiring" items={WORK} path={path} />
        <Group label="Settings" items={SETTINGS} path={path} />
      </SidebarContent>
      <SidebarFooter className="p-3">
        <UserCard />
      </SidebarFooter>
      <SidebarRail />
    </Sidebar>
  );
}
