# Scout web

The recruiter's dashboard for Scout: Next.js 16 (App Router), TypeScript (strict), Tailwind CSS 4, shadcn/ui (Radix)
and lucide-react, with toasts (sonner), a Ctrl/⌘+K command palette (cmdk), drag and drop (dnd-kit) and a light/dark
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
| `/` | Jobs with applicant counts and pipeline bars, emails waiting for approval, the watcher, the models |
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
