"""The intake: "check for new applications". Reads Gmail (read-only token, tag filter in the query AND in code), a
local folder of saved emails, or a file uploaded in the dashboard. Every NEW application is saved in the mailbox
format (the email A-NN.md + its resume A-NN_resume.pdf/.docx/...) and remembered, so a second check finds 0 new.

The model never touches Gmail: this code fetches. Two tokens, one per permission (least privilege):
    token_read.json  gmail.readonly  used here and by the watcher
    token_send.json  gmail.send      used only by guardrails.approve(), after a human clicked Approve
"""
import base64
import hashlib
import re
from email.utils import parseaddr, parsedate_to_datetime
from pathlib import Path

from . import settings as S, storage
from .jobs import find_job

RESUME_TYPES = {"application/pdf": ".pdf",            # Gmail's mimeType -> the suffix we save it with
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
                "application/msword": ".doc"}          # old Word: kept, so the reader can refuse it with a reason
TOKENS = {"read": ("token_read.json", S.READ_SCOPES), "send": ("token_send.json", S.SEND_SCOPES)}


def subject_pattern() -> re.Pattern:
    return re.compile(re.escape(S.TAG) + r"\s*(?P<role>.+?)\s+-\s+(?P<name>.+?)\s*$")


def build_query(extra_terms: str = "") -> str:
    """The Gmail query is ALWAYS the tag AND the extra terms. Extra terms can narrow, never widen: no quotes,
    brackets or braces (they could open a group), no OR, no minus."""
    clean = re.sub(r"[^\w\s:@.\-]", " ", extra_terms)
    clean = " ".join(w for w in clean.split() if w.upper() != "OR" and not w.startswith("-"))
    return f'subject:"{S.TAG}" {clean}'.strip()


def login(kind: str) -> Path:
    """Sign in once for one permission ("read" or "send"): opens a browser, writes token_<kind>.json.
    Run it from the CLI (python cli.py login --read / --send); the dashboard and the watcher never open a browser."""
    from google_auth_oauthlib.flow import InstalledAppFlow
    name, scopes = TOKENS[kind]
    secret = S.SECRETS / "credentials.json"
    if not secret.exists():
        raise SystemExit(f"No {secret}: download the OAuth client (Desktop app) from Google Cloud first (README, step 3).")
    creds = InstalledAppFlow.from_client_secrets_file(str(secret), scopes).run_local_server(port=0)
    (S.SECRETS / name).write_text(creds.to_json(), encoding="utf-8")
    return S.SECRETS / name


def gmail_service(kind: str = "read"):
    """A Gmail client with ONE permission: kind="read" (gmail.readonly) or kind="send" (gmail.send).
    Refreshes an expired token; never opens a browser (that is cli.py login's job)."""
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    name, scopes = TOKENS[kind]
    token = S.SECRETS / name
    if not token.exists():
        raise RuntimeError(f"No {name}: run  python cli.py login --{kind}  first.")
    creds = Credentials.from_authorized_user_file(str(token), scopes)
    if not creds.valid:
        if not (creds.expired and creds.refresh_token):
            raise RuntimeError(f"{name} is not valid: run  python cli.py login --{kind}  again.")
        creds.refresh(Request())    # a "testing" OAuth app's refresh token lasts 7 days: then log in again
        token.write_text(creds.to_json(), encoding="utf-8")
    return build("gmail", "v1", credentials=creds, cache_discovery=False)


def _walk(part: dict):
    yield part
    for p in part.get("parts", []) or []:
        yield from _walk(p)


