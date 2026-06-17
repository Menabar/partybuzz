import json
from pathlib import Path

import httpx

CREDENTIALS_DIR = Path.home() / ".partybuzz"
CREDENTIALS_FILE = CREDENTIALS_DIR / "credentials.json"


def save_credentials(email: str, token: str):
    CREDENTIALS_DIR.mkdir(parents=True, exist_ok=True)
    with open(CREDENTIALS_FILE, "w") as f:
        json.dump({"email": email, "token": token}, f)


def load_credentials():
    """Returns (email, token) or None."""
    if not CREDENTIALS_FILE.exists():
        return None
    try:
        with open(CREDENTIALS_FILE) as f:
            data = json.load(f)
        return data["email"], data["token"]
    except (json.JSONDecodeError, KeyError):
        return None


def clear_credentials():
    if CREDENTIALS_FILE.exists():
        CREDENTIALS_FILE.unlink()


def get_token():
    """Get the stored auth token, or None."""
    creds = load_credentials()
    return creds[1] if creds else None


async def refresh_credentials(remote_url: str) -> bool:
    """Exchange the current token for a fresh one and save it.

    Returns True on success, False if there are no credentials or the
    server rejected the token (expired — needs a full --login).
    """
    creds = load_credentials()
    if not creds:
        return False
    email, token = creds

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(
                f"{remote_url}/users/refresh",
                headers={"Authorization": f"Bearer {token}"},
            )
        resp.raise_for_status()
    except Exception as e:
        print(f"[credentials] Token refresh failed: {e}")
        return False

    save_credentials(email, resp.json()["access_token"])
    return True


def login(remote_url: str, email: str, password: str):
    """Log in to the Remote-Server and save credentials locally.

    Returns the token on success, raises on failure.
    """
    resp = httpx.post(
        f"{remote_url}/users/login",
        json={"email": email, "password": password},
        timeout=15,
    )
    resp.raise_for_status()
    token = resp.json()["access_token"]
    save_credentials(email, token)
    return token
