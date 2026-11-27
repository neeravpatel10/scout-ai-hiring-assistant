# Scout web

The recruiter's dashboard for Scout: Next.js 16 (App Router), TypeScript (strict), Tailwind CSS 4, shadcn/ui (Radix)
and Heroicons, with toasts (sonner), a Ctrl/⌘+K command palette (cmdk), drag and drop (dnd-kit) and a light/dark
theme (light by default, for a projector). Every library and its licence: [CREDITS.md](CREDITS.md).
It talks only to the Scout API (`../api`, FastAPI). Contact details are masked by the API, and nothing here un-masks them.

## Run

```bash
npm install
npm run dev            # http://localhost:3000 (the API allows CORS from this origin only)
```

Start the API first, from the project folder (`start.ps1` / `start.sh` run both together):

```bash
python -m uvicorn api.main:app --host 127.0.0.1 --port 8077     # SCOUT_MODEL=fake runs with no model at all
```

The browser calls `/api/*` on the web app's own origin and `next.config.ts` rewrites it to
`http://127.0.0.1:${SCOUT_API_PORT:-8077}`, so the httpOnly `scout_session` cookie is first-party. `SCOUT_API_PORT` is
read when `next dev` starts, or at `next build` time for `next start`.

**Sign in:** `/login` has one-click demo logins (`ananya` / `demo-recruiter`, a recruiter; `farhan` / `demo-manager`, a
hiring manager), shown while the API has `SCOUT_DEMO_LOGINS=1`. These are demo passwords for a local app: change them
with `SCOUT_USERS` in the API's `.env`. `proxy.ts` sends anyone without a session cookie to `/login`; the API checks
every call, and a hiring manager sees recruiter-only controls disabled ("Recruiter only") or hidden.

## Pages

| Path | What it shows |
|---|---|
| `/` | A greeting with today's summary, four KPIs, the pipeline across jobs, job cards, a "Needs you" action queue and recent activity |
| `/inbox` | The live watcher switch, check now (Gmail, sample mailbox, late folder), screen, upload, arrivals |
| `/jobs`, `/jobs/new` | Jobs (close / reopen); add a job: JD → model draft → editable requirements with flags → confirm |
| `/jobs/[id]` | The ranking as a sortable, filterable table (Match % with "3/3 must · 1/2 nice", must-haves, risk, reward, notice, stage, flags) and who is not ranked, and why |
| `/jobs/[id]/board` | The pipeline board: drag a card between stages (rejected / withdrawn ask for a reason; a hiring manager only moves up to interview) |
| `/applications/[id]` | Every requirement with its quote (checked or NOT found), strengths, gaps, stage moves, notes, emails, LaTeX, erase |
| `/login` | Sign in, or one click as a demo user |
| `/compare` | Picked candidates side by side (Match %, breakdown, checked quotes, built by code), then a chat that answers from that table |
| `/approvals` | Approve or reject each drafted email |
| `/export`, `/audit` | Shortlist downloads; the pipeline per job and the audit log |
| `/bias` | The name-swap test (recruiter only): the call count first, then Match % and the AI's estimate per name, the differences, flags |
| `/settings/models` | Models & keys (recruiter only): a provider and model per slot (sample / live; chat / embeddings), API keys (only the last 4 are ever shown), test connection. A cloud provider for live resumes needs an explicit opt-in |
| `/settings/templates` | Email templates (recruiter only): placeholders as chips, a live preview, refused unknown placeholders, reset |
| `/settings/gmail` | Google Cloud checklist, credentials upload, connect, status, the "really send" switch |

**Ctrl/⌘+K** opens the command palette from any page: jump to a page, a job, a job's board or a candidate (by name or
id), or run an action (check inbox, screen new, export shortlists, dark mode). Actions follow the role.

## Checks

```bash
npm run lint
npm run typecheck      # next typegen && tsc --noEmit
npm run build
npm run test:e2e       # Playwright: a throwaway API (fake model, fresh workspace in .e2e/) + a build in .e2e/next
```

