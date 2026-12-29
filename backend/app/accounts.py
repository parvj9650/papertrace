"""Accounts: signing up, signing in with a password or with Google, and who is signed in.

A password is never saved. We keep only a scrambled form (scrypt) that can check a password but can't be turned back into it.
"""
import hashlib
import hmac
import re
import secrets
import time
import unicodedata

from fastapi import Depends, Header, HTTPException
from google.auth.exceptions import GoogleAuthError, TransportError
from google.auth.transport import requests
from google.oauth2 import id_token

from app.config import setting
from app.db import work

STAY_SIGNED_IN = 60 * 24 * 3600  # 60 days, in seconds
COST = {"n": 2**15, "r": 8, "p": 1}  # how much work it takes to try one password, so that guessing millions is hopeless
MAX_WRONG, WAIT = 10, 15 * 60  # wrong passwords for one account, and for how long they count
wrong: dict[str, list[float]] = {}  # {user id: when each wrong password came}


def sign_up(email: str, name: str, password: str) -> dict:
    email, name = tidy(email).casefold(), tidy(name)
    if len(email) > 254 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email) or not email.isprintable():
        raise HTTPException(400, "This email address does not look right. Check it, then try again.")
    if not 3 <= len(name) <= 30 or not name.isprintable():
        raise HTTPException(400, "Choose a username with 3 to 30 characters.")
    if "@" in name:  # or someone could take another student's email as a username
        raise HTTPException(400, "A username can't have an @ in it. Put your email in the box above it.")
    if len(clean(password)) < 8:
        raise HTTPException(400, "This password is too short. Use at least 8 characters.")
    if clean(password).casefold() in (name.casefold(), email):
        raise HTTPException(400, "Your password can't be the same as your username or email.")
    salt = secrets.token_hex(16)
    with work() as run:
        new = add_user(run, name, email, password=f"{salt}${scramble(password, salt)}")
        if not new:
            taken = "An account with this email" if run("SELECT 1 FROM users WHERE email = %s", email) else "This username"
            raise HTTPException(409, f"{taken} already exists. Sign in if it is yours, or choose another one.")
        return {"name": name, "token": start_session(run, new)}


def add_user(run, name: str, email: str, password: str = "", google_id: str | None = None) -> str | None:
    """The new account's id, or None if its username, email or Google account is taken. No password means: only with Google."""
    new = run("INSERT INTO users (id, login, name, password, email, google_id) VALUES (%s, %s, %s, %s, %s, %s) ON CONFLICT DO NOTHING RETURNING id",
              secrets.token_hex(8), name.casefold(), name, password, email, google_id)
    return new[0][0] if new else None


def sign_in(name_or_email: str, password: str) -> dict:
    login, now = tidy(name_or_email).casefold(), time.time()
    with work() as run:
        found = [run(f"SELECT id, name, password FROM users WHERE {column} = %s", login) for column in ("email", "login")]
    user_id, name, saved = (found[0] or found[1] or [(login, "", "")])[0]
    for other in [k for k, times in wrong.items() if times[-1] < now - WAIT]:
        wrong.pop(other, None)
    if len(wrong.get(user_id, [])) >= MAX_WRONG:
        raise HTTPException(429, "Too many wrong passwords for this account. Wait 15 minutes, then try again.")
    if name and not saved:
        raise HTTPException(401, "This account has no password. Use the Google button to sign in.")
    salt, _, right = saved.partition("$")
    if not hmac.compare_digest(scramble(password, salt), right):
        wrong.setdefault(user_id, []).append(now)
        raise HTTPException(401, "The username, email or password is not right. Check them, then try again.")
    wrong.pop(user_id, None)
    with work() as run:
        run("DELETE FROM sessions WHERE ends < %s", now)
        return {"name": name, "token": start_session(run, user_id)}


def sign_in_with_google(credential: str) -> dict:
    person = ask_google(credential)
    google_id, email = person["sub"], tidy(person["email"]).casefold()
    with work() as run:
        found = run("SELECT id, name FROM users WHERE google_id = %s", google_id)
        if not found:
            # Someone made an account with this email and a password. Only now do we know who really owns the email.
            # So that password and every sign-in made with it stop working. Otherwise a stranger could read along.
            found = run("UPDATE users SET google_id = %s, password = '' WHERE email = %s AND google_id IS NULL RETURNING id, name", google_id, email)
            if found:
                run("DELETE FROM sessions WHERE user_id = %s", found[0][0])
        if not found:
            name = free_name(run, person.get("name") or email.split("@")[0])
            found = [(add_user(run, name, email, google_id=google_id), name)]
        if not found[0][0]:
            raise HTTPException(409, "This Google account could not be added. Please try again.")
        return {"name": found[0][1], "token": start_session(run, found[0][0])}


def ask_google(credential: str) -> dict:
    """Checks that Google made this credential, for our website, and that it is still fresh."""
    website = setting("GOOGLE_CLIENT_ID")
    if not website:
        raise HTTPException(503, "Signing in with Google is not set up here. Use your email and a password.")
    try:
        person = id_token.verify_oauth2_token(credential, requests.Request(), website, clock_skew_in_seconds=10)
    except TransportError as problem:
        raise HTTPException(503, "PaperTrace could not reach Google. Please try again in a moment.") from problem
    except (ValueError, GoogleAuthError) as problem:
        raise HTTPException(401, "Google could not confirm this sign-in. Please try again.") from problem
    if not person.get("email") or person.get("email_verified") is not True:
        raise HTTPException(401, "Confirm the email address of your Google account first, then try again.")
    return person


def free_name(run, wanted: str) -> str:
    """The name from Google, or with a number after it if another student has the same name."""
    wanted = tidy("".join(c for c in clean(wanted) if c.isprintable() and c != "@"))[:26].strip()
    if len(wanted) < 3:
        wanted = "Student"
    name, number = wanted, 1
    while run("SELECT 1 FROM users WHERE login = %s", name.casefold()):
        number += 1
        name = f"{wanted} {number}"
    return name


def sign_out(token: str) -> None:
    with work() as run:
        run("DELETE FROM sessions WHERE token = %s", fingerprint(token))


def start_session(run, user_id: str) -> str:
    """The browser keeps the token and sends it along. We keep only its fingerprint, so a stolen database can't sign anyone in."""
    token = secrets.token_urlsafe(32)
    run("INSERT INTO sessions (token, user_id, ends) VALUES (%s, %s, %s)", fingerprint(token), user_id, time.time() + STAY_SIGNED_IN)
    return token


def token_sent(authorization: str = Header("")) -> str:
    return authorization.removeprefix("Bearer ").strip()


def user_or_guest(token: str = Depends(token_sent)) -> str | None:
    """The id of the account that sent this request, or None for a guest."""
    if not token:
        return None
    with work() as run:
        found = run("SELECT user_id FROM sessions WHERE token = %s AND ends > %s", fingerprint(token), time.time())
    return found[0][0] if found else None


def user(user_id: str | None = Depends(user_or_guest)) -> str:
    if not user_id:
        raise HTTPException(401, "Please sign in again.")
    return user_id


def clean(text: str) -> str:
    return unicodedata.normalize("NFKC", text)  # two keyboards can type the same letter in different ways


def tidy(text: str) -> str:
    return " ".join(clean(text).split())


def scramble(password: str, salt: str) -> str:
    return hashlib.scrypt(clean(password).encode(), salt=salt.encode(), maxmem=64 * 1024 * 1024, **COST).hex()


def fingerprint(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()
