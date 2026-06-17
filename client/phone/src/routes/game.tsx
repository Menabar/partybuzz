import { createSignal, onMount, onCleanup, Show, For } from "solid-js";
import { useNavigate } from "@solidjs/router";

type GameState = "connecting" | "lobby" | "role" | "voting" | "voted" | "result" | "end" | "playing";

const WS_ENDPOINTS: Record<string, string> = {
  corrupt_a_vegan: "/corrupt/ws",
  hungry_mcgobbleface: "/hungry/ws",
};

const EMOJIS = ["🐱", "🐶", "🦊", "🐸", "🐵", "🐼", "🦁", "🐮", "🐷", "🐔", "🐙", "🦄"];
const COLORS = ["#ff6b6b", "#ffcc00", "#4cff4c", "#4cabff", "#cc66ff", "#ff9f43", "#00d2d3", "#ff6bcb"];

interface RoleData {
  role_key: string;
  name: string;
  title: string;
  description: string;
  private_action: string;
}

interface VoteTarget {
  id: string;
  name: string;
}

interface VoteResult {
  eliminated: string;
  role: string;
}

interface GameEnd {
  winner: string;
  players: Array<{ name: string; role_name: string; role_key: string; alive: boolean }>;
}

export default function Game() {
  const navigate = useNavigate();

  // Read auth and game info from localStorage (set by index.tsx)
  const token = localStorage.getItem("game_token") || "";
  const pid = localStorage.getItem("game_player_id") || "";
  const code = localStorage.getItem("game_code") || "";
  const gameTitle = localStorage.getItem("game_title") || "Party Game";

  const [state, setState] = createSignal<GameState>("connecting");
  const [role, setRole] = createSignal<RoleData | null>(null);
  const [targets, setTargets] = createSignal<VoteTarget[]>([]);
  const [round, setRound] = createSignal(1);
  const [result, setResult] = createSignal<VoteResult | null>(null);
  const [endData, setEndData] = createSignal<GameEnd | null>(null);
  const [error, setError] = createSignal("");

  // Hungry McGobbleface state
  const [myRole, setMyRole] = createSignal("");
  const [score, setScore] = createSignal(0);
  const [powered, setPowered] = createSignal(false);
  const [timeLeft, setTimeLeft] = createSignal(0);
  const [isAlive, setIsAlive] = createSignal(true);
  const gameType = localStorage.getItem("game_type") || "corrupt_a_vegan";

  // Lobby customization state
  const [lobbyName, setLobbyName] = createSignal("");
  const [lobbyEmoji, setLobbyEmoji] = createSignal(EMOJIS[0]);
  const [lobbyColor, setLobbyColor] = createSignal(COLORS[0]);
  const [identitySent, setIdentitySent] = createSignal(false);

  let ws: WebSocket | null = null;

  const sendIdentity = () => {
    if (!ws || ws.readyState !== WebSocket.OPEN) return;
    const msg: Record<string, unknown> = { type: "set_name" };
    const name = lobbyName().trim();
    if (name) msg.name = name;
    msg.avatar = { emoji: lobbyEmoji(), color: lobbyColor() };
    console.log(`[phone ${pid}] Sending identity:`, msg);
    ws.send(JSON.stringify(msg));
    setIdentitySent(true);
  };

  onMount(() => {
    if (!token) {
      console.log("[phone] No token in localStorage, redirecting to /");
      navigate("/");
      return;
    }

    const host = window.location.hostname || "localhost";
    const gameType = localStorage.getItem("game_type") || "corrupt_a_vegan";
    const wsPath = WS_ENDPOINTS[gameType] || "/corrupt/ws";
    const url = `ws://${host}:8001${wsPath}?token=${token}`;
    console.log(`[phone] Connecting: ${url}`);
    ws = new WebSocket(url);

    ws.onopen = () => {
      console.log(`[phone] Connected as ${pid}`);
      setState("lobby");

      // Auto-send identity for auto-joined players (visual tests)
      const autoJoined = localStorage.getItem("auto_joined");
      if (autoJoined === "1") {
        localStorage.removeItem("auto_joined");
        sendIdentity();
      }
    };

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        console.log(`[phone ${pid}] Received:`, data.type, data);

        switch (data.type) {
          case "role":
            if (data.role_key) {
              // Corrupt A Vegan role
              console.log(`[phone ${pid}] Role assigned: ${data.name} (${data.role_key})`);
              setRole(data);
            } else if (data.role) {
              // Hungry McGobbleface role (pacman/ghost)
              console.log(`[phone ${pid}] Role assigned: ${data.role}`);
              setMyRole(data.role);
            }
            setState("role");
            break;

          case "phase":
            if (data.phase === "VOTING") {
              console.log(`[phone ${pid}] Voting round ${data.round}, ${(data.targets || []).length} targets`);
              setTargets(data.targets || []);
              setRound(data.round || 1);
              setState("voting");
            } else if (data.phase === "PLAYING") {
              console.log(`[phone ${pid}] Game is playing`);
              setState("playing");
            }
            break;

          case "score_update":
            setScore(data.score || 0);
            setPowered(data.powered || false);
            setTimeLeft(data.time_left || 0);
            setIsAlive(data.alive !== false);
            break;

          case "caught":
            console.log(`[phone ${pid}] Caught!`);
            setIsAlive(false);
            break;

          case "round_end":
            console.log(`[phone ${pid}] Round end: ${data.winner} win`);
            setEndData(data);
            setState("end");
            break;

          case "vote_result":
            console.log(`[phone ${pid}] Result: ${data.eliminated} eliminated (was ${data.role})`);
            setResult({ eliminated: data.eliminated, role: data.role });
            setState("result");
            break;

          case "game_end":
            console.log(`[phone ${pid}] Game end: ${data.winner} win!`);
            setEndData(data);
            setState("end");
            break;

          case "error":
            console.log(`[phone ${pid}] Error: ${data.message}`);
            setError(data.message);
            break;
        }
      } catch (err) {
        console.error(`[phone ${pid}] Parse error:`, err);
      }
    };

    ws.onclose = () => {
      console.log(`[phone ${pid}] WebSocket closed`);
    };

    ws.onerror = (err) => {
      console.error(`[phone ${pid}] WebSocket error:`, err);
    };
  });

  onCleanup(() => {
    if (ws) ws.close();
  });

  const sendVote = (targetId: string) => {
    if (ws && ws.readyState === WebSocket.OPEN) {
      console.log(`[phone ${pid}] Voting for ${targetId}`);
      ws.send(JSON.stringify({ type: "vote", target_id: targetId }));
      setState("voted");
    } else {
      console.log(`[phone ${pid}] Cannot vote, WebSocket not open`);
    }
  };

  const sendDirection = (dir: string) => {
    if (ws && ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify({ type: "direction", dir }));
    }
  };

  const goBack = () => {
    if (ws) ws.close();
    localStorage.removeItem("game_token");
    localStorage.removeItem("game_player_id");
    localStorage.removeItem("game_code");
    navigate("/");
  };

  // Shared styles
  const pageStyle = {
    display: "flex",
    "flex-direction": "column",
    "align-items": "center",
    "justify-content": "center",
    "min-height": "100svh",
    "text-align": "center",
    padding: "1.5rem",
    background: "linear-gradient(135deg, #1a1a2e, #16213e)",
    color: "#fff",
  };

  const cardStyle = {
    background: "rgba(255,255,255,0.08)",
    border: "2px solid rgba(255,255,255,0.2)",
    "border-radius": "20px",
    padding: "2rem",
    "max-width": "340px",
    width: "100%",
  };

  const btnStyle = {
    width: "100%",
    padding: "1rem",
    "margin-bottom": "0.75rem",
    "font-size": "1.2rem",
    "font-weight": "bold",
    border: "none",
    "border-radius": "12px",
    cursor: "pointer",
    background: "linear-gradient(45deg, #ffcc00, #ff6600)",
    color: "#000",
  };

  const roleBannerStyle = {
    background: "rgba(255,204,0,0.08)",
    border: "1px solid rgba(255,204,0,0.25)",
    "border-radius": "12px",
    padding: "0.75rem 1rem",
    "max-width": "340px",
    width: "100%",
    "margin-bottom": "1rem",
    "text-align": "left" as const,
  };

  // Compact role banner shown during voting/voted/result states
  const RoleBanner = () => (
    <Show when={role()}>
      <div style={roleBannerStyle}>
        <div style={{ display: "flex", "justify-content": "space-between", "align-items": "center", "margin-bottom": "0.25rem" }}>
          <span style={{ "font-size": "0.7rem", "text-transform": "uppercase", "letter-spacing": "1px", opacity: 0.5 }}>
            Your Role
          </span>
          <span style={{ "font-size": "1rem", "font-weight": "bold", color: "#ffcc00" }}>
            {role()!.title}
          </span>
        </div>
        <p style={{ "font-size": "0.8rem", opacity: 0.7, "margin-bottom": "0.25rem" }}>
          {role()!.name} — {role()!.description}
        </p>
        <Show when={role()!.private_action}>
          <p style={{ "font-size": "0.75rem", color: "rgba(255,204,0,0.8)" }}>
            Ability: {role()!.private_action}
          </p>
        </Show>
      </div>
    </Show>
  );

  const backBtnStyle = {
    position: "absolute" as const,
    top: "1rem",
    left: "1rem",
    padding: "0.4rem 0.8rem",
    "font-size": "0.9rem",
    background: "rgba(255,255,255,0.1)",
    border: "1px solid rgba(255,255,255,0.3)",
    "border-radius": "8px",
    color: "#fff",
    cursor: "pointer",
  };

  return (
    <main style={{ ...pageStyle, position: "relative" as const }}>
      <button style={backBtnStyle} onClick={goBack}>Back</button>

      {/* Connecting */}
      <Show when={state() === "connecting"}>
        <p style={{ opacity: 0.7 }}>Connecting...</p>
      </Show>

      {/* Lobby — name + avatar customization */}
      <Show when={state() === "lobby"}>
        <div style={cardStyle}>
          <p style={{ "font-size": "0.8rem", opacity: 0.5, "text-transform": "uppercase", "letter-spacing": "1px", "margin-bottom": "0.25rem" }}>
            {gameTitle}
          </p>
          <h2 style={{ "margin-bottom": "1rem" }}>Joined!</h2>

          {/* Avatar preview */}
          <div style={{
            width: "72px",
            height: "72px",
            "border-radius": "50%",
            background: lobbyColor(),
            display: "flex",
            "align-items": "center",
            "justify-content": "center",
            "font-size": "2.2rem",
            border: "3px solid rgba(255,255,255,0.4)",
            margin: "0 auto 0.75rem",
            transition: "background 0.2s",
          }}>
            {lobbyEmoji()}
          </div>

          {/* Name input */}
          <input
            type="text"
            maxlength="20"
            placeholder="Your name"
            value={lobbyName()}
            onInput={(e) => { setLobbyName(e.currentTarget.value); setIdentitySent(false); }}
            style={{
              padding: "0.6rem",
              "font-size": "1.1rem",
              "text-align": "center",
              width: "100%",
              "border-radius": "10px",
              border: "2px solid rgba(255,255,255,0.3)",
              background: "rgba(255,255,255,0.1)",
              color: "#fff",
              outline: "none",
              "margin-bottom": "0.75rem",
            }}
          />

          {/* Emoji picker */}
          <div style={{
            display: "flex",
            "flex-wrap": "wrap",
            "justify-content": "center",
            gap: "5px",
            "margin-bottom": "0.5rem",
          }}>
            <For each={EMOJIS}>
              {(e) => (
                <button
                  onClick={() => { setLobbyEmoji(e); setIdentitySent(false); }}
                  style={{
                    width: "36px",
                    height: "36px",
                    "font-size": "1.2rem",
                    "border-radius": "8px",
                    border: e === lobbyEmoji() ? "2px solid #fff" : "2px solid transparent",
                    background: e === lobbyEmoji() ? "rgba(255,255,255,0.2)" : "rgba(255,255,255,0.05)",
                    cursor: "pointer",
                  }}
                >
                  {e}
                </button>
              )}
            </For>
          </div>

          {/* Color picker */}
          <div style={{
            display: "flex",
            gap: "6px",
            "justify-content": "center",
            "margin-bottom": "1rem",
          }}>
            <For each={COLORS}>
              {(c) => (
                <button
                  onClick={() => { setLobbyColor(c); setIdentitySent(false); }}
                  style={{
                    width: "28px",
                    height: "28px",
                    "border-radius": "50%",
                    background: c,
                    border: c === lobbyColor() ? "3px solid #fff" : "3px solid transparent",
                    cursor: "pointer",
                    outline: c === lobbyColor() ? "2px solid rgba(255,255,255,0.4)" : "none",
                    "outline-offset": "2px",
                  }}
                />
              )}
            </For>
          </div>

          {/* Save button */}
          <button
            onClick={sendIdentity}
            style={{
              ...btnStyle,
              "margin-bottom": "0.5rem",
              opacity: identitySent() ? 0.5 : 1,
            }}
          >
            {identitySent() ? "Saved!" : "Save"}
          </button>

          <p style={{ opacity: 0.5, "font-size": "0.8rem" }}>
            Waiting for host to start...
          </p>
        </div>
      </Show>

      {/* Role reveal — Corrupt A Vegan */}
      <Show when={state() === "role" && role()}>
        <div style={cardStyle}>
          <p style={{ "font-size": "0.9rem", opacity: 0.5, "margin-bottom": "0.5rem", "text-transform": "uppercase", "letter-spacing": "2px" }}>
            Your Role
          </p>
          <h1 style={{ "font-size": "1.8rem", "margin-bottom": "0.25rem", color: "#ffcc00" }}>
            {role()!.title}
          </h1>
          <h2 style={{ "font-size": "1.2rem", opacity: 0.8, "margin-bottom": "1rem" }}>
            {role()!.name}
          </h2>
          <p style={{ "font-style": "italic", opacity: 0.7, "margin-bottom": "1.5rem" }}>
            "{role()!.description}"
          </p>
          <Show when={role()!.private_action}>
            <div style={{
              background: "rgba(255,204,0,0.1)",
              border: "1px solid rgba(255,204,0,0.3)",
              "border-radius": "12px",
              padding: "1rem",
            }}>
              <p style={{ "font-size": "0.8rem", "text-transform": "uppercase", "letter-spacing": "1px", opacity: 0.6, "margin-bottom": "0.5rem" }}>
                Secret Ability
              </p>
              <p style={{ "font-size": "0.95rem" }}>{role()!.private_action}</p>
            </div>
          </Show>
        </div>
      </Show>

      {/* Role reveal — Hungry McGobbleface */}
      <Show when={state() === "role" && !role() && myRole()}>
        <div style={cardStyle}>
          <p style={{ "font-size": "0.9rem", opacity: 0.5, "margin-bottom": "0.5rem", "text-transform": "uppercase", "letter-spacing": "2px" }}>
            You are a
          </p>
          <h1 style={{
            "font-size": "2.5rem",
            "margin-bottom": "0.5rem",
            color: myRole() === "pacman" ? "#ffcc00" : "#cc66ff",
          }}>
            {myRole() === "pacman" ? "Pacman" : "Ghost"}
          </h1>
          <p style={{ opacity: 0.7 }}>
            {myRole() === "pacman" ? "Eat all the dots to win!" : "Catch all the pacmen!"}
          </p>
        </div>
      </Show>

      {/* Playing — D-pad controls (Hungry McGobbleface) */}
      <Show when={state() === "playing"}>
        <div style={cardStyle}>
          <div style={{ display: "flex", "justify-content": "space-between", "align-items": "center", "margin-bottom": "0.75rem" }}>
            <span style={{
              "font-size": "1rem",
              "font-weight": "bold",
              color: myRole() === "pacman" ? "#ffcc00" : "#cc66ff",
            }}>
              {myRole() === "pacman" ? "Pacman" : "Ghost"}
            </span>
            <span style={{ "font-size": "0.9rem", opacity: 0.7 }}>
              {Math.ceil(timeLeft())}s
            </span>
          </div>

          <Show when={powered()}>
            <p style={{ color: "#ffcc00", "font-weight": "bold", "margin-bottom": "0.5rem", "font-size": "0.9rem" }}>
              POWERED UP!
            </p>
          </Show>

          <Show when={!isAlive()}>
            <p style={{ color: "#ff6b6b", "font-weight": "bold", "margin-bottom": "0.5rem" }}>
              Caught!
            </p>
          </Show>

          <p style={{ "font-size": "1.5rem", "font-weight": "bold", "margin-bottom": "1rem" }}>
            Score: {score()}
          </p>

          {/* D-pad */}
          <div style={{ display: "grid", "grid-template-columns": "1fr 1fr 1fr", gap: "8px", "max-width": "240px", margin: "0 auto" }}>
            <div />
            <button style={{ ...btnStyle, padding: "1.2rem", "font-size": "1.5rem", "margin-bottom": "0" }} onClick={() => sendDirection("up")}>
              ^
            </button>
            <div />
            <button style={{ ...btnStyle, padding: "1.2rem", "font-size": "1.5rem", "margin-bottom": "0" }} onClick={() => sendDirection("left")}>
              &lt;
            </button>
            <div />
            <button style={{ ...btnStyle, padding: "1.2rem", "font-size": "1.5rem", "margin-bottom": "0" }} onClick={() => sendDirection("right")}>
              &gt;
            </button>
            <div />
            <button style={{ ...btnStyle, padding: "1.2rem", "font-size": "1.5rem", "margin-bottom": "0" }} onClick={() => sendDirection("down")}>
              v
            </button>
            <div />
          </div>
        </div>
      </Show>

      {/* Voting */}
      <Show when={state() === "voting"}>
        <RoleBanner />
        <div style={{ ...cardStyle, padding: "1.5rem" }}>
          <h2 style={{ "margin-bottom": "0.25rem" }}>Round {round()}</h2>
          <p style={{ opacity: 0.6, "margin-bottom": "1.5rem" }}>Vote to eliminate:</p>

          {error() && (
            <p style={{ color: "#ff6b6b", "margin-bottom": "0.75rem", "font-size": "0.9rem" }}>
              {error()}
            </p>
          )}

          <For each={targets()}>
            {(target) => (
              <button
                style={btnStyle}
                onClick={() => sendVote(target.id)}
              >
                {target.name}
              </button>
            )}
          </For>
        </div>
      </Show>

      {/* Voted - waiting */}
      <Show when={state() === "voted"}>
        <RoleBanner />
        <div style={cardStyle}>
          <h2 style={{ "margin-bottom": "0.5rem" }}>Vote Cast!</h2>
          <p style={{ opacity: 0.7 }}>Waiting for other players...</p>
        </div>
      </Show>

      {/* Vote result */}
      <Show when={state() === "result" && result()}>
        <RoleBanner />
        <div style={cardStyle}>
          <h2 style={{ "margin-bottom": "1rem", color: "#ff6b6b" }}>Eliminated!</h2>
          <p style={{ "font-size": "1.5rem", "font-weight": "bold", "margin-bottom": "0.5rem" }}>
            {result()!.eliminated}
          </p>
          <p style={{ opacity: 0.7 }}>
            was the <strong>{result()!.role}</strong>
          </p>
        </div>
      </Show>

      {/* Game end */}
      <Show when={state() === "end" && endData()}>
        <Show when={role()}>
          <RoleBanner />
        </Show>
        <div style={{ ...cardStyle, "max-width": "380px" }}>
          <h1 style={{
            "font-size": "1.8rem",
            "margin-bottom": "1rem",
            color: endData()!.winner === "omnivores" || endData()!.winner === "ghosts" ? "#ff6b6b" : "#4cff4c",
          }}>
            {endData()!.winner === "omnivores" ? "Omnivores Win!"
              : endData()!.winner === "townspeople" ? "Townspeople Win!"
              : endData()!.winner === "pacmen" ? "Pacmen Win!"
              : endData()!.winner === "ghosts" ? "Ghosts Win!"
              : `${endData()!.winner} Win!`}
          </h1>

          <For each={endData()!.players}>
            {(p) => (
              <div style={{
                display: "flex",
                "justify-content": "space-between",
                padding: "0.5rem 0",
                "border-bottom": "1px solid rgba(255,255,255,0.1)",
                opacity: p.alive ? 1 : 0.5,
              }}>
                <span>{p.name}{p.alive ? "" : " (dead)"}</span>
                <span style={{
                  color: p.role_key === "OMNIVORE" || (p as any).role === "ghost" ? "#ff6b6b" : "#4cff4c",
                  "font-weight": "bold",
                }}>
                  {p.role_name || (p as any).role || ""}
                  {(p as any).score !== undefined ? ` (${(p as any).score})` : ""}
                </span>
              </div>
            )}
          </For>
        </div>
      </Show>
    </main>
  );
}
