# Credits: Scout web

Every UI library and component the web app uses, with its licence. Checked on 2026-11-27 with `npm view <package> license`
and a scan of the whole production dependency tree.

## Components copied into this repo (`components/ui/`, `hooks/use-mobile.ts`)

| What | Author | Source | Licence |
|---|---|---|---|
| shadcn/ui: alert-dialog, badge, button, card, checkbox, command, dialog, dropdown-menu, input, input-group, label, popover, select, separator, sheet, sidebar, skeleton, sonner, switch, table, tabs, textarea, tooltip (style `radix-nova`) | shadcn | https://ui.shadcn.com, added with `npx shadcn@4.23.1 add …` | MIT |

Local changes: the shadcn components import their icons from `components/icons.tsx` (Heroicons) instead of lucide;
`components/ui/sidebar.tsx` is 14rem wide (the 18px base makes 16rem too wide), and
`hooks/use-mobile.ts` was rewritten with `useSyncExternalStore` (React 19's lint rule forbids `setState` in an effect).

### 21st.dev

The v4 contract asked for 21st.dev community components where the licence allows. On 2026-11-27, every
`https://21st.dev/r/<author>/<component>` install URL returned **403 "Authentication required"**, for example
`/r/shadcn/button` and `/r/aceternity/sidebar`. The shadcn CLI needs an account sign-in to use them, and an
anonymous build cannot. So, as the contract allows, the plain shadcn/ui equivalents are used and **no 21st.dev
component is included**. To add one later, use only a component whose page or repo says MIT, Apache-2.0 or BSD,
and whose dependencies are permissive too (no GSAP). Then record it in this file.

## npm packages the UI depends on

| Package | Version | Used for | Licence |
|---|---|---|---|
| next | 16.4.6 | the framework | MIT |
| react, react-dom | 19.3 | UI | MIT |
| tailwindcss, @tailwindcss/turbopack | 4.3 | styles | MIT |
| shadcn | 4.23.1 | `shadcn/tailwind.css` + the CLI | MIT |
| radix-ui | 1.8.1 | accessible primitives behind shadcn/ui | MIT |
| cn | 0.5.2 | class-name merging (shadcn's `clsx` + `tailwind-merge` replacement) | MIT |
| class-variance-authority | 0.7.1 | button/badge variants | Apache-2.0 |
| tw-animate-css | 1.4.0 | enter/exit animations | MIT |
| cmdk | 1.1.1 | the Ctrl/⌘+K command palette | MIT |
| sonner | 2.0.8 | toasts | MIT |
| next-themes | 0.4.6 | light/dark mode | MIT |
| @dnd-kit/core | 6.3.1 | drag and drop on the pipeline board | MIT |
| @heroicons/react | 2.2.0 | icons (solid: 24 for navigation and headers, 20 inline, 16 in badges), behind `components/icons.tsx` | MIT |
| @fontsource-variable/inter | 5.3.0 | the body and table font (Inter, by Rasmus Andersson), self-hosted | OFL-1.1 (font), MIT (package) |
| @fontsource-variable/plus-jakarta-sans | 5.3.0 | the heading font (Plus Jakarta Sans, by Tokotype), self-hosted | OFL-1.1 (font), MIT (package) |
| @playwright/test (dev) | 1.65.1 | end-to-end tests | Apache-2.0 |

The whole production tree is MIT, ISC, Apache-2.0, BSD, BlueOak-1.0.0 or 0BSD, with two exceptions that come with
Next.js itself and were not added by Scout:
- `sharp`'s prebuilt libvips binaries (`@img/sharp-*`) are Apache-2.0 AND LGPL-3.0-or-later. They are used by
  Next's image optimisation and are dynamically linked.
- `caniuse-lite` (browser support data) is CC-BY-4.0.

## Removed in v5

- **lucide-react** (ISC): replaced everywhere by Heroicons solid. No file imports it and it is no longer a
  dependency (an e2e test checks both).

The fonts are bundled from npm (Fontsource) rather than loaded from Google Fonts at build time, so the app builds
and runs offline (a classroom without internet still gets the right fonts).
