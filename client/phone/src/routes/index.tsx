import { createSignal, onMount } from "solid-js";
import { useNavigate, useSearchParams } from "@solidjs/router";

const JOIN_ENDPOINTS: Record<string, string> = {
  corrupt_a_vegan: "/corrupt/join",
  hungry_mcgobbleface: "/hungry/join",
};

function getJoinPath(): string {
  const gameType = localStorage.getItem("game_type") || "";
  return JOIN_ENDPOINTS[gameType] || "/corrupt/join";
}

async function joinGame(gameCode: string, host: string): Promise<{ player_id: string; token: string } | { error: string }> {
  const res = await fetch(`http://${host}:8001${getJoinPath()}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ code: gameCode }),
  });

  if (!res.ok) {
    const data = await res.json().catch(() => ({ detail: "Failed to join" }));
    return { error: data.detail || "Failed to join game" };
  }

  return res.json();
}

async function fetchActiveGame(host: string): Promise<{ game_id: string | null; title?: string } | null> {
  try {
    const res = await fetch(`http://${host}:8001/active-game`);
    if (res.ok) return res.json();
  } catch {}
  return null;
}

export default function Landing() {
  const [code, setCode] = createSignal("");
  const [error, setError] = createSignal("");
  const [joining, setJoining] = createSignal(false);
  const [gameTitle, setGameTitle] = createSignal("Party Game");
  const navigate = useNavigate();
  const [params] = useSearchParams();

  onMount(async () => {
    const host = window.location.hostname || "localhost";

    // Fetch the active game title
    const active = await fetchActiveGame(host);
    if (active && active.title) {
      setGameTitle(active.title);
      localStorage.setItem("game_type", active.game_id || "");
      localStorage.setItem("game_title", active.title);
    }

    // Auto-join support for visual tests: /?auto_join=CODE
    const autoCode = params.auto_join;
    if (autoCode && /^[A-Z0-9]{4}$/.test(autoCode)) {
      setJoining(true);
      const result = await joinGame(autoCode, host);
      if ("error" in result) {
        setError(result.error);
        setJoining(false);
      } else {
        localStorage.setItem("game_token", result.token);
        localStorage.setItem("game_player_id", result.player_id);
        localStorage.setItem("game_code", autoCode);
        localStorage.setItem("auto_joined", "1");
        navigate("/game");
      }
    }
  });

  const handleJoin = async () => {
    if (!/^[A-Z0-9]{4}$/.test(code())) {
      setError("Please enter a valid 4-character game code");
      return;
    }
    setError("");
    setJoining(true);

    try {
      const host = window.location.hostname || "localhost";

      // Re-fetch active game in case it changed
      const active = await fetchActiveGame(host);
      if (active && active.title) {
        setGameTitle(active.title);
        localStorage.setItem("game_type", active.game_id || "");
        localStorage.setItem("game_title", active.title);
      }

      const result = await joinGame(code(), host);
      if ("error" in result) {
        setError(result.error);
        setJoining(false);
        return;
      }

      localStorage.setItem("game_token", result.token);
      localStorage.setItem("game_player_id", result.player_id);
      localStorage.setItem("game_code", code());
      navigate("/game");
    } catch (e) {
      setError("Could not connect to server");
      setJoining(false);
    }
  };

  return (
    <main
      style={{
        display: "flex",
        "flex-direction": "column",
        "align-items": "center",
        "justify-content": "center",
        height: "100svh",
        "text-align": "center",
        padding: "1rem",
        background: "linear-gradient(135deg, #1a1a2e, #16213e)",
        color: "#fff",
      }}
    >
      <h1 style={{ "font-size": "2rem", "margin-bottom": "0.5rem" }}>
        {gameTitle()}
      </h1>
      <p style={{ opacity: 0.7, "margin-bottom": "1.5rem" }}>
        Enter your game code to join:
      </p>
      <input
        type="text"
        maxlength="4"
        placeholder="AB3D"
        value={code()}
        onInput={(e) => {
          const val = e.currentTarget.value.toUpperCase().replace(/[^A-Z0-9]/g, "").slice(0, 4);
          setCode(val);
          setError("");
        }}
        onKeyDown={(e) => { if (e.key === "Enter") handleJoin(); }}
        style={{
          padding: "0.75rem",
          "font-size": "2rem",
          "text-align": "center",
          width: "12rem",
          "border-radius": "12px",
          border: "2px solid rgba(255,255,255,0.3)",
          background: "rgba(255,255,255,0.1)",
          color: "#fff",
          "letter-spacing": "0.5rem",
          outline: "none",
        }}
      />
      {error() && (
        <p style={{ color: "#ff6b6b", "margin-top": "0.5rem", "font-size": "0.9rem" }}>
          {error()}
        </p>
      )}
      <button
        onClick={handleJoin}
        disabled={joining()}
        style={{
          "margin-top": "1.5rem",
          padding: "0.75rem 2rem",
          "font-size": "1.2rem",
          cursor: joining() ? "default" : "pointer",
          background: "linear-gradient(45deg, #ffcc00, #ff6600)",
          border: "none",
          "border-radius": "12px",
          color: "#000",
          "font-weight": "bold",
          opacity: joining() ? 0.6 : 1,
        }}
      >
        {joining() ? "Joining..." : "Join Game"}
      </button>
    </main>
  );
}
