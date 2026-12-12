import hashlib
import os
import secrets
from typing import Annotated

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from backend.db import DB, conflict

router = APIRouter(prefix="/api")
hasher = PasswordHasher()
dummy_hash = hasher.hash(secrets.token_urlsafe(24))
cookie = "relay_session"


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str = Field(pattern=r"^[a-z0-9_.-]{3,32}$")
    password: str = Field(min_length=10, max_length=128)


def digest(raw):
    return hashlib.sha256(raw.encode()).hexdigest()


def current(request: Request, db: DB):
    raw = request.cookies.get(cookie, "")
    account = db.execute("""
        SELECT u.id, u.username, u.role, u.team_id, s.csrf
          FROM sessions s JOIN users u ON u.id=s.user_id
         WHERE s.digest=%s AND s.expires_at > now()
    """, (digest(raw),)).fetchone()
    if not account:
        raise HTTPException(401, "Sign in to continue")
    if request.method != "GET":
        sent = request.headers.get("X-CSRF-Token", "")
        if not secrets.compare_digest(sent.encode(), account["csrf"].encode()):
            raise HTTPException(403, "Refresh the page and try again")
    return account


User = Annotated[dict, Depends(current, scope="function")]


def require(user, role):
    if user["role"] != role:
        raise HTTPException(403, "This action is not available to your role")


def issue(db, account, request, response):
    raw, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    db.execute("DELETE FROM sessions WHERE expires_at <= now() OR digest=%s",
               (digest(request.cookies.get(cookie, "")),))
    db.execute("""INSERT INTO sessions VALUES (%s,%s,%s, now()+interval '8 hours')""",
               (digest(raw), account["id"], csrf))
    response.set_cookie(cookie, raw, httponly=True, samesite="strict",
                        secure=os.getenv("COOKIE_SECURE", "false").lower() == "true",
                        max_age=28800)
    return {**account, "csrf": csrf}


@router.post("/signup", status_code=201)
def signup(data: Credentials, request: Request, response: Response, db: DB):
    account = db.execute("""
        INSERT INTO users (username,password_hash,role) VALUES (%s,%s,'citizen')
        ON CONFLICT DO NOTHING RETURNING id,username,role,team_id
    """, (data.username, hasher.hash(data.password))).fetchone()
    if not account:
        conflict("Username already in use")
    return issue(db, account, request, response)


@router.post("/login")
def login(data: Credentials, request: Request, response: Response, db: DB):
    account = db.execute("SELECT * FROM users WHERE username=%s", (data.username,)).fetchone()
    try:
        hasher.verify(account.pop("password_hash") if account else dummy_hash, data.password)
    except VerifyMismatchError:
        raise HTTPException(401, "Incorrect username or password") from None
    if not account:
        raise HTTPException(401, "Incorrect username or password")
    return issue(db, account, request, response)


@router.get("/me")
def me(user: User):
    return user


@router.post("/logout")
def logout(request: Request, response: Response, db: DB, user: User):
    db.execute("DELETE FROM sessions WHERE digest=%s", (digest(request.cookies[cookie]),))
    response.delete_cookie(cookie)
    return {"ok": True}
