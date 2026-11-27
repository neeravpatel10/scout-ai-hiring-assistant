# Scout web

The recruiter's dashboard for Scout: Next.js 16 (App Router), TypeScript (strict), Tailwind CSS 4 and lucide-react.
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

`NEXT_PUBLIC_API_URL` overrides the API address (default `http://127.0.0.1:8077/api`).

## Pages

| Path | What it shows |
|---|---|
| `/` | Jobs with applicant counts and pipeline bars, emails waiting for approval, the watcher, the models |
| `/inbox` | The live watcher switch, check now (Gmail, sample mailbox, late folder), screen, upload, arrivals |
| `/jobs`, `/jobs/new` | Jobs (close / reopen); add a job: JD → model draft → editable requirements with flags → confirm |
| `/jobs/[id]` | The ranking (code score, model score, must-haves, risk, reward, notice, stage, flags) and who is not ranked, and why |
| `/applications/[id]` | Every requirement with its quote (checked or NOT found), strengths, gaps, stage moves, notes, emails, LaTeX, erase |
| `/compare` | Ask about one job's candidates |
| `/approvals` | Approve or reject each drafted email |
| `/export`, `/audit` | Shortlist downloads; the pipeline per job and the audit log |
| `/settings/gmail` | Google Cloud checklist, credentials upload, connect, status, the "really send" switch |

## Checks

```bash
npm run lint
npm run typecheck      # next typegen && tsc --noEmit
npm run build
npm run test:e2e       # Playwright; starts the API (fake model, a fresh workspace in .e2e/) and the dev server
```

`SCOUT_E2E_API_PORT` picks the e2e API port (default 8077; use a free one if an API already runs there, or
Playwright reuses it). `SCOUT_PYTHON` points at the Python that has the project's requirements.

`lib/api-types.ts` is generated from the API: `npx openapi-typescript http://127.0.0.1:8077/openapi.json -o lib/api-types.ts`.
