#!/usr/bin/env python3
"""
Visual Browser Test — Corrupt A Vegan

Launches all services and opens 5 windows so you can play through
the game visually and see output at each step.

  1. FastAPI game server (port 8001)
  2. Phone-Client dev server (port 3000)
  3. Electron TV client
  4. 4 browser tabs for phone players (pre-filled with game code)

Usage:
    python3 test/run_visual.py

Press Ctrl+C to shut everything down.
"""

import os
import sys
import re
import time
import signal
import atexit
import subprocess
import threading
import webbrowser
import urllib.request

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVER_DIR = os.path.join(PROJECT_ROOT, "client", "server")
PHONE_DIR = os.path.join(PROJECT_ROOT, "client", "phone")
TV_DIR = os.path.join(PROJECT_ROOT, "client", "tv")

processes = []
game_code = None
code_event = threading.Event()


def cleanup():
    """Kill all child process groups on exit."""
    for proc in processes:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
        except Exception:
            try:
                proc.terminate()
            except Exception:
                pass


atexit.register(cleanup)


def start_process(name, cmd, cwd, pipe_stdout=False, env_extra=None):
    """Start a subprocess in a new session."""
    print(f"  Starting {name}...")
    stdout = subprocess.PIPE if pipe_stdout else subprocess.DEVNULL
    stderr = subprocess.STDOUT if pipe_stdout else subprocess.DEVNULL
    env = None
    if env_extra:
        env = {**os.environ, **env_extra}
    proc = subprocess.Popen(
        cmd,
        cwd=cwd,
        stdout=stdout,
        stderr=stderr,
        env=env,
        start_new_session=True,
    )
    processes.append(proc)
    return proc


def output_reader(proc, prefix):
    """Read subprocess stdout and print each line with a prefix."""
    for line in iter(proc.stdout.readline, b""):
        text = line.decode("utf-8", errors="replace").rstrip()
        if text:
            print(f"[{prefix}] {text}")
    proc.stdout.close()


def server_reader(proc):
    """Read server stdout, print it, and scan for game code."""
    global game_code
    for line in iter(proc.stdout.readline, b""):
        text = line.decode("utf-8", errors="replace").rstrip()
        print(f"[server] {text}")
        if not code_event.is_set():
            match = re.search(r"Game code:\s*([A-Z0-9]{4})", text)
            if match:
                game_code = match.group(1)
                code_event.set()
    proc.stdout.close()


def wait_for_http(url, timeout=30):
    """Poll until an HTTP server responds."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            urllib.request.urlopen(url, timeout=2)
            return True
        except Exception:
            time.sleep(0.5)
    return False


def main():
    print("=" * 55)
    print("  Party Game — Visual Browser Test")
    print("=" * 55)
    print()

    # 1. Start FastAPI server (with stdout piped for game code extraction)
    #    PYTHONUNBUFFERED=1 ensures print() output is flushed immediately
    server_proc = start_process(
        "FastAPI server (port 8001)",
        [sys.executable, "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"],
        cwd=SERVER_DIR,
        pipe_stdout=True,
        env_extra={"PYTHONUNBUFFERED": "1"},
    )
    reader = threading.Thread(target=server_reader, args=(server_proc,), daemon=True)
    reader.start()

    # 2. Start Phone-Client dev server (pipe output for logs)
    phone_proc = start_process(
        "Phone-Client dev server (port 3000)",
        ["npm", "run", "dev"],
        cwd=PHONE_DIR,
        pipe_stdout=True,
    )
    threading.Thread(target=output_reader, args=(phone_proc, "phone-dev"), daemon=True).start()

    # 3. Launch Electron TV client (pipe output for [tv] console.log forwarding)
    tv_proc = start_process(
        "Electron TV client",
        ["npm", "start"],
        cwd=TV_DIR,
        pipe_stdout=True,
    )
    threading.Thread(target=output_reader, args=(tv_proc, "electron"), daemon=True).start()

    # 4. Wait for game code from server stdout (set when TV connects)
    print("\n  Waiting for game code (TV must connect to server)...")
    code_event.wait(timeout=20)

    if game_code:
        print(f"  Game code: {game_code}")
    else:
        print("  Could not detect game code — will open phone client root page")

    # 5. Wait for phone dev server to be ready
    print("  Waiting for phone dev server...")
    if not wait_for_http("http://localhost:3000", timeout=30):
        print("  Warning: phone dev server not responding, opening tabs anyway")

    # 6. Open 4 browser tabs with auto_join (use open_new_tab for tabs 2-4)
    #    Each tab hits /?auto_join=CODE which auto-calls POST /corrupt/join,
    #    stores token in localStorage, and redirects to /game
    print("\n  Opening 4 phone player tabs...\n")
    for i in range(1, 5):
        if game_code:
            url = f"http://localhost:3000/?auto_join={game_code}"
        else:
            url = "http://localhost:3000"
        print(f"  Tab {i}: {url}")
        if i == 1:
            webbrowser.open(url)
        else:
            webbrowser.open_new_tab(url)
        time.sleep(0.5)

    print("=" * 55)
    print("  All windows launched!")
    print()
    if game_code:
        print(f"  Game code: {game_code}")
        print(f"  4 players auto-joining via token auth")
    print()
    print("  Next steps:")
    print("    1. Select a game on the TV menu (e.g. 'Corrupt A Vegan')")
    print("    2. Click 'Start Game' on the TV lobby screen")
    print("    3. Check role cards on each phone tab")
    print("    4. Vote on each phone tab")
    print("    5. Watch results on TV + phones")
    print()
    print("  Press Ctrl+C to shut down all services")
    print("=" * 55)
    print()

    # 7. Keep running, streaming server output, until Ctrl+C
    try:
        while True:
            time.sleep(1)
            # Check if server is still alive
            if server_proc.poll() is not None:
                print("\n[server] Process exited unexpectedly")
                break
    except KeyboardInterrupt:
        print("\n\nShutting down...")


if __name__ == "__main__":
    main()
