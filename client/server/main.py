import io
import os
import socket
import sys
import subprocess
import signal
import atexit
import uvicorn
from game_utils import generate_game_code, get_active_game_type
from game_registry import get_games_list, get_game_info
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, FileResponse, Response
from fastapi.middleware.cors import CORSMiddleware
from routers.websocket import router
from phone_ui.router import router as phone_router

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)
app.include_router(phone_router)


@app.get("/", response_class=HTMLResponse)
async def serve_phone_shell():
    shell_path = os.path.join(os.path.dirname(__file__), "phone_ui", "shell.html")
    with open(shell_path) as f:
        return f.read()


@app.get("/games")
async def list_games():
    return await get_games_list()


@app.get("/active-game")
async def active_game():
    game_type = get_active_game_type()
    if game_type:
        info = await get_game_info(game_type)
        return {"game_id": game_type, **(info or {})}
    return {"game_id": None}


@app.on_event("startup")
async def _start_token_refresh_loop():
    """Refresh the auth token daily so long-running servers never expire (30-day tokens)."""
    import asyncio
    from config import REMOTE_SERVER_URL
    from credentials import load_credentials, refresh_credentials

    if not REMOTE_SERVER_URL or not load_credentials():
        return

    async def _loop():
        while True:
            await asyncio.sleep(86400)  # 24h
            try:
                if await refresh_credentials(REMOTE_SERVER_URL):
                    print("[auth] Token refreshed")
                else:
                    print("[auth] Token refresh failed — if errors persist, re-run with --login")
            except Exception as e:
                print(f"[auth] Token refresh error: {e}")

    asyncio.create_task(_loop())

@app.get("/audio/{category:path}/{filename}")
async def serve_audio(category: str, filename: str):
    """Serve audio files to TV client from extracted audio ZIP."""
    if ".." in category or ".." in filename or "/" in filename:
        raise HTTPException(status_code=400, detail="Invalid path")
    if not filename.endswith(".mp3"):
        raise HTTPException(status_code=400, detail="Only .mp3 supported")

    from audio_server import get_audio_path
    path = get_audio_path(category, filename)
    if not path:
        raise HTTPException(status_code=404, detail="Audio file not found")

    return FileResponse(path, media_type="audio/mpeg")


def _get_lan_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "localhost"


_qr_png_cache: bytes | None = None


def _prebake_qr():
    global _qr_png_cache
    import qrcode
    url = f"http://{_get_lan_ip()}:8001/"
    img = qrcode.make(url)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    _qr_png_cache = buf.getvalue()
    print(f"[qr] Pre-baked QR code for {url}")


try:
    _prebake_qr()
except Exception as e:
    print(f"[qr] Pre-bake failed: {e}")


@app.get("/qr.png")
async def serve_qr():
    if _qr_png_cache is None:
        _prebake_qr()
    return Response(content=_qr_png_cache, media_type="image/png",
                    headers={"Cache-Control": "no-store"})


def start_electron_tv():

    electron_path = os.path.join(os.path.dirname(__file__), "../tv")

    cmd = ["npm", "start"]  # works for both Windows and Unix
    if sys.platform.startswith("win"):
        # Windows: create a new process group
        proc = subprocess.Popen(
            cmd,
            cwd=electron_path,
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP
        )
    else:
        # Unix: start a new session
        proc = subprocess.Popen(
            cmd,
            cwd=electron_path,
            start_new_session=True
        )
    # Register cleanup so Electron is killed when Python exits
    def cleanup():
        try:
            if sys.platform.startswith("win"):
                proc.send_signal(signal.CTRL_BREAK_EVENT)
            else:
                os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
        except Exception:
            pass

    atexit.register(cleanup)
    return proc

if __name__ == "__main__":
    from config import REMOTE_SERVER_URL
    from credentials import load_credentials, login, get_token
    from game_downloader import init_ephemeral_root

    # Handle --login flag
    if "--login" in sys.argv:
        if not REMOTE_SERVER_URL:
            print("Set REMOTE_SERVER_URL first.")
            sys.exit(1)

        import getpass
        email = input("Email: ").strip()
        password = getpass.getpass("Password: ")
        try:
            login(REMOTE_SERVER_URL, email, password)
            print(f"Logged in as {email}. Credentials saved.")
        except Exception as e:
            print(f"Login failed: {e}")
            sys.exit(1)

        # Remove --login so we continue to start the server
        sys.argv.remove("--login")

    headless = os.environ.get("PARTY_GAME_HEADLESS") == "1"

    if headless:
        print("[startup] Headless mode — skipping cloud auth and Electron launch")
    else:
        # Startup — REMOTE_SERVER_URL is mandatory in non-headless mode
        if not REMOTE_SERVER_URL:
            print("[startup] ERROR: REMOTE_SERVER_URL is required.")
            print("[startup] Example: REMOTE_SERVER_URL=http://your-server:8000 python main.py")
            sys.exit(1)

        creds = load_credentials()
        if not creds:
            print(f"[startup] Remote-Server: {REMOTE_SERVER_URL} (not logged in)")
            print("[startup] Run with --login to authenticate.")
            sys.exit(1)

        print(f"[startup] Remote-Server: {REMOTE_SERVER_URL} (logged in as {creds[0]})")

        # Refresh the auth token at startup (runs before uvicorn — no event loop yet)
        import asyncio
        from credentials import refresh_credentials
        try:
            if asyncio.run(refresh_credentials(REMOTE_SERVER_URL)):
                print("[startup] Auth token refreshed")
            else:
                print("[startup] WARNING: Token refresh failed — if errors persist, re-run with --login")
        except Exception as e:
            print(f"[startup] WARNING: Token refresh error: {e}")

    init_ephemeral_root()

    if not headless:
        try:
            electron_proc = start_electron_tv()  # Launch Electron TV
        except Exception as e:
            print(f"[startup] WARNING: Failed to launch TV client: {e}")
            electron_proc = None

    try:
        uvicorn.run("main:app", host="0.0.0.0", port=8001, reload=True)
    except KeyboardInterrupt:
        print("Shutting down Python and Electron...")
        # Cleanup will run automatically because of atexit
        # Session lease release handled by atexit in session_lease.py
        # Ephemeral game files cleaned up by atexit in game_downloader.py