def fetch_gmail(service, extra_terms: str = "", max_results: int = 50, skip=()) -> list[dict]:
    """Messages as {"msg_id", "subject", "from", "date", "body", "attachments", "source"}: attachments is
    {suffix: bytes} for every PDF, Word .docx or old .doc attached. Message ids in `skip` are not downloaded again."""
    found = service.users().messages().list(userId="me", q=build_query(extra_terms), maxResults=max_results).execute()
    out = []
    for ref in found.get("messages", []):
        if ref["id"] in skip:
            continue
        msg = service.users().messages().get(userId="me", id=ref["id"], format="full").execute()
        headers = {h["name"].lower(): h["value"] for h in msg["payload"].get("headers", [])}
        if S.TAG not in headers.get("subject", ""):        # second lock: whatever the query returned, code checks the tag
            continue
        body, files = "", {}
        for part in _walk(msg["payload"]):
            data = part.get("body", {}).get("data")
            if part.get("mimeType") == "text/plain" and data and not body:
                body = base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")
            # only a known suffix is kept, never the sender's file name: "../../x.pdf" can't choose where we write
            suffix = RESUME_TYPES.get(part.get("mimeType"), Path(part.get("filename", "")).suffix.lower())
            if suffix in RESUME_TYPES.values() and part.get("body", {}).get("attachmentId"):
                att = service.users().messages().attachments().get(
                    userId="me", messageId=ref["id"], id=part["body"]["attachmentId"]).execute()
                files[suffix] = base64.urlsafe_b64decode(att["data"])
        out.append({"msg_id": ref["id"], "subject": headers.get("subject", ""), "from": headers.get("from", ""),
                    "date": headers.get("date", ""), "body": body, "attachments": files, "source": "gmail"})
    return out


