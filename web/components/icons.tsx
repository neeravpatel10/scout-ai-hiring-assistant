// Heroicons (solid, MIT) behind the names the app already uses. The size picks the drawn set, as the design asks:
// 16/solid in badges (size ≤ 16), 20/solid inline (≤ 20), 24/solid for navigation and headers.
import type { CSSProperties, SVGProps } from "react";
import * as H16 from "@heroicons/react/16/solid";
import * as H20 from "@heroicons/react/20/solid";
import * as H24 from "@heroicons/react/24/solid";

type HeroName = keyof typeof H24;
export type IconProps = Omit<SVGProps<SVGSVGElement>, "ref"> & { size?: number; strokeWidth?: number };
export type Icon = (props: IconProps) => React.JSX.Element;

function hero(name: HeroName): Icon {
  function HeroIcon({ size = 20, strokeWidth: _ignored, style, ...rest }: IconProps) {
    void _ignored; // lucide's prop; Heroicons solid have no stroke
    const set = (size <= 16 ? H16 : size <= 20 ? H20 : H24) as Record<string, typeof H24.HomeIcon>;
    const Svg = set[name] ?? H24[name];
    const box: CSSProperties = { width: size, height: size, flexShrink: 0, ...style }; // a size-* class still wins
    return <Svg aria-hidden={rest["aria-label"] ? undefined : true} {...rest} style={box} />;
  }
  HeroIcon.displayName = name;
  return HeroIcon;
}

export const AlertTriangle = hero("ExclamationTriangleIcon");
export const ArrowDown = hero("ArrowDownIcon");
export const ArrowLeft = hero("ArrowLeftIcon");
export const ArrowRight = hero("ArrowRightIcon");
export const ArrowUp = hero("ArrowUpIcon");
export const ArrowUpDown = hero("ArrowsUpDownIcon");
export const Bot = hero("SparklesIcon");
export const Briefcase = hero("BriefcaseIcon");
export const BriefcaseBusiness = Briefcase;
export const Check = hero("CheckIcon");
export const CheckCircle2 = hero("CheckCircleIcon");
export const ChevronDown = hero("ChevronDownIcon");
export const ChevronRight = hero("ChevronRightIcon");
export const ChevronUp = hero("ChevronUpIcon");
export const Circle = hero("MinusCircleIcon");
export const Clock = hero("ClockIcon");
export const Code2 = hero("CodeBracketIcon");
export const Cpu = hero("CpuChipIcon");
export const Download = hero("ArrowDownTrayIcon");
export const ExternalLink = hero("ArrowTopRightOnSquareIcon");
export const FileDown = hero("DocumentArrowDownIcon");
export const FileSpreadsheet = hero("TableCellsIcon");
export const FileText = hero("DocumentTextIcon");
export const FolderOpen = hero("FolderOpenIcon");
export const GripVertical = hero("EllipsisVerticalIcon");
export const HelpCircle = hero("QuestionMarkCircleIcon");
export const Inbox = hero("InboxIcon");
export const Info = hero("InformationCircleIcon");
export const KanbanSquare = hero("ViewColumnsIcon");
export const KeyRound = hero("KeyIcon");
export const LayoutDashboard = hero("Squares2X2Icon");
export const ListOrdered = hero("NumberedListIcon");
export const Loader2 = hero("ArrowPathIcon");
export const LogIn = hero("ArrowRightEndOnRectangleIcon");
export const LogOut = hero("ArrowRightStartOnRectangleIcon");
export const Mail = hero("EnvelopeIcon");
export const MailCheck = hero("EnvelopeOpenIcon");
export const MessagesSquare = hero("ChatBubbleLeftRightIcon");
export const Moon = hero("MoonIcon");
export const PanelLeft = hero("Bars3Icon");
export const Play = hero("PlayIcon");
export const Plug = hero("BoltIcon");
export const Plus = hero("PlusIcon");
export const Quote = hero("ChatBubbleBottomCenterTextIcon");
export const Radar = hero("SignalIcon");
export const Radio = hero("SignalIcon");
export const RefreshCw = hero("ArrowPathIcon");
export const RotateCcw = hero("ArrowUturnLeftIcon");
export const Save = hero("ArrowDownOnSquareIcon");
export const Scale = hero("ScaleIcon");
export const ScanSearch = hero("DocumentMagnifyingGlassIcon");
export const ScrollText = hero("ClipboardDocumentListIcon");
export const Search = hero("MagnifyingGlassIcon");
export const Send = hero("PaperAirplaneIcon");
export const ShieldCheck = hero("ShieldCheckIcon");
export const Sparkles = hero("SparklesIcon");
export const Sun = hero("SunIcon");
export const Trash2 = hero("TrashIcon");
export const Upload = hero("ArrowUpTrayIcon");
export const UserCheck = hero("UserIcon");
export const UserPlus = hero("UserPlusIcon");
export const UserRound = hero("UserCircleIcon");
export const Users = hero("UserGroupIcon");
export const X = hero("XMarkIcon");
export const XCircle = hero("XCircleIcon");
export const Bell = hero("BellIcon");
export const Home = hero("HomeIcon");
export const Funnel = hero("FunnelIcon");
export const Calendar = hero("CalendarDaysIcon");
export const ChartBar = hero("ChartBarIcon");
export const Pencil = hero("PencilSquareIcon");
export const Bolt = hero("BoltIcon");
export const MapPin = hero("MapPinIcon");
export const Trash = hero("TrashIcon");
export const Key = hero("KeyIcon");
export const Document = hero("DocumentTextIcon");

// the names shadcn/ui's generated components import
export { Check as CheckIcon, ChevronDown as ChevronDownIcon, ChevronRight as ChevronRightIcon, ChevronUp as ChevronUpIcon };
export { CheckCircle2 as CircleCheckIcon, Info as InfoIcon, Loader2 as Loader2Icon, XCircle as OctagonXIcon };
export { PanelLeft as PanelLeftIcon, Search as SearchIcon, AlertTriangle as TriangleAlertIcon, X as XIcon };
