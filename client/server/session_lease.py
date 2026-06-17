import asyncio
import atexit

import httpx

from config import REMOTE_SERVER_URL
from credentials import get_token

_active_session_id = None
_heartbeat_task = None
_on_lease_lost = None

HEARTBEAT_INTERVAL = 60  # seconds


def _auth_headers():
    token = get_token()
    if token:
        return {"Authorization": f"Bearer {token}"}
    return {}


def set_lease_lost_callback(callback):
    """Register a callback invoked when the lease expires or heartbeat fails."""
    global _on_lease_lost
    _on_lease_lost = callback


async def acquire_lease(game_id: str):
    """Acquire a session lease from Remote-Server.

    Returns session_id on success, raises on failure.
    """
    global _active_session_id

    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.post(
            f"{REMOTE_SERVER_URL}/sessions/start",
            json={"game_id": game_id},
            headers=_auth_headers(),
        )
    if resp.status_code == 401:
        raise RuntimeError(
            "Auth token invalid or expired — re-run `python main.py --login`"
        )
    resp.raise_for_status()
    data = resp.json()
    _active_session_id = data["session_id"]
    print(f"[lease] Acquired session lease: {_active_session_id}")
    return _active_session_id


async def release_lease():
    """Release the active session lease."""
    global _active_session_id

    if not _active_session_id:
        return

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            await client.post(
                f"{REMOTE_SERVER_URL}/sessions/end",
                json={"session_id": _active_session_id},
                headers=_auth_headers(),
            )
        print(f"[lease] Released session lease: {_active_session_id}")
    except Exception as e:
        print(f"[lease] Failed to release lease: {e}")

    _active_session_id = None


async def send_heartbeat():
    """Send a single heartbeat for the active session."""
    if not _active_session_id:
        return False

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(
                f"{REMOTE_SERVER_URL}/sessions/heartbeat",
                json={"session_id": _active_session_id},
                headers=_auth_headers(),
            )
        if resp.status_code == 410:
            print("[lease] Session expired on server.")
            return False
        resp.raise_for_status()
        return True
    except Exception as e:
        print(f"[lease] Heartbeat failed: {e}")
        return False


async def start_heartbeat():
    """Start a background heartbeat loop (run as asyncio task)."""
    global _heartbeat_task

    async def _loop():
        while True:
            await asyncio.sleep(HEARTBEAT_INTERVAL)
            if not await send_heartbeat():
                print("[lease] Stopping heartbeat — session no longer valid.")
                if _on_lease_lost:
                    _on_lease_lost()
                break

    _heartbeat_task = asyncio.create_task(_loop())
    return _heartbeat_task


def stop_heartbeat():
    """Cancel the heartbeat background task."""
    global _heartbeat_task
    if _heartbeat_task:
        _heartbeat_task.cancel()
        _heartbeat_task = None


def get_active_lease():
    return _active_session_id


# Release lease on process exit. release_lease() is async and atexit can't run
# coroutines, so this sync fallback posts directly.
def _release_lease_atexit():
    if not _active_session_id:
        return
    try:
        httpx.post(
            f"{REMOTE_SERVER_URL}/sessions/end",
            json={"session_id": _active_session_id},
            headers=_auth_headers(),
            timeout=5,
        )
    except Exception:
        pass


atexit.register(_release_lease_atexit)
