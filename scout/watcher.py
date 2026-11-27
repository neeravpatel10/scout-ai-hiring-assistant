"""The live trigger: every POLL_SECONDS (20 by default) ask Gmail for new tagged mail, and screen whatever is new.

    one poll = list  subject:"[TT-APPLY]" newer_than:1d   (read-only token; the tag is re-checked in code)
             -> download only messages not seen before
             -> save -> read -> evaluate (1 model call each) -> add to the resume store -> draft "please resend" for .doc
Not Gmail push (users.watch + Cloud Pub/Sub): that needs a Pub/Sub topic and a public HTTPS endpoint. Polling a
read-only API every 20 s is plenty for a small team and costs no model call when nothing is new.
Used by `python cli.py watch` (a loop) and by the dashboard (one poll per fragment refresh)."""
import time
from datetime import datetime

from . import settings as S, storage
from .intake import check_inbox, fetch_gmail, local_messages, resend_drafts
from .scoring import evaluate_new

QUERY_TERMS = "newer_than:1d"


def gmail_source(service):
    """A fetch() for the watcher: new tagged Gmail messages from the last day, skipping ids already taken in."""
    return lambda: fetch_gmail(service, QUERY_TERMS, skip=set(storage.load_seen()))


def folder_source(folder):
    """A fetch() that reads a local folder of saved emails: the offline fallback (drop a file in, it is picked up)."""
    return lambda: local_messages(folder)


def poll_once(fetch, llm=None, store=None) -> dict:
    """One check: take in what is new, evaluate it, index it. Returns what happened (for the CLI and the dashboard).
    Gmail mail is live: evaluate_new and the store send it to the local models whatever llm is given."""
    start = time.perf_counter()
    got = check_inbox(fetch())
    result = {"at": f"{datetime.now():%H:%M:%S}", "new": got["new"], "skipped": got["skipped"],
              "seen_before": got["seen_before"], "acks": got["acks"],
              "evaluated": [], "human": {}, "errors": {}, "drafts": []}
    if got["new"]:
        ev = evaluate_new(llm, only=got["new"])
        result |= {"evaluated": ev["done"], "human": ev["human"], "errors": ev["errors"]}
        result["drafts"] = [d["id"] for d in resend_drafts(got["new"])]
        if store is not None:
            try:
                store.add_new()
            except Exception as error:      # search is a nice-to-have: a failed embedding must not stop screening
                result["errors"]["store"] = f"{error.__class__.__name__}: {str(error)[:120]}"
    result["seconds"] = round(time.perf_counter() - start, 1)
    return result


def describe(r: dict) -> str:
    names = {a["id"]: a["name"] for a in storage.load_index()}
    parts = [f"[{r['at']}] {len(r['new'])} new"]
    parts += [f"{i} {names.get(i, '?')}: evaluated" for i in r["evaluated"]]
    parts += [f"{i} {names.get(i, '?')}: needs a human ({why})" for i, why in r["human"].items()]
    parts += [f"{i}: error {why}" for i, why in r["errors"].items()]
    parts += [f"draft {d} waits for approval" for d in r["drafts"]]
    return " | ".join(parts) + f" ({r['seconds']} s)"


def watch(fetch, llm=None, store=None, every: float | None = None, rounds: int | None = None, sleep=time.sleep,
          report=print) -> list[dict]:
    """Poll until stopped (Ctrl+C), or for `rounds` polls. `sleep` and `report` are swappable for tests."""
    every = S.POLL_SECONDS if every is None else every
    results, n = [], 0
    try:
        while rounds is None or n < rounds:
            r = poll_once(fetch, llm, store)
            results.append(r)
            report(describe(r))
            n += 1
            if rounds is None or n < rounds:
                sleep(every)
    except KeyboardInterrupt:
        report("watcher stopped")
    return results
