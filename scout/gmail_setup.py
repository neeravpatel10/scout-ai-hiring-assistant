"""Connecting Gmail from the dashboard (no terminal): check and save credentials.json, sign in once per permission,
show what is connected, disconnect. Same two tokens as intake.login (least privilege):
    token_read.json  gmail.readonly  intake + watcher
    token_send.json  gmail.send      approved replies only
The files live in settings.SECRETS. Their contents are never shown: they are keys to a mailbox."""
import json
from datetime import datetime, timedelta

from google_auth_oauthlib.flow import InstalledAppFlow

from . import settings as S
from .intake import TOKENS

TESTING_DAYS = 7     # a "Testing" OAuth app's refresh token expires after 7 days (Google OAuth 2.0 docs, "Expiration")
SIGN_IN_SECONDS = 180
STEPS = [   # (what to do, where); Google renamed the consent screen to "Google Auth Platform" in 2025
    ("Enable the Gmail API", "https://console.cloud.google.com/apis/library/gmail.googleapis.com"),
    ("Google Auth Platform → Branding: app name + support email (click Get started the first time)",
     "https://console.developers.google.com/auth/branding"),
    ("Audience → Test users → Add users: the Gmail address Scout will read", "https://console.developers.google.com/auth/audience"),
    ("Data access → Add or remove scopes: gmail.readonly and gmail.send", "https://console.developers.google.com/auth/scopes"),
    ("Clients → Create client → Desktop app → Create → Download JSON", "https://console.developers.google.com/auth/clients"),
]


def credentials_path():
    return S.SECRETS / "credentials.json"


def token_path(kind: str):
    return S.SECRETS / TOKENS[kind][0]


def check_credentials(data: bytes) -> str:
    """'' when the bytes are a Desktop-app OAuth client, else what is wrong, in plain words."""
    try:
        doc = json.loads(data.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return "This is not a JSON file. Download the client again: Clients → your Desktop client → Download JSON."
    if not isinstance(doc, dict):
        return "This JSON is not an OAuth client file."
    if "web" in doc:
        return ("This is a Web application client. Scout signs in like a desktop app: create a new client with "
                "Application type = Desktop app and upload that one.")
    if not isinstance(doc.get("installed"), dict) or not doc["installed"].get("client_id"):
        return "This is not a Desktop-app OAuth client (no \"installed\" section with a client_id)."
    return ""


def save_credentials(data: bytes) -> None:
    """Raises ValueError with the reason when the file is not a Desktop-app client; otherwise saves it."""
    if problem := check_credentials(data):
        raise ValueError(problem)
    S.SECRETS.mkdir(parents=True, exist_ok=True)
    credentials_path().write_bytes(data)


def connect(kind: str):
    """Open Google's sign-in in the browser for ONE permission and save the token, exactly as intake.login does.
    Gives up after SIGN_IN_SECONDS (the flow then raises): the caller shows a friendly message."""
    if not credentials_path().exists():
        raise FileNotFoundError("Upload credentials.json first (step 5).")
    name, scopes = TOKENS[kind]
    flow = InstalledAppFlow.from_client_secrets_file(str(credentials_path()), scopes)
    creds = flow.run_local_server(port=0, timeout_seconds=SIGN_IN_SECONDS, open_browser=True)
    if creds is None:
        raise TimeoutError("no sign-in arrived")
    token_path(kind).write_text(creds.to_json(), encoding="utf-8")
    return token_path(kind)


def token_status(kind: str) -> dict | None:
    """What a token allows and how long it lasts, read from the file (no network). None when there is no token."""
    path = token_path(kind)
    if not path.exists():
        return None
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        doc = {}
    saved = datetime.fromtimestamp(path.stat().st_mtime)
    return {"scopes": doc.get("scopes", []), "expiry": doc.get("expiry", ""), "refresh": bool(doc.get("refresh_token")),
            "saved": saved, "sign_in_again": saved + timedelta(days=TESTING_DAYS)}


def profile_address(service) -> str:
    """The connected mailbox's address (getProfile works with gmail.readonly; gmail.send can't call it)."""
    return service.users().getProfile(userId="me").execute().get("emailAddress", "")


def disconnect(kind: str) -> bool:
    path = token_path(kind)
    if path.exists():
        path.unlink()
        return True
    return False
