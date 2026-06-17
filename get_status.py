#!/usr/bin/env python3
"""
Project Status Dashboard

Runs all test suites, reads game manifests, and opens an HTML status report
in the browser.

Usage:
    python3 get_status.py
"""

import json
import os
import subprocess
import sys
import tempfile
import time
import webbrowser
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
GAMES_DIR = PROJECT_ROOT / "cloud" / "app" / "games"
TEST_DIR = PROJECT_ROOT / "test"

# ── Test suites to run ─────────────────────────────────────────────────────
TEST_SUITES = [
    {
        "name": "Client Server (Corrupt A Vegan Simulation)",
        "cmd": [sys.executable, str(TEST_DIR / "run_simulation.py")],
        "env": {},
    },
    {
        "name": "Cloud Server (API & DRM)",
        "cmd": [sys.executable, str(TEST_DIR / "run_remote_server.py")],
        "env": {"SECRET_KEY": "test"},
    },
]


def load_game_manifests():
    """Load all game manifest.json files."""
    games = []
    if not GAMES_DIR.is_dir():
        return games
    for game_dir in sorted(GAMES_DIR.iterdir()):
        manifest_path = game_dir / "manifest.json"
        if manifest_path.is_file():
            with open(manifest_path) as f:
                games.append(json.load(f))
    return games


def run_test_suite(suite):
    """Run a test suite and return (name, passed, output, elapsed)."""
    env = {**os.environ, **suite["env"]}
    start = time.time()
    try:
        result = subprocess.run(
            suite["cmd"],
            capture_output=True,
            text=True,
            timeout=120,
            env=env,
            cwd=str(PROJECT_ROOT),
        )
        elapsed = time.time() - start
        output = result.stdout + result.stderr
        passed = result.returncode == 0
    except subprocess.TimeoutExpired:
        elapsed = time.time() - start
        output = "Test suite timed out after 120s"
        passed = False
    except Exception as e:
        elapsed = time.time() - start
        output = str(e)
        passed = False
    return suite["name"], passed, output, elapsed


def escape_html(text):
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def parse_test_lines(output):
    """Extract individual test results from output lines like '  ✅ [PASS] ...'."""
    results = []
    for line in output.splitlines():
        stripped = line.strip()
        if stripped.startswith("✅") or stripped.startswith("❌"):
            status = "PASS" if "✅" in stripped else "FAIL"
            # Remove the emoji and [PASS]/[FAIL] prefix
            text = stripped
            for prefix in ("✅", "❌"):
                text = text.replace(prefix, "")
            text = text.replace("[PASS]", "").replace("[FAIL]", "").strip()
            # Split on first colon for name vs notes
            if ": " in text:
                name, notes = text.split(": ", 1)
            else:
                name, notes = text, ""
            results.append({"name": name.strip(), "status": status, "notes": notes.strip()})
    return results


