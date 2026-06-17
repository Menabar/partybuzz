"""
Remote-Server — Full API & DRM Integration Test

Tests the Remote-Server API across 3 layers:
  Layer 1: Core logic (game registry, packager, auth — no HTTP)
  Layer 2: API routes (FastAPI TestClient, in-memory SQLite)
  Layer 3: DRM session leasing (concurrent session limits, heartbeat, expiry)

Output is written to test/remote_server_output.md
"""

import sys
import os
import io
import time
import json
import zipfile
import traceback
from datetime import datetime, timedelta
from pathlib import Path

# ── Path setup ──────────────────────────────────────────────────────────────
REMOTE_DIR = os.path.join(os.path.dirname(__file__), "..", "cloud")
sys.path.insert(0, os.path.abspath(REMOTE_DIR))

OUTPUT_PATH = os.path.join(os.path.dirname(__file__), "remote_server_output.md")


# ── Report writer (same pattern as run_simulation.py) ──────────────────────
class ReportWriter:
    def __init__(self):
        self.results = []
        self.start_time = time.time()

    def log(self, layer, test_name, status, notes="", debug=""):
        self.results.append((layer, test_name, status, notes, debug))
        icon = {"PASS": "✅", "FAIL": "❌"}.get(status, "❓")
        print(f"  {icon} [{status}] {test_name}: {notes}")

    def write(self, path):
        lines = []
        lines.append("# Remote-Server — API & DRM Test Report\n")
        lines.append(f"**Date:** {time.strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append(f"**Elapsed:** {time.time() - self.start_time:.2f}s\n")
        lines.append("---\n")

        current_layer = None
        for layer, test_name, status, notes, debug in self.results:
            if layer != current_layer:
                current_layer = layer
                lines.append(f"## {layer}\n")
            icon = {"PASS": "PASS", "FAIL": "FAIL"}.get(status, "???")
            lines.append(f"### {test_name} [{icon}]\n")
            if notes:
                lines.append(f"{notes}\n")
            if debug:
                lines.append("```")
                lines.append(debug)
                lines.append("```\n")

        lines.append("---\n")
        lines.append("## Summary\n")
        lines.append("| Layer | Test | Status | Notes |")
        lines.append("|-------|------|--------|-------|")
        for layer, test_name, status, notes, _ in self.results:
            lines.append(f"| {layer} | {test_name} | {status} | {notes} |")

        counts = {"PASS": 0, "FAIL": 0}
        for _, _, status, _, _ in self.results:
            counts[status] = counts.get(status, 0) + 1
        lines.append(f"\n**Totals:** {counts['PASS']} passed, {counts['FAIL']} failed")

        Path(path).write_text("\n".join(lines))
        print(f"\nReport written to {path}")


report = ReportWriter()


# ── Test helpers ───────────────────────────────────────────────────────────
def build_test_app():
    """Create a fresh FastAPI app with in-memory SQLite for testing."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    from app.db.base import Base
    from app.db.session import get_db
    from app.models.users import User
    from app.models.purchases import Purchase
    from app.models.sessions import GameSession
    from app.routers.users import router as users_router
    from app.routers.purchases import router as purchases_router
    from app.routers.games import router as games_router
    from app.routers.sessions import router as sessions_router

    from fastapi import FastAPI

    # In-memory SQLite for isolation — StaticPool ensures all sessions share
    # the same connection (in-memory DBs are per-connection otherwise)
    from sqlalchemy.pool import StaticPool

    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestSession()
        try:
            yield db
        finally:
            db.close()

    app = FastAPI()
    app.dependency_overrides[get_db] = override_get_db
    app.include_router(users_router)
    app.include_router(purchases_router)
    app.include_router(games_router)
    app.include_router(sessions_router)

    return app


def register_and_get_token(client, email="test@test.com", name="Test", password="pass123"):
    """Register a user and return the Bearer auth header dict."""
    resp = client.post("/users/register", json={"email": email, "name": name, "password": password})
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


# ═══════════════════════════════════════════════════════════════════════════
# LAYER 1: Core Logic (no HTTP)
# ═══════════════════════════════════════════════════════════════════════════
print("\n── Layer 1: Core Logic ──────────────────────────────────────────\n")

# 1.1 Game registry loads manifests
try:
    from app.game_registry import _load_manifests, get_games_list, get_game_info

    # Force reload
    import app.game_registry
    app.game_registry._cache = None

    manifests = _load_manifests()
    assert len(manifests) >= 2, f"Expected >=2 games, got {len(manifests)}"
    assert "corrupt_a_vegan" in manifests
    assert manifests["corrupt_a_vegan"]["version"] == "1.0.0"
    assert manifests["corrupt_a_vegan"]["playable"] is True

    games_list = get_games_list()
    assert isinstance(games_list, list)
    assert any(g["id"] == "corrupt_a_vegan" for g in games_list)

    info = get_game_info("corrupt_a_vegan")
    assert info["title"] == "Corrupt A Vegan"

    assert get_game_info("nonexistent_game") is None

    report.log("Layer 1", "Game registry loads manifests", "PASS",
               f"Loaded {len(manifests)} games, lookup works")
except Exception as e:
    report.log("Layer 1", "Game registry loads manifests", "FAIL",
               str(e), traceback.format_exc())

# 1.2 Game packager creates valid ZIP
try:
    from app.game_packager import create_game_zip

    zip_bytes = create_game_zip("corrupt_a_vegan")
    assert zip_bytes is not None, "ZIP bytes should not be None"
    assert len(zip_bytes) > 0

    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
        names = zf.namelist()
        # Should have game code under corrupt_a_vegan/ prefix
        assert any(n.startswith("corrupt_a_vegan/") for n in names), f"No game code files found: {names}"
        # Should have manifest
        assert "corrupt_a_vegan/manifest.json" in names, "manifest.json missing"
        # Should have screens if they exist
        has_screens = any(n.startswith("screens/") for n in names)

    # Nonexistent game returns None
    assert create_game_zip("nonexistent") is None

    report.log("Layer 1", "Game packager creates valid ZIP", "PASS",
               f"ZIP has {len(names)} files, manifest present, screens={has_screens}")
except Exception as e:
    report.log("Layer 1", "Game packager creates valid ZIP", "FAIL",
               str(e), traceback.format_exc())

# 1.3 Auth: password hashing and token round-trip
try:
    from app.auth import hash_password, verify_password, create_token, _decode_token

    pw_hash = hash_password("mysecret")
    assert verify_password("mysecret", pw_hash), "Correct password should verify"
    assert not verify_password("wrong", pw_hash), "Wrong password should not verify"

    token = create_token(42)
    user_id = _decode_token(token)
    assert user_id == 42, f"Expected user_id=42, got {user_id}"

    assert _decode_token("garbage.token.here") is None, "Invalid token should return None"

    report.log("Layer 1", "Auth: password hashing & tokens", "PASS",
               "Hash/verify and token encode/decode work")
except Exception as e:
    report.log("Layer 1", "Auth: password hashing & tokens", "FAIL",
               str(e), traceback.format_exc())


# ═══════════════════════════════════════════════════════════════════════════
# LAYER 2: API Routes (TestClient + in-memory DB)
# ═══════════════════════════════════════════════════════════════════════════
print("\n── Layer 2: API Routes ─────────────────────────────────────────\n")

from starlette.testclient import TestClient

# 2.1 User registration
try:
    app = build_test_app()
    client = TestClient(app)

    resp = client.post("/users/register", json={
        "email": "alice@test.com", "name": "Alice", "password": "pass123"
    })
    assert resp.status_code == 200, f"Register failed: {resp.status_code} {resp.text}"
    data = resp.json()
    assert "access_token" in data

    # Duplicate email
    resp2 = client.post("/users/register", json={
        "email": "alice@test.com", "name": "Alice2", "password": "pass456"
    })
    assert resp2.status_code == 400, f"Duplicate should be 400, got {resp2.status_code}"

    report.log("Layer 2", "User registration", "PASS",
               "Register returns token, duplicate email rejected (400)")
except Exception as e:
    report.log("Layer 2", "User registration", "FAIL",
               str(e), traceback.format_exc())

# 2.2 User login
try:
    app = build_test_app()
    client = TestClient(app)

    client.post("/users/register", json={
        "email": "bob@test.com", "name": "Bob", "password": "secret"
    })

    resp = client.post("/users/login", json={"email": "bob@test.com", "password": "secret"})
    assert resp.status_code == 200
    assert "access_token" in resp.json()

    resp_bad = client.post("/users/login", json={"email": "bob@test.com", "password": "wrong"})
    assert resp_bad.status_code == 401, f"Bad password should be 401, got {resp_bad.status_code}"

    resp_nouser = client.post("/users/login", json={"email": "nobody@test.com", "password": "x"})
    assert resp_nouser.status_code == 401

    report.log("Layer 2", "User login", "PASS",
               "Valid login returns token, bad password and unknown user both 401")
except Exception as e:
    report.log("Layer 2", "User login", "FAIL",
               str(e), traceback.format_exc())

# 2.3 GET /users/me
try:
    app = build_test_app()
    client = TestClient(app)
    headers = register_and_get_token(client, "me@test.com", "MeUser")

    resp = client.get("/users/me", headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["email"] == "me@test.com"
    assert data["name"] == "MeUser"

    # No auth
    resp_noauth = client.get("/users/me")
    assert resp_noauth.status_code in (401, 403)

    report.log("Layer 2", "GET /users/me", "PASS",
               "Returns user profile, 401 without token")
except Exception as e:
    report.log("Layer 2", "GET /users/me", "FAIL",
               str(e), traceback.format_exc())

# 2.3b POST /users/refresh — token refresh
try:
    app = build_test_app()
    client = TestClient(app)
    headers = register_and_get_token(client, "refresh@test.com", "RefreshUser")

    resp = client.post("/users/refresh", headers=headers)
    assert resp.status_code == 200, f"refresh failed: {resp.status_code}"
    new_token = resp.json()["access_token"]
    assert new_token

    # New token authenticates as the same user
    resp_me = client.get("/users/me", headers={"Authorization": f"Bearer {new_token}"})
    assert resp_me.status_code == 200
    assert resp_me.json()["email"] == "refresh@test.com"

    # No auth -> rejected
    resp_noauth = client.post("/users/refresh")
    assert resp_noauth.status_code in (401, 403)

    report.log("Layer 2", "POST /users/refresh", "PASS",
               "Returns fresh token for same user, 401 without token")
except Exception as e:
    report.log("Layer 2", "POST /users/refresh", "FAIL",
               str(e), traceback.format_exc())

# 2.4 Game catalog (public)
try:
    app = build_test_app()
    client = TestClient(app)

    resp = client.get("/games/")
    assert resp.status_code == 200
    games = resp.json()
    assert isinstance(games, list)
    assert len(games) >= 2
    game_ids = [g["id"] for g in games]
    assert "corrupt_a_vegan" in game_ids
    # Each game should have version
    for g in games:
        assert "version" in g, f"Game {g['id']} missing version"

    resp_detail = client.get("/games/corrupt_a_vegan")
    assert resp_detail.status_code == 200
    assert resp_detail.json()["title"] == "Corrupt A Vegan"

    resp_404 = client.get("/games/nonexistent")
    assert resp_404.status_code == 404

    report.log("Layer 2", "Game catalog (public)", "PASS",
               f"{len(games)} games listed, detail works, 404 for unknown")
except Exception as e:
    report.log("Layer 2", "Game catalog (public)", "FAIL",
               str(e), traceback.format_exc())

# 2.5 Purchase flow
try:
    app = build_test_app()
    client = TestClient(app)
    headers = register_and_get_token(client)

    # Purchase a game
    resp = client.post("/purchases/", json={"game_id": "corrupt_a_vegan"}, headers=headers)
    assert resp.status_code == 200, f"Purchase failed: {resp.text}"
    purchase = resp.json()
    assert purchase["game_id"] == "corrupt_a_vegan"
    assert purchase["user_id"] == 1

    # Duplicate purchase
    resp_dup = client.post("/purchases/", json={"game_id": "corrupt_a_vegan"}, headers=headers)
    assert resp_dup.status_code == 400, f"Duplicate should be 400, got {resp_dup.status_code}"

    # Purchase nonexistent game
    resp_bad = client.post("/purchases/", json={"game_id": "fake_game"}, headers=headers)
    assert resp_bad.status_code == 404

    # Check my games
    resp_games = client.get("/users/me/games", headers=headers)
    assert resp_games.status_code == 200
    assert resp_games.json() == ["corrupt_a_vegan"]

    # Check my purchases
    resp_purchases = client.get("/users/me/purchases", headers=headers)
    assert resp_purchases.status_code == 200
    assert len(resp_purchases.json()) == 1

    report.log("Layer 2", "Purchase flow", "PASS",
               "Purchase works, duplicate rejected (400), nonexistent (404), /me/games correct")
except Exception as e:
    report.log("Layer 2", "Purchase flow", "FAIL",
               str(e), traceback.format_exc())

# 2.6 Game download (auth + ownership)
try:
    app = build_test_app()
    client = TestClient(app)
    headers = register_and_get_token(client)

    # Download without purchase → 403
    resp_nopurch = client.get("/games/corrupt_a_vegan/download", headers=headers)
    assert resp_nopurch.status_code == 403, f"Expected 403, got {resp_nopurch.status_code}"

    # Purchase, then download
    client.post("/purchases/", json={"game_id": "corrupt_a_vegan"}, headers=headers)
    resp_dl = client.get("/games/corrupt_a_vegan/download", headers=headers)
    assert resp_dl.status_code == 200
    assert resp_dl.headers["content-type"] == "application/zip"

    # Verify ZIP contents
    with zipfile.ZipFile(io.BytesIO(resp_dl.content)) as zf:
        names = zf.namelist()
        assert "corrupt_a_vegan/manifest.json" in names

    # No auth → 401/403
    resp_noauth = client.get("/games/corrupt_a_vegan/download")
    assert resp_noauth.status_code in (401, 403)

    report.log("Layer 2", "Game download (auth + ownership)", "PASS",
               "403 without purchase, 200 after purchase, valid ZIP, 401 without auth")
except Exception as e:
    report.log("Layer 2", "Game download (auth + ownership)", "FAIL",
               str(e), traceback.format_exc())


# ═══════════════════════════════════════════════════════════════════════════
# LAYER 3: DRM Session Leasing
# ═══════════════════════════════════════════════════════════════════════════
print("\n── Layer 3: DRM Session Leasing ────────────────────────────────\n")

# 3.1 Acquire and release session lease
try:
    app = build_test_app()
    client = TestClient(app)
    headers = register_and_get_token(client)
    client.post("/purchases/", json={"game_id": "corrupt_a_vegan"}, headers=headers)

    # Start session
    resp = client.post("/sessions/start", json={"game_id": "corrupt_a_vegan"}, headers=headers)
    assert resp.status_code == 200, f"Start failed: {resp.text}"
    session_id = resp.json()["session_id"]
    assert len(session_id) == 36  # UUID format

    # End session
    resp_end = client.post("/sessions/end", json={"session_id": session_id}, headers=headers)
    assert resp_end.status_code == 200
    assert resp_end.json()["status"] == "ended"

    report.log("Layer 3", "Acquire and release session lease", "PASS",
               f"Session {session_id[:8]}... acquired and released")
except Exception as e:
    report.log("Layer 3", "Acquire and release session lease", "FAIL",
               str(e), traceback.format_exc())

# 3.2 Concurrent session limit (1 per user)
try:
    app = build_test_app()
    client = TestClient(app)
    headers = register_and_get_token(client)
    client.post("/purchases/", json={"game_id": "corrupt_a_vegan"}, headers=headers)

    # Start first session
    resp1 = client.post("/sessions/start", json={"game_id": "corrupt_a_vegan"}, headers=headers)
    assert resp1.status_code == 200

    # Try to start second session → 409
    resp2 = client.post("/sessions/start", json={"game_id": "corrupt_a_vegan"}, headers=headers)
    assert resp2.status_code == 409, f"Expected 409, got {resp2.status_code}: {resp2.text}"

    # End first, start again → should work
    sid = resp1.json()["session_id"]
    client.post("/sessions/end", json={"session_id": sid}, headers=headers)
    resp3 = client.post("/sessions/start", json={"game_id": "corrupt_a_vegan"}, headers=headers)
    assert resp3.status_code == 200, f"Re-start failed after release: {resp3.text}"

    report.log("Layer 3", "Concurrent session limit", "PASS",
               "Second session rejected (409), works again after release")
except Exception as e:
    report.log("Layer 3", "Concurrent session limit", "FAIL",
               str(e), traceback.format_exc())

# 3.3 Session requires ownership
try:
    app = build_test_app()
    client = TestClient(app)
    headers = register_and_get_token(client)
    # Do NOT purchase — try to start session

    resp = client.post("/sessions/start", json={"game_id": "corrupt_a_vegan"}, headers=headers)
    assert resp.status_code == 403, f"Expected 403 for unpurchased game, got {resp.status_code}"

    report.log("Layer 3", "Session requires ownership", "PASS",
               "403 when game not purchased")
except Exception as e:
    report.log("Layer 3", "Session requires ownership", "FAIL",
               str(e), traceback.format_exc())

# 3.4 Heartbeat extends session
try:
    app = build_test_app()
    client = TestClient(app)
    headers = register_and_get_token(client)
    client.post("/purchases/", json={"game_id": "corrupt_a_vegan"}, headers=headers)

    resp = client.post("/sessions/start", json={"game_id": "corrupt_a_vegan"}, headers=headers)
    sid = resp.json()["session_id"]

    resp_hb = client.post("/sessions/heartbeat", json={"session_id": sid}, headers=headers)
    assert resp_hb.status_code == 200
    assert resp_hb.json()["status"] == "ok"

    # Heartbeat with wrong session_id → 404
    resp_bad = client.post("/sessions/heartbeat", json={"session_id": "fake-id"}, headers=headers)
    assert resp_bad.status_code == 404

    report.log("Layer 3", "Heartbeat extends session", "PASS",
               "Heartbeat returns ok, unknown session_id returns 404")
except Exception as e:
    report.log("Layer 3", "Heartbeat extends session", "FAIL",
               str(e), traceback.format_exc())

# 3.5 Stale session auto-cleanup
try:
    from datetime import datetime, timezone
    from app.db.base import Base
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from app.models.sessions import GameSession as GameSessionModel
    from app.models.users import User
    from app.models.purchases import Purchase
    from app.db.session import get_db

    app = build_test_app()
    client = TestClient(app)
    headers = register_and_get_token(client)
    client.post("/purchases/", json={"game_id": "corrupt_a_vegan"}, headers=headers)

    # Start a session
    resp = client.post("/sessions/start", json={"game_id": "corrupt_a_vegan"}, headers=headers)
    assert resp.status_code == 200
    sid = resp.json()["session_id"]

    # Manually age the session's heartbeat to simulate staleness
    # Access the db through the override
    for dep_override in app.dependency_overrides.values():
        db_gen = dep_override()
        db = next(db_gen)
        session_row = db.query(GameSessionModel).filter(GameSessionModel.id == sid).first()
        session_row.last_heartbeat = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(minutes=10)
        db.commit()
        db.close()
        break

    # Now starting a new session should succeed (stale one gets cleaned up)
    resp2 = client.post("/sessions/start", json={"game_id": "corrupt_a_vegan"}, headers=headers)
    assert resp2.status_code == 200, f"Expected 200 after stale cleanup, got {resp2.status_code}: {resp2.text}"

    report.log("Layer 3", "Stale session auto-cleanup", "PASS",
               "Stale session (10min no heartbeat) cleaned up, new session allowed")
except Exception as e:
    report.log("Layer 3", "Stale session auto-cleanup", "FAIL",
               str(e), traceback.format_exc())

# 3.6 Different users can have concurrent sessions
try:
    app = build_test_app()
    client = TestClient(app)
    headers_a = register_and_get_token(client, "a@test.com", "UserA", "pass")
    headers_b = register_and_get_token(client, "b@test.com", "UserB", "pass")
    client.post("/purchases/", json={"game_id": "corrupt_a_vegan"}, headers=headers_a)
    client.post("/purchases/", json={"game_id": "corrupt_a_vegan"}, headers=headers_b)

    resp_a = client.post("/sessions/start", json={"game_id": "corrupt_a_vegan"}, headers=headers_a)
    assert resp_a.status_code == 200

    resp_b = client.post("/sessions/start", json={"game_id": "corrupt_a_vegan"}, headers=headers_b)
    assert resp_b.status_code == 200

    report.log("Layer 3", "Different users can have concurrent sessions", "PASS",
               "Two different users each have active sessions simultaneously")
except Exception as e:
    report.log("Layer 3", "Different users can have concurrent sessions", "FAIL",
               str(e), traceback.format_exc())


# ═══════════════════════════════════════════════════════════════════════════
# Write report
# ═══════════════════════════════════════════════════════════════════════════
report.write(OUTPUT_PATH)

# Exit with error code if any failures
fail_count = sum(1 for _, _, s, _, _ in report.results if s == "FAIL")
if fail_count:
    print(f"\n❌ {fail_count} test(s) failed")
    sys.exit(1)
else:
    print(f"\n✅ All {len(report.results)} tests passed")