def local_messages(folder: Path) -> list[dict]:
    """The same message shape, read from a folder of saved emails (the dataset's mailbox/ or late/): each email's
    attachments are the files its "Attachment:" lines name, or else the A-NN_resume.* files next to it."""
    out = []
    for path in sorted(folder.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        head, _, body = text.partition("\n\n")
        headers = dict(line.split(": ", 1) for line in head.splitlines() if ": " in line)
        named = [folder / Path(n.strip()).name for n in re.findall(r"^Attachment: (.+)$", body, re.M)]
        files = [f for f in named if f.is_file()] or sorted(folder.glob(f"{path.stem}_resume.*"))
        out.append({"msg_id": path.stem, "subject": headers.get("Subject", ""), "from": headers.get("From", ""),
                    "date": headers.get("Date", ""), "body": body, "source": "sample",
                    "attachments": {f.suffix.lower(): f.read_bytes() for f in files}})
    return [m for m in out if S.TAG in m["subject"]]


def upload_message(name: str, job_title: str, filename: str, data: bytes) -> dict:
    """A resume uploaded in the dashboard, as a message. No sender address: Scout can't email this person."""
    digest = hashlib.sha256(data).hexdigest()[:12]
    return {"msg_id": f"upload-{digest}", "subject": f"{S.TAG} {job_title} - {name}", "from": "", "date": "",
            "body": f"(uploaded in the dashboard: {Path(filename).name})", "source": "upload",
            "attachments": {Path(filename).suffix.lower(): data}}


def short_date(raw: str) -> str:
    """'Thu, 20 Nov 2026 18:40:00 +0530' -> 'Thu 18:40' (the dataset's format); 'Tue 11:00' stays as it is.
    shortcut: weekday + time only, like the dataset; store the full date if applications span more than a week."""
    try:
        return parsedate_to_datetime(raw).strftime("%a %H:%M")
    except (TypeError, ValueError, IndexError):
        return raw.strip()[:9]


def check_inbox(messages: list[dict]) -> dict:
    """Save the messages not seen before. Returns {"new": [...ids], "seen_before": n, "skipped": [...reasons]}."""
    S.APPS.mkdir(parents=True, exist_ok=True)
    seen, index = storage.seen_ids(), storage.load_index()
    result = {"new": [], "seen_before": 0, "skipped": [], "withdrawn": [], "acks": {}}
    for m in messages:
        if m["msg_id"] in seen:
            result["seen_before"] += 1
            continue
        seen.add(m["msg_id"])
        storage.mark_seen([m["msg_id"]])
        if m.get("source") == "gmail" and wants_withdraw(m["body"]):
            result["withdrawn"] += withdraw(parseaddr(m["from"])[1])
            continue
        match = subject_pattern().search(m["subject"])
        job = find_job(match["role"]) if match else None
        if not job:
            result["skipped"].append(f"{m['msg_id']}: the subject does not name one open job")
            continue
        taken = {a["id"] for a in index}
        app_id = m["msg_id"] if re.fullmatch(r"A-\d{2}", m["msg_id"]) and m["msg_id"] not in taken else \
            f"A-{max([int(i[2:]) for i in taken] + [0]) + 1:02d}"
        text = (f"From: {m['from']}\nTo: jobs\nSubject: {m['subject']}\nDate: {short_date(m['date'])}\n\n{m['body']}")
        (S.APPS / f"{app_id}.md").write_text(text, encoding="utf-8")
        for suffix, data in m["attachments"].items():
            (S.APPS / f"{app_id}_resume{suffix}").write_bytes(data)
        app = {"id": app_id, "name": match["name"].strip()[:80], "job_id": job.id, "role": job.title,
               "applied": short_date(m["date"]) or "now", "received_at": storage.now(), "source": m.get("source", "sample"), "msg_id": m["msg_id"],
               "sender": parseaddr(m["from"])[1], "resume": next((f"{app_id}_resume{x}" for x in m["attachments"]), "")}
        storage.save_application(app)       # also links the person (one candidate per normalised email)
        index.append(app)
        result["new"].append(app_id)
        if app["source"] == "gmail":            # a real person: the acknowledgement + privacy notice, once
            from .guardrails import send_ack
            try:
                result["acks"][app_id] = send_ack(app_id)
            except Exception as error:           # no send token, network...: the application is saved anyway
                result["acks"][app_id] = f"acknowledgement not sent ({error.__class__.__name__}: {str(error)[:80]})"
    return result


def wants_withdraw(body: str) -> bool:
    """True when the person's OWN text says WITHDRAW: quoted lines ("> ...") and the "On ... wrote:" tail of a reply
    are ignored, because the acknowledgement they reply to contains the word too."""
    own = re.split(r"^On .+wrote:\s*$", body, maxsplit=1, flags=re.M)[0]
    mine = [line for line in own.splitlines() if not line.lstrip().startswith(">")]
    return bool(re.search(r"\bWITHDRAW\b", "\n".join(mine)))


def withdraw(address: str) -> list[str]:
    """Withdraw and erase every live application from this address (same normalised email = same person).
    Sample data can't be withdrawn this way. Returns the application ids."""
    from . import pipeline
    norm = storage.normalise_email(address)
    apps = [a for a in storage.load_index() if norm and a.get("source") in ("gmail", "upload")
            and storage.normalise_email(a.get("sender", "")) == norm]
    for a in apps:
        pipeline.move(a["id"], "withdrawn", actor="candidate", reason="candidate withdrew")
    for cid in {pipeline.candidate_of(a["id"])["id"] for a in apps}:
        pipeline.erase_candidate(cid)
    return [a["id"] for a in apps]


def resend_drafts(app_ids: list[str]) -> list[dict]:
    """A pending "please resend" draft for each application whose resume is in a format code can't read (not .pdf,
    not .docx). It waits for approval like every other email. A scanned PDF gets none: a person decides."""
    from .guardrails import create_draft
    from .reader import READABLE, attachments
    return [create_draft(i, "resend") for i in app_ids
            if any(p.suffix.lower() not in READABLE for p in attachments(i))]


def purge_live() -> list[str]:
    """Delete every live application (from Gmail or uploaded: real people's resumes) and everything made from it:
    files, evaluations, drafts, outbox copies, LaTeX profiles, store entries, exports. The sample data stays.
    Message ids stay in seen.json (opaque ids, no personal data), so a purged email is not taken in again."""
    import shutil
    index = storage.load_index()
    live = [a["id"] for a in index if a.get("source") in ("gmail", "upload")]
    for app_id in live:
        for folder, pattern in ((S.APPS, f"{app_id}.md"), (S.APPS, f"{app_id}_resume.*"), (S.OUTPUT, f"{app_id}_*"),
                                (S.OUTBOX, f"*_{app_id}_*.eml")):
            for path in folder.glob(pattern) if folder.is_dir() else []:
                path.unlink()
    storage.delete_applications(live)     # cascades: evaluations, emails, stage events, notes
    shutil.rmtree(S.EXPORTS, ignore_errors=True)          # exports name people; they are rebuilt in one click
    if live and (S.WORK / "chroma_db").is_dir():
        from .store import delete_ids
        delete_ids(live)
    return live