def generate_html(games, test_results):
    """Generate the HTML dashboard."""
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")

    # Game status summary
    total_games = len(games)
    complete = sum(1 for g in games if g.get("dev", {}).get("status") == "complete")
    playable = sum(1 for g in games if g.get("playable"))
    total_todos = sum(len(g.get("dev", {}).get("todo", [])) for g in games)

    # Test summary
    all_passed = all(t[1] for t in test_results)
    total_tests = 0
    total_test_pass = 0
    total_test_fail = 0
    for _, _, output, _ in test_results:
        parsed = parse_test_lines(output)
        for p in parsed:
            total_tests += 1
            if p["status"] == "PASS":
                total_test_pass += 1
            else:
                total_test_fail += 1

    # Build game cards
    game_cards = []
    for g in games:
        dev = g.get("dev", {})
        status = dev.get("status", "unknown")
        done_list = dev.get("done", [])
        todo_list = dev.get("todo", [])
        is_playable = g.get("playable", False)

        status_color = {
            "complete": "#2ecc71",
            "skeleton": "#e67e22",
            "wip": "#f1c40f",
        }.get(status, "#95a5a6")

        playable_badge = (
            '<span style="background:#2ecc71;color:#000;padding:2px 8px;border-radius:10px;font-size:12px;margin-left:8px;">Playable</span>'
            if is_playable
            else '<span style="background:#555;color:#aaa;padding:2px 8px;border-radius:10px;font-size:12px;margin-left:8px;">Not Playable</span>'
        )

        done_html = "".join(f"<li>{escape_html(d)}</li>" for d in done_list)
        todo_html = "".join(f"<li>{escape_html(t)}</li>" for t in todo_list)

        game_cards.append(f"""
        <div class="card">
          <div class="card-header">
            <div>
              <h3>{escape_html(g['title'])} {playable_badge}</h3>
              <span class="game-id">{escape_html(g['id'])} v{escape_html(g.get('version', '?'))}</span>
            </div>
            <span class="status-badge" style="background:{status_color};">{escape_html(status.upper())}</span>
          </div>
          <p class="description">{escape_html(g.get('description', ''))}</p>
          <div class="lists">
            <div class="list-section done-section">
              <h4>Done ({len(done_list)})</h4>
              <ul>{done_html if done_html else '<li class="empty">None</li>'}</ul>
            </div>
            <div class="list-section todo-section">
              <h4>TODO ({len(todo_list)})</h4>
              <ul>{todo_html if todo_html else '<li class="empty">None yet</li>'}</ul>
            </div>
          </div>
        </div>
        """)

    # Build test suite sections
    test_sections = []
    for name, passed, output, elapsed in test_results:
        parsed = parse_test_lines(output)
        suite_pass = sum(1 for p in parsed if p["status"] == "PASS")
        suite_fail = sum(1 for p in parsed if p["status"] == "FAIL")
        badge_color = "#2ecc71" if passed else "#e74c3c"
        badge_text = "PASSED" if passed else "FAILED"

        rows = ""
        for p in parsed:
            row_color = "#2ecc71" if p["status"] == "PASS" else "#e74c3c"
            icon = "&#x2714;" if p["status"] == "PASS" else "&#x2718;"
            rows += f"""
            <tr>
              <td style="color:{row_color};text-align:center;font-size:18px;">{icon}</td>
              <td>{escape_html(p['name'])}</td>
              <td class="notes">{escape_html(p['notes'])}</td>
            </tr>"""

        if not parsed:
            rows = f'<tr><td colspan="3" class="notes">No individual test results parsed. See raw output below.</td></tr>'

        test_sections.append(f"""
        <div class="card">
          <div class="card-header">
            <h3>{escape_html(name)}</h3>
            <div>
              <span style="color:#aaa;margin-right:12px;">{elapsed:.1f}s</span>
              <span class="status-badge" style="background:{badge_color};">{badge_text}</span>
            </div>
          </div>
          {f'<div class="test-summary">{suite_pass} passed, {suite_fail} failed</div>' if parsed else ''}
          <table class="test-table">{rows}</table>
          <details>
            <summary>Raw output</summary>
            <pre>{escape_html(output)}</pre>
          </details>
        </div>
        """)

    overview_color = "#2ecc71" if all_passed and total_test_fail == 0 else "#e74c3c"

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Party Game Platform — Status Dashboard</title>
<style>
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  body {{ background: #0a0a1a; color: #e0e0e0; font-family: 'Segoe UI', system-ui, sans-serif; padding: 30px; }}
  h1 {{ text-align: center; font-size: 32px; color: #fca311; margin-bottom: 6px; }}
  .subtitle {{ text-align: center; color: #888; margin-bottom: 30px; }}

  .overview {{ display: flex; gap: 20px; justify-content: center; flex-wrap: wrap; margin-bottom: 40px; }}
  .stat {{ background: #1a1a2e; border-radius: 12px; padding: 20px 30px; text-align: center; min-width: 140px; }}
  .stat .number {{ font-size: 36px; font-weight: 700; }}
  .stat .label {{ color: #888; font-size: 13px; margin-top: 4px; }}

  .section-title {{ font-size: 22px; color: #fca311; margin: 30px 0 16px; padding-left: 12px; border-left: 3px solid #e94560; }}

  .card {{ background: #16213e; border-radius: 12px; padding: 20px; margin-bottom: 16px; border: 1px solid #1a1a3e; }}
  .card-header {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; flex-wrap: wrap; gap: 8px; }}
  .card-header h3 {{ font-size: 18px; color: #e0e0e0; }}
  .game-id {{ color: #666; font-size: 12px; font-family: monospace; }}
  .description {{ color: #aaa; font-size: 14px; margin-bottom: 14px; }}

  .status-badge {{ padding: 4px 12px; border-radius: 12px; font-size: 12px; font-weight: 600; color: #000; }}

  .lists {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }}
  @media (max-width: 600px) {{ .lists {{ grid-template-columns: 1fr; }} }}
  .list-section h4 {{ font-size: 14px; margin-bottom: 6px; }}
  .done-section h4 {{ color: #2ecc71; }}
  .todo-section h4 {{ color: #e67e22; }}
  .list-section ul {{ list-style: none; padding: 0; }}
  .list-section li {{ padding: 4px 0; font-size: 13px; color: #ccc; border-bottom: 1px solid #1a1a3e; }}
  .list-section li::before {{ content: '\\2022'; margin-right: 8px; }}
  .list-section li.empty {{ color: #555; font-style: italic; }}
  .list-section li.empty::before {{ content: ''; }}

  .test-table {{ width: 100%; border-collapse: collapse; margin: 10px 0; }}
  .test-table td {{ padding: 6px 10px; border-bottom: 1px solid #1a1a3e; font-size: 13px; }}
  .test-table .notes {{ color: #888; }}
  .test-summary {{ color: #aaa; font-size: 13px; margin-bottom: 8px; }}

  details {{ margin-top: 10px; }}
  summary {{ cursor: pointer; color: #888; font-size: 13px; }}
  pre {{ background: #0d1117; padding: 12px; border-radius: 8px; font-size: 12px; overflow-x: auto; margin-top: 8px; color: #aaa; white-space: pre-wrap; word-break: break-word; max-height: 400px; overflow-y: auto; }}
</style>
</head>
<body>

<h1>Party Game Platform</h1>
<p class="subtitle">Status Dashboard &mdash; {timestamp}</p>

<div class="overview">
  <div class="stat"><div class="number" style="color:#fca311;">{total_games}</div><div class="label">Games</div></div>
  <div class="stat"><div class="number" style="color:#2ecc71;">{complete}</div><div class="label">Complete</div></div>
  <div class="stat"><div class="number" style="color:#3498db;">{playable}</div><div class="label">Playable</div></div>
  <div class="stat"><div class="number" style="color:#e67e22;">{total_todos}</div><div class="label">Open TODOs</div></div>
  <div class="stat"><div class="number" style="color:{overview_color};">{total_test_pass}/{total_tests}</div><div class="label">Tests Passing</div></div>
</div>

<h2 class="section-title">Games</h2>
{''.join(game_cards)}

<h2 class="section-title">Test Results</h2>
{''.join(test_sections)}

</body>
</html>"""
    return html


def main():
    print("=" * 60)
    print("  Party Game Platform — Status Dashboard")
    print("=" * 60)

    # Load game manifests
    print("\nLoading game manifests...")
    games = load_game_manifests()
    print(f"  Found {len(games)} games")

    # Run test suites
    test_results = []
    for suite in TEST_SUITES:
        print(f"\nRunning: {suite['name']}...")
        result = run_test_suite(suite)
        name, passed, output, elapsed = result
        icon = "✅" if passed else "❌"
        print(f"  {icon} {name} — {'PASSED' if passed else 'FAILED'} ({elapsed:.1f}s)")
        test_results.append(result)

    # Generate HTML
    print("\nGenerating dashboard...")
    html = generate_html(games, test_results)

    output_path = PROJECT_ROOT / "test" / "status.html"
    output_path.write_text(html)
    print(f"  Written to {output_path}")

    # Open in browser
    webbrowser.open(f"file://{output_path}")
    print("  Opened in browser")


if __name__ == "__main__":
    main()
