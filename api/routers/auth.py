"""Login, logout, who am I, the demo-login list; and the two guards every other route uses:
    signed_in     a valid scout_session cookie, else 401
    recruiter(w)  the recruiter role, else 403 "Hiring managers can't <w>"
The cookie is httpOnly + SameSite=Lax: the web app reaches the API through its own origin (a Next.js rewrite)."""
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel

from scout import auth, pipeline

router = APIRouter(tags=["auth"])


class LoginBody(BaseModel):
    username: str
    password: str


class User(BaseModel):
    username: str
    display_name: str
    role: str


class DemoUser(User):
    password: str
    can: str


CAN = {"recruiter": "Everything: screen, rank, approve emails, jobs, Gmail, erase.",
       "hiring_manager": "Read, compare, notes, move stages from new to interview. No emails, erase or settings."}


def signed_in(request: Request) -> dict:
    user = auth.user_for(request.cookies.get(auth.COOKIE))
    if user is None:
        raise HTTPException(401, "Log in first.")
    return user


def recruiter(what: str):
    """A dependency: the signed-in user if a recruiter, else 403 with what they tried."""
    def check(user: dict = Depends(signed_in)) -> dict:
        if user["role"] != "recruiter":
            raise HTTPException(403, f"Hiring managers can't {what}.")
        return user
    return check


def audit(user: dict, action: str, entity: str, detail: dict | None = None) -> None:
    """One audit row with the person as the actor (ids and numbers only in detail, as pipeline.audit keeps)."""
    pipeline.audit(action, entity, detail or {}, actor=user["username"])


@router.post("/auth/login")
def login(body: LoginBody, response: Response) -> User:
    got = auth.login(body.username, body.password)
    if got is None:
        raise HTTPException(401, "Wrong username or password.")
    user, token = got
    response.set_cookie(auth.COOKIE, token, max_age=auth.SESSION_HOURS * 3600, httponly=True, samesite="lax", path="/")
    audit(user, "login", f"user:{user['username']}")
    return User(**user)


@router.post("/auth/logout")
def logout(request: Request, response: Response) -> dict:
    auth.logout(request.cookies.get(auth.COOKIE))
    response.delete_cookie(auth.COOKIE, path="/")
    return {"ok": True}


@router.get("/auth/me")
def me(user: dict = Depends(signed_in)) -> User:
    return User(**user)


@router.get("/auth/demo-users")
def demo_users() -> list[DemoUser]:
    """The one-click demo logins (with their passwords), only while SCOUT_DEMO_LOGINS=1 (the default)."""
    if not auth.demo_logins_shown():
        raise HTTPException(404, "Demo logins are turned off.")
    return [DemoUser(username=u["username"].lower(), display_name=u.get("display_name") or u["username"],
                     role=u["role"], password=u["password"], can=CAN[u["role"]]) for u in auth.configured()]
