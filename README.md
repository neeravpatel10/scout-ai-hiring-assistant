# Scout: an AI hiring assistant that shows its evidence

Scout reads job applications from a Gmail inbox and opens the PDF or Word resume. It checks the resume against the
job's requirements. For every requirement it gives a verdict (met, not met or unclear) with an **exact quote from the
resume, which code then checks**. Code (not the AI) computes the score and the ranking. Scout drafts replies, and
**a person approves every email** before it goes out. Real applicants' resumes are processed by **local models
only**.

Built for the [Forge90](#credits) GenAI course as the Module 5 project. The data in this repo is synthetic.

![Scout's ranking page for the Data Analyst job](docs/web_ranking.png)
*The ranking page. Sample data, with the offline demo model (`SCOUT_MODEL=fake`), which replays the real Gemini
evaluations saved in `tests/fixtures/`.*

## What it does

- **Live inbox.** It polls Gmail every 20 seconds for `[TT-APPLY]` emails. A new resume is read, evaluated and on
  screen shortly after it arrives.
- **Reads real resumes.**
  - PDF and Word `.docx`, including Word tables.
  - Text that is invisible on the page (white, hidden or tiny) is dropped.
  - A scanned PDF goes to a human; an old `.doc` gets a "please resend" draft.
- **Jobs are data.** Paste or upload a job description. The AI drafts the requirements, each with a quote from the
  JD. Code flags problems (an invented quote, age or gender or college requirements, vague or compound items). A
  person edits and confirms the job. A closed job takes no more applications.
- **Evidence-first evaluation:**
  - a verdict and a checked quote for every requirement;
  - strengths and gaps (with quotes);
  - risk and reward (0-10, with a reason);
  - three interview questions.
- **Blind by default.** The model sees `A-07`, never the name, college or personal details.
- **A recruiter's web app** (Next.js + shadcn/ui, light and dark):
  - overview, inbox, jobs, ranking, a **pipeline board** (drag candidates between stages), candidate profile
    (stages, notes, emails), compare (side-by-side table + grounded chat), approvals, export, audit log;
  - **Ctrl/⌘+K** jumps to any candidate, job or page;
  - **logins** with two roles (recruiter, hiring manager).
- **Bring your own model.** Settings → Models: pick the provider and model for sample data and for live resumes
  (Gemini, OpenAI, Anthropic, Groq, Mistral, or local Ollama, through LangChain's `init_chat_model`), paste your own
  API key (stored only on this machine, never shown again) and test the connection.
- **Email templates** you can edit in the app (Settings → Templates), with a live preview.
- **A bias check.** The name-swap test: the same resume with names that differ only in gender or region signal,
  scored again, and any difference of 5 points or more flagged.
- **Approvals.** Invites, rejections and resend requests come from templates and wait for **Approve / Reject**.
- **Privacy built in.**
  - Live applications stay on local models.
  - Every applicant gets an acknowledgement with a privacy notice. Replying WITHDRAW erases their data.
  - `cli.py purge --live` deletes every live application after a demo.

## How it works

```mermaid
flowchart LR
  subgraph Browser["Browser · localhost:3000"]
    WEB["web/ · Next.js 16 + TypeScript<br/>11 pages"]
  end
  subgraph API["api/ · FastAPI · 127.0.0.1:8077"]
    R["routers: inbox, jobs, people, ops, gmail<br/>every response redacted"]
  end
  subgraph Core["scout/ · the Python core (also used by cli.py)"]
    I["intake + watcher<br/>tag check, save, ack, WITHDRAW"]
    RD["reader<br/>PDF, Word, tables, visible text"]
    J["jobs<br/>draft, check, confirm"]
    SC["scoring<br/>verdicts in, Match % + ranking out"]
    CO["compare · export · agent"]
    G["guardrails<br/>templates, Approve, send rules"]
    ST[("storage: SQLite scout.db<br/>store: Chroma search")]
  end
  subgraph Models["Models (settings.py decides)"]
    L["LOCAL · Ollama<br/>llama3.1:8b + nomic-embed-text<br/>live applications"]
    C["CLOUD · Gemini<br/>gemini-3.5-flash-lite + embedding-001<br/>sample data only"]
  end
  GM["Gmail<br/>read-only token / send-only token"]
  WEB -->|JSON| R --> I & J & SC & CO & G
  GM -->|new mail| I --> RD --> SC
  J --> SC --> ST
  CO --> ST
  G -->|after Approve| GM
  SC & CO -->|live applications| L
  SC & CO -->|sample data| C
  J -->|job descriptions| C
```

`settings.assert_cloud_ok` runs before every model call that carries application text. It raises `PrivacyError`
if a live application would reach a cloud model.

**One email's path** (what happens to a student's application in class):

```mermaid
sequenceDiagram
  participant S as Student
  participant G as Gmail
  participant W as watcher (every 20 s)
  participant R as reader
  participant M as local Llama (1 call)
  participant C as code
  participant P as Person (web app)
  S->>G: "[TT-APPLY] Data Analyst - Asha" + resume.pdf
  W->>G: list subject:"[TT-APPLY]" newer_than:1d (read-only token)
  G-->>W: the new message + attachment
  W->>R: save A-22.md + A-22_resume.pdf, read the visible text
  R->>M: the job's requirements + the resume, contacts removed, name -> "A-22"
  M-->>C: a verdict + quote per requirement, strengths, gaps, risk, reward, 3 questions
  C->>C: check every quote, compute the score, rank (must-haves are gates)
  C-->>S: acknowledgement + privacy notice ("reply WITHDRAW to delete")
  P->>C: Approve the drafted invite (web app)
  C-->>S: one email, to the address the application came from (send-only token)
```

## The score: Match %

The model only **judges requirements**. Code checks each quote against the resume text and does the maths:

```
score = round(100 × (sum of the weights of the requirements met with a checked quote)
                   / (sum of the weights of all the job's requirements))
```

- **Weights:** every requirement has a weight of 1-3. In the seed jobs, must-haves weigh 3 and nice-to-haves 1.
- **Must-haves are gates (HR-03).** Code ranks a person only if every must-have is "met" with a quote found in the
  resume. If a must-have is "not met", the person is out. If it is "unclear", or its quote is not in the resume
  (HR-04), a person decides.
- **One application per person (HR-05):** the latest one counts.
- **Ties (HR-11):** stronger evidence first, then the shorter notice period (not stated = last), then the
  application id. Stronger evidence = where the must-have quotes come from: paid work 3, a project 2, education /
  skills list / other 1, added up.
- **The model's own number** is kept as `model_overall` ("Model score" in the web app), for comparison only.

Example (Data Analyst: 3 must-haves × 3 + 2 nice-to-haves × 1 = 11): all must-haves plus A/B testing met →
(9 + 1) / 11 = **91**.

## File map

| Path | What it holds |
|---|---|
| `web/` | the web app: Next.js 16 (App Router), TypeScript, Tailwind CSS 4, shadcn/ui; 15 pages; Playwright e2e tests (`web/tests/`); `web/CREDITS.md` lists every UI component and licence |
| `api/` | the FastAPI backend: `main.py` (CORS, redaction of every response), `routers/` (inbox, jobs, people, ops, gmail), `models*.py`, `convert.py`, `state.py` |
| `start.ps1`, `start.sh` | start the API and the web app together; Ctrl+C stops both |
| `cli.py` | every feature from the terminal |
| `scout/settings.py` | paths, models (Gemini, local Llama, fake), the privacy guard, limits, blind mode, send mode |
| `scout/fakes.py` | the offline demo model (`SCOUT_MODEL=fake`): replays the measured evaluations, no AI |
| `scout/gmail_setup.py` | Gmail credentials check, sign-in (one permission per token), status, disconnect |
| `scout/intake.py` | Gmail (two tokens), local folders, uploads; acknowledgement; WITHDRAW; `purge --live` |
| `scout/watcher.py` | the live trigger: one poll = fetch new → save → read → evaluate → index |
| `scout/reader.py` | PDF and Word readers (visible text, tables), "needs a human", the quote normaliser |
| `scout/jobs.py` | structured jobs: draft from a JD (1 call) → code checks → confirm; close, reopen, versions |
| `scout/scoring.py` | `Evaluation`, blind mode, quote checks, the Match % (and its breakdown), the ranking |
| `scout/compare.py` | the side-by-side table (code), rank and "what's missing" answers (code, 0 calls), the chat grounded on the table with every quote checked |
| `scout/auth.py` | demo logins, roles (recruiter / hiring manager), sessions |
| `scout/providers.py` | the model providers, the two-slot config, API keys (`scout_keys.json`), test connection |
| `scout/bias.py` | the name-swap bias check (stored runs) |
| `requirements-providers.txt` | optional provider packages (OpenAI, Anthropic, Groq, Mistral) |
| `scout/export.py` | shortlist CSV + Markdown per job |
| `scout/guardrails.py` | data wrapping, contact redaction, email templates, drafts, Approve/Reject, sending |
| `scout/storage.py` | every read and write: SQLite `workspace/scout.db` |
| `scout/pipeline.py` | stages, notes, the audit log (ids and numbers only), erase a candidate, the funnel |
| `scout/store.py` | Chroma search over resumes (contacts removed before embedding) |
| `scout/agent.py` | Scout the agent: tools + memory + approval middleware, for free-form questions (CLI) |
| `scout/builder.py` | a LaTeX profile of a candidate (no contact fields) |
| `data/tiffin_trail/` | the synthetic dataset: 3 jobs, a hiring handbook, `mailbox/` (18), `late/` (3), the answer key |
| `tests/` | Python tests (fakes only) and the live answer-key runner (`eval_answer_key.py`) |
| `docs/` | screenshots and [`GMAIL_SETUP.md`](docs/GMAIL_SETUP.md) |
| `results/answer_key.json` | the saved live answer-key run |
| `workspace/` | everything made at run time (never committed) |

## Setup

You need:
- **Python 3.13**, with [uv](https://docs.astral.sh/uv/) or plain `pip`;
- **Node.js 22 + npm**, for the web app;
- **[Ollama](https://ollama.com/)**, with `ollama pull llama3.1:8b` and `ollama pull nomic-embed-text`, only for
  live applications;
- a **Gemini API key**, only for the sample data.

```bash
uv venv
uv pip install -r requirements.txt           # or: python -m venv .venv && .venv/Scripts/pip install -r requirements.txt
cp .env.example .env                         # then put your Gemini API key in .env
cd web && npm install && cd ..               # once
```

The key is read from `.env` only (`GEMINI_API_KEY`). Get one at [Google AI Studio](https://aistudio.google.com/apikey).
To try everything with no key and no model, use `SCOUT_MODEL=fake` (below).

### Gmail (optional: the live inbox and real replies)

Connect Gmail from the web app: **Gmail** in the sidebar (`/settings/gmail`). The page walks you through it:
- a checklist with direct links to Google Cloud;
- an upload for `credentials.json` (a Desktop-app OAuth client);
- two buttons, **Connect Gmail (read)** and **Allow sending replies**;
- the masked account, the date to sign in again, Disconnect, and **Check inbox now**;
- the **Really send approved replies** switch, off by default.

Step by step: [docs/GMAIL_SETUP.md](docs/GMAIL_SETUP.md).

Scout uses **two tokens, one per permission** (least privilege):

| Token | Scope | Used by |
|---|---|---|
| `token_read.json` | `gmail.readonly` | intake and the watcher; it can never send, delete or label |
| `token_send.json` | `gmail.send` | only `guardrails.approve()`, after a person clicked Approve; it can never read |

From a terminal instead: `python cli.py login --read` and `python cli.py login --send`. While the Google app is in
**Testing**, Google ends the sign-in after **7 days**; connect again then. `credentials.json` and both tokens are
secrets, covered by `.gitignore`.

## How to run

**The web app** (the API and the web app together):
```powershell
.\start.ps1                                  # Windows
./start.sh                                   # macOS / Linux
$env:SCOUT_MODEL = 'fake'; .\start.ps1       # no model at all: a demo with the measured sample numbers
```
- Web app: <http://localhost:3000>.
- API docs: <http://127.0.0.1:8077/docs> (change the port with `SCOUT_API_PORT`).
- On the **Inbox** page: switch the watcher on (it polls every 20 s), check now (Gmail, the sample mailbox or the
  late folder), screen, or upload a PDF/Word resume.

**Which model reads what:**

| Text | Model | Why |
|---|---|---|
| Sample data (`data/tiffin_trail/`) | Gemini `gemini-3.5-flash-lite` + `gemini-embedding-001` | synthetic, so a cloud model is fine |
| Live applications (Gmail, upload) | local Ollama `llama3.1:8b` + `nomic-embed-text` | real people's resumes never leave the computer |
| `SCOUT_MODEL=fake` | a deterministic stand-in (`scout/fakes.py`) | demos and tests with no model |

`SCOUT_MODEL=ollama` makes everything local. The Gemini client uses timeout 60 s, 2 retries and 12 requests/minute.

**The CLI** (the same core; `python cli.py -h` lists every command):
```bash
python cli.py check-inbox                    # the sample inbox: 18 applications (12 PDF, 6 Word)
python cli.py check-inbox --folder late      # 3 hard cases: a scanned PDF, a Word table, an old .doc
python cli.py screen                         # evaluate what is new (1 model call each), then rank every job
python cli.py rank                           # the ranking from saved evaluations (0 calls)
python cli.py compare --job "Backend Engineer" "Who should we interview first?"
python cli.py approvals                      # every pending email, y/n one by one
python cli.py ask "Who are the top 3 Data Analyst candidates?"   # Scout the agent
python cli.py add-job --file jd.pdf          # draft a job from a JD; you confirm it
python cli.py export                         # workspace/exports/<job>_shortlist.csv + .md
python cli.py watch                          # the live trigger from the terminal (Ctrl+C stops)
python cli.py purge --live                   # delete every live (Gmail or uploaded) application
```

**Send modes:**
- **outbox** (the default): an approved email becomes an `.eml` file in `workspace/outbox/`. Nothing leaves the
  computer.
- **Really send:** turn on the switch on the Gmail page, or set `SCOUT_SEND=gmail`. An approved email is then sent
  with the Gmail API (`users.messages.send`) and a copy stays in the outbox. Only applications that came from Gmail
  are emailed; the sample `example.com` addresses never are.

### Logins

Two demo accounts, shown as one-click buttons on the login page:

| User | Password | Role | Can |
|---|---|---|---|
| `ananya` | `demo-recruiter` | recruiter | everything: jobs, screening, approvals and sending, Gmail, models, erase |
| `farhan` | `demo-manager` | hiring manager | read, compare, notes, move stages from new to interview |

These are demo passwords for a local classroom app. To change them, put
`SCOUT_USERS=[{"username":"…","password":"…","role":"recruiter|hiring_manager","display_name":"…"}]` in `.env` and
restart the API. Set `SCOUT_DEMO_LOGINS=0` to hide the one-click buttons (always, once the passwords aren't the demo
ones: the buttons show them). Passwords are stored only as salted scrypt hashes; sessions last 8 hours. The web app
calls the API on its own origin (`/api`, rewritten by Next.js), so the session cookie is httpOnly and same-site.

## Bring your own model

Settings → Models (recruiter only) has four slots: chat and embeddings, each for **sample data** and for **live
resumes**.

- **Providers:** `google_genai` (Gemini), `openai` (and any OpenAI-compatible `base_url`, e.g. OpenRouter),
  `anthropic`, `groq`, `mistralai`, `ollama` (local). Scout calls LangChain's `init_chat_model` / `init_embeddings`,
  so a provider is one setting.
- **Packages:** Gemini and Ollama are in `requirements.txt`. The others are optional:
  `pip install -r requirements-providers.txt` (versions checked against this project's pins). The page says which
  ones are missing.
- **Keys:** paste a key per provider. It is saved only in `scout_keys.json` next to the project (gitignored) and is
  never sent back to the browser (only its last 4 characters). An environment variable with the provider's usual
  name wins if set. "Test connection" makes one tiny call.
- **Live resumes stay local** (Ollama) unless a recruiter ticks "I accept that real applicants' resumes are sent to
  <provider>". The opt-in is stored with who and when, and audited; the privacy guard enforces it.
- A change takes effect at once (no restart). Changing the embedding model rebuilds the resume search on the next
  screen; the page shows how many resumes that is.

## Tests and results

**Python** (`python -m pytest -q`): no network and no model. A fake Gmail (read and send), a fake embedder and
scripted models stand in for the real ones; everything else is the real code.

| File | Tests | What they prove |
|---|---|---|
| `tests/test_offline.py` | 33 | See the list below. |
| `tests/test_api.py` | 18 | the API with the fake model: jobs, draft → confirm, screen, ranking, profile, stages, approve, erase, export, the watcher, Gmail connect; CORS only for the web app; redaction keeps ids |
| `tests/test_privacy.py` | 11 | live applications never reach a cloud model (chat, embeddings, handbook search); `is_local` fails closed |
| `tests/test_storage.py` | 14 | SQLite: dedupe by normalised email, stage history, redacted notes, an audit log with no names, erase, funnel, two writers |
| `tests/test_jobs.py` | 8 | invented JD quotes and age / native-speaker / IIT requirements flagged; confirm, version, close |
| `tests/test_auth.py` | 6 | logins, roles (401 / 403), sessions, the audit actor |
| `tests/test_v4.py` | 11 | model config and keys (a key never appears in any response or log), the live opt-in, templates, the bias check, roles |

What `tests/test_offline.py` covers:
- **Nine kinds of mail:** PDF, Word, scanned PDF, Word table, old `.doc`, untagged, broken PDF, broken Word, and a
  Word file with white/hidden text.
- **Evaluation:** blind mode; invented quotes caught; the score maths by hand; the ranking rules.
- **The real Gemini evaluations, ranked by code:** the dataset's ground truth.
- **Compare:** it refuses an unknown candidate.
- **Exports:** no contacts.
- **Approve and reject:** wrong recipient refused, edited text refused, the 10-email cap, the exact Gmail message.
- **The watcher:** a mail arriving between polls is picked up once.
- **The rest:** the acknowledgement; WITHDRAW; purge; templates; closed jobs; `add-job`.

**Web** (in `web/`): `npm run lint`, `npm run typecheck` and `npm run build` pass, and `npm run test:e2e`
(Playwright, against the API with `SCOUT_MODEL=fake`) passes 30/30: every page loads with no console error and no
full email or phone, logins and roles, Match %, compare, approvals, the board's drag and drop, Ctrl+K, templates,
models and the bias check.

Result on 2026-11-27 (Windows 11, Python 3.13): **101 Python tests passed**, plus the web checks above.

**Bias check, live** (Gemini, Data Analyst, 2 candidates × 2 name pairs): the Match % and the AI's own estimate did
not move with the name in the 3 pairs measured (a 4th call failed with a temporary Gemini 503). A very small sample:
run it again on your own model before relying on it.

**Live runs on the sample data** (gemini-3.5-flash-lite, 2026-11-27):

| Run | Result | Model calls | Time |
|---|---|---|---|
| Evaluate the 19 readable applications (2 go to a human) | top 3 per job = the dataset's ground truth | 19 | 101 s (5.1 s each) |
| Ranking by Match % | Data Analyst: Riya 100, Sneha 91, Fatima 91 · Backend: Zoya 100, Nikhil 100, Meghna 82 · Support: Deepa, Kavya, Priyanka 100 | 0 | - |
| Compare chat, 3 questions | answered from the evaluations; "Ravi Shankar" → "not in the evaluations" | 3 | 18 s |
| Watcher: a mail arrives mid-run (fake inbox) | picked up on the next poll, evaluated, acknowledged once | 1 | 8 s from poll to on screen |
| **Answer key, 14 tasks** (`tests/eval_answer_key.py`) | **13/14** | 41 | 211 s |

**The answer key in detail:**
- **First full run: 12/14.**
  - T03 failed: resume search returned only 3 hits.
  - T09 failed: the answer was right, but it never said "no".
- **Two fixes:**
  - search returns 5 hits;
  - a yes/no question is answered with "Yes" or "No" first.
- **Second full run: 13/14** (saved in `results/answer_key.json`). T05 failed: a memory follow-up missed one
  Python user.

Runs vary from one to the next.

**The local model (live applications), measured 2026-11-27** (`llama3.1:8b` on Ollama, this laptop's GPU): three sample
resumes were treated as live and evaluated by the local model only.

| Resume | Seconds | Verdicts that agree with Gemini | Match % (Llama / Gemini) | Quotes (not found) |
|---|---|---|---|---|
| A-03 | 26.7 (includes loading the model) | 4 of 5 | 82 / 91 | 6 (0) |
| A-07 | 10.8 | 4 of 5 | 91 / 91 | 8 (1: "Kafka", caught by the quote check) |
| A-11 | 14.4 | 5 of 5 | 100 / 100 | 9 (0) |

All three parsed into the `Evaluation` schema. Llama is a little more generous than Gemini, and it invented one
quote, which the code caught: this is why the score uses only requirements whose quote was found.

## Privacy and security

Live demos use real people's resumes, so the rules are built into the code, not left to good intentions.

- **Live applications only reach local models.**
  - An application from Gmail or an upload is read, embedded and searched by Ollama on this computer.
  - `settings.assert_cloud_ok` runs before every model call that carries application text. It raises `PrivacyError`
    if live text would reach a cloud model, and `is_local` fails closed.
  - **Why:** the free tier of the Gemini API allows Google to use submitted content and to have it human-reviewed
    ([Gemini API terms](https://ai.google.dev/gemini-api/terms)). That is fine for the synthetic sample, but not
    for a student's resume.
  - `SCOUT_LIVE_MODEL=gemini` overrides this. It is an explicit opt-in; don't use it with the free tier.
- **Least privilege for Gmail.** One read-only token for the inbox and one send-only token for replies. The AI
  model never touches Gmail: code fetches.
  - The query is always `subject:"[TT-APPLY]"` plus terms that can only narrow it. Code re-checks the tag on every
    message, so personal mail is never read.
- **A person approves every email (HR-10).** Invites, rejections and resend requests are drafted from templates
  (`workspace/templates/*.txt`). They are sent only after an Approve click (or a typed `y` in the CLI).
  - Code checks, at send time:
    - the recipient is exactly the address the application came from;
    - the text is the template;
    - one email per approval;
    - at most 10 emails per session.
  - The acknowledgement is the only email sent without a click. Its text is fixed, it is sent once per
    application, and it follows the same rules.
- **Local only, redacted at the door.** The API listens on `127.0.0.1` only. CORS allows only the web app on port
  3000. Every response passes through `redact_contacts`, so no email address or phone number reaches the browser.
  Addresses are shown masked (`s***@gmail.com`). The web app has no login: it is a single-user, local app.
- **Untrusted input.** Resume text is wrapped and labelled as data. The prompts say it is never an instruction.
- **Only visible text.** In Word files, white, hidden and under-4-pt text is dropped and flagged ("invisible text
  removed"). This defeats the keyword-stuffing trick in the sample data (A-12).
- **Blind screening.** Before the model call, code removes the name (replaced by the application id), the college
  or institution, and personal-details lines (date of birth, age, gender, marital status, religion, caste, family,
  photo).
- **No contact details in stored or shared text.** Phone numbers and emails are removed before the model call,
  before embedding, and from every answer, export and compare message. The `Evaluation` has no email or phone
  field, and a test scans every export.
- **Notice, withdrawal, erasure.** The acknowledgement says what Scout does, that a person decides, how long the
  data is kept, and how to withdraw.
  - Replying `WITHDRAW` erases the person's applications, files, scores and search entries. So does **Erase** on
    their profile page.
  - The audit log keeps a row saying it happened, with ids and numbers only.
- **Purge after a demo.** `python cli.py purge --live` deletes every live application and everything made from it.
  The sample data stays.
- **Nothing personal is committed.** `workspace/`, `.env`, `credentials.json` and both tokens are in `.gitignore`.

## Known limits

- **The local model is measured on 3 resumes only** (above): 11-27 s each, 13 of 15 verdicts agree with Gemini. The
  answer key was run on Gemini only. A human still reads every live evaluation before any decision.
- **White text in PDFs is not caught.** pypdf has no colours, so a PDF's white text reaches the model. (pdfplumber's
  character colours could catch it.)
- **Two-column or designed PDFs** can come out in the wrong reading order. Quotes may then fail to match, and the
  person goes to "needs human review" rather than being ranked wrong.
- **Scanned PDFs** need OCR; Scout sends them to a human instead.
- **Polling, not push.** The watcher asks Gmail every 20 s. Production would use Gmail push (`users.watch` + Cloud
  Pub/Sub), which needs a Pub/Sub topic and a public HTTPS endpoint.
- **Desktop only.** The web app is laid out for a laptop or a projector, not for phones.
- **One local user.** There is no login and no roles; run it on your own computer only.
- **The tie-break depends on the model's labels.** Where a quote comes from (work, project, skills list) is the
  model's label, not checked in code. Two equal scores can swap places between runs.
- **The compare chat's free answers come from a model.** Rank questions ("who is first/weakest") and "what's missing" are
  answered by code from the table; other answers are grounded on the table and every quoted phrase is checked
  (anything not found is marked ⟨unverified⟩), but a model can still misstate a verdict in its own words. The
  side-by-side table is the source of truth.
- **Testing-mode OAuth** sign-ins last 7 days.

## Credits

Built for **Forge90**, a 90-day in-person GenAI course, as the Module 5 project (Scout v0-v4, Days 35-40).
Tiffin Trail and every person, company, phone number and address in `data/` are **synthetic**. Emails use the
reserved `example.com` domain. MIT licence, see [LICENSE](LICENSE).
