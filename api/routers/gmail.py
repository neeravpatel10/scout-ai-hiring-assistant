"""The Gmail connection: the setup checklist, credentials.json upload (checked, never echoed), connect (opens the
browser on THIS machine), status with a masked address, disconnect, check now. """
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from scout import gmail_setup as G

from .. import state
from .auth import audit, recruiter
from ..convert import masked
from ..models_ops import ConnectBody, GmailStatus, InboxResult, Step, TokenStatus
from .inbox import check

router = APIRouter(tags=["gmail"])


def token(kind: str) -> TokenStatus | None:
    info = G.token_status(kind)
    if info is None:
        return None
    return TokenStatus(**info, sending_allowed=any(s.endswith("gmail.send") for s in info["scopes"]))


def account() -> str | None:
    """The connected mailbox, masked (cached: one getProfile call per connection). None when it can't be read."""
    if G.token_status("read") is None:
        return None
    if "gmail_address" not in state.CACHE:
        try:
            state.CACHE["gmail_address"] = masked(G.profile_address(state.gmail("read")))
        except Exception:           # an expired or revoked token: the page offers to connect again
            return None
    return state.CACHE["gmail_address"]


@router.get("/gmail/status")
def status() -> GmailStatus:
    return GmailStatus(credentials=G.credentials_path().exists(), read=token("read"), send=token("send"),
                       account_masked=account(), steps=[Step(what=w, url=u) for w, u in G.STEPS])


@router.post("/gmail/credentials")
def credentials(file: UploadFile = File(...), user: dict = Depends(recruiter("change Gmail settings"))) -> GmailStatus:
    """Must be a Desktop-app OAuth client JSON (else 422 with the reason). Saved, never sent back."""
    G.save_credentials(file.file.read())
    audit(user, "gmail_credentials_saved", "gmail:credentials")
    return status()


@router.post("/gmail/connect")
def connect(body: ConnectBody, user: dict = Depends(recruiter("connect Gmail"))) -> GmailStatus:
    """Opens Google's sign-in in the browser on the machine running the API and waits (up to 3 minutes)."""
    try:
        G.connect(body.kind)
    except FileNotFoundError as error:
        raise HTTPException(409, str(error)) from None
    except Exception as error:      # closed tab, timeout, wrong account: say what to do
        raise HTTPException(409, f"Not connected ({error.__class__.__name__}). Try again; if Google says 'access "
                                 "blocked', add this account as a test user (step 3).") from None
    state.forget_gmail()
    audit(user, "gmail_connected", f"gmail:{body.kind}")
    return status()


@router.delete("/gmail/{kind}")
def disconnect(kind: str, user: dict = Depends(recruiter("disconnect Gmail"))) -> GmailStatus:
    if kind not in ("read", "send"):
        raise HTTPException(404, "kind is read or send")
    G.disconnect(kind)
    audit(user, "gmail_disconnected", f"gmail:{kind}")
    state.forget_gmail()
    return status()


@router.post("/gmail/check")
def gmail_check(user: dict = Depends(recruiter("check the inbox"))) -> InboxResult:
    if G.token_status("read") is None:
        raise HTTPException(409, "Gmail (read) is not connected")
    return check("gmail")