The e2e run uses its own ports (`SCOUT_E2E_API_PORT`, default 8091; `SCOUT_E2E_WEB_PORT`, default 3100) and never
reuses a running server, so a Scout already running on 8077/3000 is left alone. `SCOUT_PYTHON` points at the Python
that has the project's requirements.

`lib/api-types.ts` is generated from the API: `npx openapi-typescript http://127.0.0.1:8077/openapi.json -o lib/api-types.ts` (then `lib/types.ts` aliases it).

## Design ("Calm HR SaaS", v5)

Warm paper neutrals, one deep-teal accent, and status colours that mean one thing each. Components use only the
semantic tokens in `app/globals.css` (shadcn's names plus a few of Scout's own), never raw hex. Light is the default
(a projector); dark is one click away (the sidebar's user card, or Ctrl+K → "Toggle dark mode").

| Token | Light | Dark | Use |
|---|---|---|---|
| `background` | `#F7F5F0` | `#111513` | the page |
| `card` | `#FFFFFF` | `#181E1B` | cards, tables, inputs |
| `subtle` (= `muted`) | `#EFECE5` | `#202824` | zebra rows, hovers, the sidebar |
| `border` | `#E2DED5` | `#2C3531` | 1px borders |
| `input` | `#8C857A` | `#6E7A73` | form-field borders (3:1 against the card) |
| `foreground` | `#1F2421` | `#E8ECE9` | body text |
| `muted-foreground` | `#5B635E` | `#A3ADA7` | secondary text |
| `primary` / `primary-hover` | `#0F766E` / `#115E59` | `#2DD4BF` / `#5EEAD4` | primary buttons, active nav, links, Match bars |
| `primary-soft` | `#D5EFEB` | `#123A35` | the active nav item, selected and highlighted rows |
| `success` (sage): ink / soft | `#3F6B4D` / `#E3EFE6` | `#86B596` / `#1B2B20` | met ✓, positive |
| `warning` (amber): ink / soft | `#9C4A06` / `#FDF0D5` | `#F5B544` / `#33270F` | needs you, pending, unclear ?, unverified |
| `destructive` (danger): ink / soft | `#B42318` / `#FDE7E4` | `#F38B7F` / `#3A1A16` | reject, erase, not met ✗ |
| `live` (coral): text / soft | `#C2410C` / `#FFEDE3` | `#FB923C` / `#3A1D0D` | the LIVE badge only |
| `stage-1…6` | a teal ramp | a teal ramp | new → hired; closed stages use their status colour |

**Contrast (measured, WCAG 2.x):** every text pair above passes AA (4.5:1). The tightest are teal on primary-soft
(4.53), live on its soft (4.56) and teal on subtle (4.64). Amber text was darkened from `#B45309` (4.45 on its soft,
a fail) to `#9C4A06` (5.48). Field borders are 3:1 or more. The two lightest stage-ramp segments are below 3:1 against
white. They are decoration only: every stage count is also printed as text next to its bar.

**Type:** Plus Jakarta Sans (headings, 600-800) and Inter (body and tables, tabular numbers for scores), both
self-hosted. The base is 18px for the projector, with line-height 1.55. Sizes: page title 2rem bold, card title
1.125rem semibold, body 1rem, secondary 0.875rem.

**Shape:** cards have a 14-20px radius, a 1px warm border and a very soft shadow. Pills are fully rounded. There is
no pure black or white in dark mode.

**Icons:** Heroicons solid only, through `components/icons.tsx`. The `size` prop picks the drawn set: 24 for
navigation and headers, 20 inline, 16 in badges. An icon next to text is decorative (`aria-hidden`). An icon on its
own gets an `aria-label`.

**States:**
- Loading shows skeleton rows, announced as "Loading …".
- Empty shows a soft icon, one sentence and the next step.
- Errors show a red card with the API's own message and "Try again".
