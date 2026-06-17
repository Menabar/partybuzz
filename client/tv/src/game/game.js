// Game screen display logic
// Called by websocket.js message handlers via window globals
console.log("[game] game.js loaded");

function escapeHtml(str) {
    const div = document.createElement("div");
    div.textContent = str;
    return div.innerHTML;
}

function createAvatarEl(avatar) {
    if (!avatar) return null;
    const span = document.createElement("span");
    span.className = "player-avatar";
    span.style.background = avatar.color || '#ffcc00';
    span.textContent = avatar.emoji || '🐱';
    return span;
}

function updatePlayerList(players) {
    console.log(`[game] updatePlayerList: ${players.length} players`);
    const list = document.getElementById("playerList");
    if (!list) return;

    list.innerHTML = "";
    players.forEach(p => {
        const li = document.createElement("li");
        li.className = p.alive ? "alive" : "eliminated";

        const avatarEl = createAvatarEl(p.avatar);
        if (avatarEl) li.appendChild(avatarEl);

        const nameSpan = document.createElement("span");
        nameSpan.className = "player-name-text";
        nameSpan.textContent = p.name;
        li.appendChild(nameSpan);

        // Show role if revealed (game end)
        if (p.role_name) {
            const roleSpan = document.createElement("span");
            roleSpan.className = "role-reveal";
            roleSpan.textContent = p.role_name;
            li.appendChild(roleSpan);
        }

        list.appendChild(li);
    });
}

function showLobby(players, opts) {
    console.log(`[game] showLobby: ${players.length} players`, opts);

    // Show game title if provided
    const titleEl = document.getElementById("gameTitle");
    if (titleEl && opts && opts.gameTitle) {
        titleEl.textContent = opts.gameTitle;
    }

    // Show game code in subtitle area
    const codeText = (opts && opts.gameCode) ? `Game Code: ${opts.gameCode}` : "";

    updatePlayerList(players);

    const startBtn = document.getElementById("startGameBtn");

    if (opts && opts.playable === false) {
        document.getElementById("phaseTitle").textContent = "Coming Soon!";
        document.getElementById("phaseSubtitle").textContent = codeText;
        document.getElementById("phaseDetail").textContent = "This game is not yet available.";
        if (startBtn) startBtn.style.display = "none";
        return;
    }

    document.getElementById("phaseTitle").textContent = "Waiting for players...";
    document.getElementById("phaseSubtitle").textContent = codeText
        ? `${codeText} \u2022 ${players.length} player${players.length !== 1 ? "s" : ""} joined`
        : `${players.length} player${players.length !== 1 ? "s" : ""} joined`;
    document.getElementById("phaseDetail").textContent = "";

    // Show start button
    if (startBtn) {
        startBtn.style.display = players.length > 0 ? "block" : "block";
        startBtn.onclick = () => {
            console.log("[game] Start Game clicked");
            window.sendMessage({ type: "start_game" });
            startBtn.style.display = "none";
        };
    }
}

function showRoleReveal(players) {
    console.log(`[game] showRoleReveal: ${players.length} players`);
    updatePlayerList(players);
    const startBtn = document.getElementById("startGameBtn");
    if (startBtn) startBtn.style.display = "none";
    document.getElementById("phaseTitle").textContent = "Roles Assigned!";
    document.getElementById("phaseSubtitle").textContent = "Check your phones...";
    document.getElementById("phaseDetail").textContent = "";
}

function showVoting(data) {
    console.log(`[game] showVoting: round ${data.round}`);
    updatePlayerList(data.players);
    document.getElementById("phaseTitle").textContent = `Round ${data.round} - Vote!`;
    document.getElementById("phaseSubtitle").textContent = "Players are voting...";
    document.getElementById("phaseDetail").textContent = "";
}

function showVoteResult(data) {
    console.log(`[game] showVoteResult: ${data.eliminated} eliminated (was ${data.role})`);
    updatePlayerList(data.players);
    document.getElementById("phaseTitle").textContent = "Eliminated!";
    document.getElementById("phaseSubtitle").textContent = "";

    const detail = document.getElementById("phaseDetail");
    detail.innerHTML = "";

    const card = document.createElement("div");
    card.className = "elimination-card fade-in";

    if (data.avatar) {
        const avatarDiv = document.createElement("div");
        avatarDiv.className = "elimination-avatar";
        avatarDiv.style.background = data.avatar.color || '#ffcc00';
        avatarDiv.textContent = data.avatar.emoji || '🐱';
        card.appendChild(avatarDiv);
    }

    const nameDiv = document.createElement("div");
    nameDiv.className = "name";
    nameDiv.textContent = data.eliminated;
    card.appendChild(nameDiv);

    const roleDiv = document.createElement("div");
    roleDiv.className = "role";
    roleDiv.textContent = `was the ${data.role}`;
    card.appendChild(roleDiv);

    detail.appendChild(card);
}

function hideGamePanels() {
    const playersPanel = document.querySelector(".players-panel");
    if (playersPanel) playersPanel.style.display = "none";
    const phaseDisplay = document.getElementById("phaseDisplay");
    if (phaseDisplay) phaseDisplay.style.display = "none";
    const startBtn = document.getElementById("startGameBtn");
    if (startBtn) startBtn.style.display = "none";
    const titleEl = document.getElementById("gameTitle");
    if (titleEl) titleEl.style.display = "none";
}

function showGameState(data) {
    if (data.arena) {
        showBattleArena(data);
    } else if (data.grid) {
        showHungryGrid(data);
    } else if (data.bomb_holder_id !== undefined) {
        showHotPotatoState(data);
    }
}

function showHungryGrid(data) {
    hideGamePanels();

    let gridContainer = document.getElementById("hungryGrid");
    if (!gridContainer) {
        gridContainer = document.createElement("div");
        gridContainer.id = "hungryGrid";
        gridContainer.className = "hungry-grid-container";
        document.querySelector(".center-panel").appendChild(gridContainer);
    }

    const grid = data.grid;
    const players = data.players || [];

    // Build player position lookup
    const playerMap = {};
    players.forEach(p => {
        const key = `${p.x},${p.y}`;
        if (!playerMap[key]) playerMap[key] = [];
        playerMap[key].push(p);
    });

    // Render grid — grid data is server-controlled (tile numbers), not user input
    let html = '<div class="hungry-grid">';
    for (let y = 0; y < grid.length; y++) {
        for (let x = 0; x < grid[y].length; x++) {
            const tile = grid[y][x];
            const key = `${x},${y}`;
            const playersHere = playerMap[key] || [];
            let cls = "hungry-cell";
            if (tile === 1) cls += " wall";
            else if (tile === 2) cls += " dot";
            else if (tile === 3) cls += " power";

            let content = "";
            if (playersHere.length > 0) {
                const p = playersHere[0];
                const emoji = escapeHtml((p.avatar && p.avatar.emoji) || (p.role === "pacman" ? "🟡" : "👻"));
                const color = escapeHtml((p.avatar && p.avatar.color) || (p.role === "pacman" ? "#ffcc00" : "#cc66ff"));
                const poweredCls = p.powered ? " powered-player" : "";
                const deadCls = p.alive === false ? " dead-player" : "";
                content = `<span class="hungry-player${poweredCls}${deadCls}" style="background:${color}">${emoji}</span>`;
                cls += " has-player";
            }

            html += `<div class="${cls}">${content}</div>`;
        }
    }
    html += '</div>';

    // Scoreboard — escape player names
    html += '<div class="hungry-scoreboard">';
    html += `<span class="hungry-timer">${Math.ceil(data.time_left || 0)}s</span>`;
    html += `<span class="hungry-dots">${escapeHtml(String(data.dots_remaining))}/${escapeHtml(String(data.total_dots))} dots</span>`;
    players.forEach(p => {
        const roleIcon = p.role === "pacman" ? "🟡" : "👻";
        const status = p.alive === false ? " (dead)" : "";
        const poweredMark = p.powered ? " ⚡" : "";
        html += `<span class="hungry-score-item">${roleIcon} ${escapeHtml(p.name)}: ${escapeHtml(String(p.score))}${poweredMark}${status}</span>`;
    });
    html += '</div>';

    gridContainer.innerHTML = html;
}

function showHotPotatoReady(data) {
    hideGamePanels();

    let container = document.getElementById("hotPotatoCircle");
    if (!container) {
        container = document.createElement("div");
        container.id = "hotPotatoCircle";
        container.className = "hot-potato-container";
        document.querySelector(".center-panel").appendChild(container);
    }

    const players = data.players || [];
    const bombHolderId = data.bomb_holder_id;

    let html = '<div class="potato-ready-banner fade-in">';
    html += `<div class="potato-ready-title">Round ${data.round}</div>`;
    html += '<div class="potato-ready-subtitle">Get Ready!</div>';
    html += '</div>';

    html += '<div class="potato-circle-ring">';
    const aliveCount = players.filter(p => p.alive).length;
    players.forEach((p, idx) => {
        const angle = (360 / aliveCount) * players.filter(pp => pp.alive).indexOf(p);
        if (!p.alive) return;
        const hasBomb = p.id === bombHolderId;
        const emoji = escapeHtml((p.avatar && p.avatar.emoji) || "👤");
        const color = escapeHtml((p.avatar && p.avatar.color) || "#ffcc00");
        const bombClass = hasBomb ? " has-bomb" : "";
        html += `<div class="potato-player${bombClass}" style="--angle: ${angle}deg;">`;
        html += `<div class="potato-avatar" style="background:${color}">${emoji}</div>`;
        html += `<div class="potato-name">${escapeHtml(p.name)}</div>`;
        if (hasBomb) html += '<div class="potato-bomb-icon">💣</div>';
        html += '</div>';
    });
    html += '</div>';

    container.innerHTML = html;
}

function showHotPotatoState(data) {
    hideGamePanels();

    let container = document.getElementById("hotPotatoCircle");
    if (!container) {
        container = document.createElement("div");
        container.id = "hotPotatoCircle";
        container.className = "hot-potato-container";
        document.querySelector(".center-panel").appendChild(container);
    }

    const players = data.players || [];
    const bombHolderId = data.bomb_holder_id;
    const timeLeft = Math.ceil(data.time_left || 0);
    const alivePlayers = players.filter(p => p.alive);

    // Timer with color coding
    let timerClass = "potato-timer";
    if (timeLeft <= 3) timerClass += " danger";
    else if (timeLeft <= 7) timerClass += " warning";

    let html = `<div class="${timerClass}">${timeLeft}s</div>`;

    // Circle of players
    html += '<div class="potato-circle-ring">';
    alivePlayers.forEach((p, idx) => {
        const angle = (360 / alivePlayers.length) * idx;
        const hasBomb = p.id === bombHolderId;
        const emoji = escapeHtml((p.avatar && p.avatar.emoji) || "👤");
        const color = escapeHtml((p.avatar && p.avatar.color) || "#ffcc00");
        const bombClass = hasBomb ? " has-bomb" : "";
        html += `<div class="potato-player${bombClass}" style="--angle: ${angle}deg;">`;
        html += `<div class="potato-avatar" style="background:${color}">${emoji}</div>`;
        html += `<div class="potato-name">${escapeHtml(p.name)}</div>`;
        if (hasBomb) html += '<div class="potato-bomb-icon">💣</div>';
        html += '</div>';
    });
    html += '</div>';

    // Dead players row
    const deadPlayers = players.filter(p => !p.alive);
    if (deadPlayers.length > 0) {
        html += '<div class="potato-dead-row">';
        deadPlayers.forEach(p => {
            const emoji = escapeHtml((p.avatar && p.avatar.emoji) || "👤");
            const color = escapeHtml((p.avatar && p.avatar.color) || "#ffcc00");
            html += `<div class="potato-player dead">`;
            html += `<div class="potato-avatar" style="background:${color}">${emoji}</div>`;
            html += `<div class="potato-name">${escapeHtml(p.name)}</div>`;
            html += '</div>';
        });
        html += '</div>';
    }

    // Info bar
    html += '<div class="potato-info">';
    html += `<span class="potato-round">Round ${data.round}</span>`;
    alivePlayers.forEach(p => {
        html += `<span class="potato-score-item">${escapeHtml(p.name)}: ${p.score} pts</span>`;
    });
    html += '</div>';

    container.innerHTML = html;
}

function showGameEnd(data) {
    console.log(`[game] showGameEnd: ${data.winner} win!`);

    // Restore panels hidden during game_state
    const playersPanel = document.querySelector(".players-panel");
    if (playersPanel) playersPanel.style.display = "";
    const phaseDisplay = document.getElementById("phaseDisplay");
    if (phaseDisplay) phaseDisplay.style.display = "";
    const titleEl = document.getElementById("gameTitle");
    if (titleEl) titleEl.style.display = "";
    const gridContainer = document.getElementById("hungryGrid");
    if (gridContainer) gridContainer.remove();
    const potatoContainer = document.getElementById("hotPotatoCircle");
    if (potatoContainer) potatoContainer.remove();
    const arenaContainer = document.getElementById("battleArena");
    if (arenaContainer) arenaContainer.remove();

    updatePlayerList(data.players);

    // Determine winner text based on game type (server-controlled values)
    const winnerMap = {
        omnivores: "Omnivores Win!",
        townspeople: "Townspeople Win!",
        pacmen: "Pacmen Win!",
        ghosts: "Ghosts Win!",
    };
    const winnerText = winnerMap[data.winner] || `${escapeHtml(data.winner)} Wins!`;

    const phaseTitle = document.getElementById("phaseTitle");
    phaseTitle.innerHTML = "";
    const banner = document.createElement("div");
    banner.className = "winner-banner fade-in";
    banner.textContent = winnerText;
    phaseTitle.appendChild(banner);

    document.getElementById("phaseSubtitle").textContent = "";

    // Show all roles/scores — build with DOM to avoid XSS
    const detail = document.getElementById("phaseDetail");
    detail.innerHTML = "";

    const rolesContainer = document.createElement("div");
    rolesContainer.className = "final-roles";

    data.players.forEach(p => {
        const roleName = p.role_name || p.role || "";
        const isAntagonist = p.role_key === "OMNIVORE" || p.role === "ghost";

        const card = document.createElement("div");
        card.className = isAntagonist ? "final-role-card omnivore fade-in" : "final-role-card fade-in";

        const avatarEl = createAvatarEl(p.avatar);
        if (avatarEl) card.appendChild(avatarEl);

        const nameDiv = document.createElement("div");
        nameDiv.className = "player-name";
        nameDiv.textContent = p.name + (p.alive ? "" : " (eliminated)");
        card.appendChild(nameDiv);

        const roleDiv = document.createElement("div");
        roleDiv.className = "player-role";
        roleDiv.textContent = roleName + (p.score !== undefined ? ` — ${p.score} pts` : "");
        card.appendChild(roleDiv);

        rolesContainer.appendChild(card);
    });

    detail.appendChild(rolesContainer);
}

// --- Bidding War display methods ---

function updatePlayerListWithScores(players) {
    console.log(`[game] updatePlayerListWithScores: ${players.length} players`);
    const list = document.getElementById("playerList");
    if (!list) return;

    list.innerHTML = "";
    players.forEach(p => {
        const li = document.createElement("li");
        li.className = "alive";

        const avatarEl = createAvatarEl(p.avatar);
        if (avatarEl) li.appendChild(avatarEl);

        const nameSpan = document.createElement("span");
        nameSpan.className = "player-name-text";
        nameSpan.textContent = p.name;
        li.appendChild(nameSpan);

        if (p.points !== undefined) {
            const scoreSpan = document.createElement("span");
            scoreSpan.className = "bw-player-score";
            scoreSpan.textContent = `${p.points}pts`;
            li.appendChild(scoreSpan);
        }

        list.appendChild(li);
    });
}

function showCardReveal(data) {
    console.log(`[game] showCardReveal: round ${data.round}`);
    updatePlayerListWithScores(data.players);
    const startBtn = document.getElementById("startGameBtn");
    if (startBtn) startBtn.style.display = "none";

    document.getElementById("phaseTitle").textContent = `Round ${data.round} of ${data.total_rounds}`;
    document.getElementById("phaseSubtitle").textContent = "A mystery card appears...";

    const detail = document.getElementById("phaseDetail");
    detail.innerHTML = "";

    const card = document.createElement("div");
    card.className = "bw-prize-card fade-in";

    const valueDiv = document.createElement("div");
    valueDiv.className = "bw-card-value";
    valueDiv.textContent = `${data.card_value}`;

    const labelDiv = document.createElement("div");
    labelDiv.className = "bw-card-label";
    labelDiv.textContent = "POINTS";

    card.appendChild(valueDiv);
    card.appendChild(labelDiv);
    detail.appendChild(card);
}

function showInsiderClaim(data) {
    console.log(`[game] showInsiderClaim: ${data.insider_name} claims ${data.claim}`);
    updatePlayerListWithScores(data.players);

    document.getElementById("phaseTitle").textContent = "The Insider Speaks!";
    document.getElementById("phaseSubtitle").textContent = "";

    const detail = document.getElementById("phaseDetail");
    detail.innerHTML = "";

    const bubble = document.createElement("div");
    bubble.className = `bw-claim-bubble fade-in ${data.claim === "REAL" ? "claim-real" : "claim-bomb"}`;

    const avatarEl = createAvatarEl(data.insider_avatar);
    if (avatarEl) {
        avatarEl.style.width = "60px";
        avatarEl.style.height = "60px";
        avatarEl.style.fontSize = "2rem";
        bubble.appendChild(avatarEl);
    }

    const nameDiv = document.createElement("div");
    nameDiv.className = "bw-claim-name";
    nameDiv.textContent = data.insider_name;
    bubble.appendChild(nameDiv);

    const claimDiv = document.createElement("div");
    claimDiv.className = "bw-claim-text";
    claimDiv.textContent = data.claim === "REAL" ? '"This card is REAL!"' : '"This card is a BOMB!"';
    bubble.appendChild(claimDiv);

    detail.appendChild(bubble);
}

function showBidding(data) {
    console.log(`[game] showBidding: round ${data.round}`);
    updatePlayerListWithScores(data.players);

    document.getElementById("phaseTitle").textContent = "Place Your Bids!";
    document.getElementById("phaseSubtitle").textContent =
        `${data.card_value} Points \u2022 ${escapeHtml(data.insider_name)} claims: ${data.insider_claim}`;

    const detail = document.getElementById("phaseDetail");
    detail.innerHTML = "";

    const statusDiv = document.createElement("div");
    statusDiv.className = "bw-bid-status fade-in";
    statusDiv.textContent = "Players are bidding on their phones...";
    detail.appendChild(statusDiv);
}

function showBidReveal(data) {
    console.log(`[game] showBidReveal: winner ${data.winner_name}`);
    updatePlayerListWithScores(data.players);

    document.getElementById("phaseTitle").textContent = "Bids Revealed!";
    document.getElementById("phaseSubtitle").textContent = "";

    const detail = document.getElementById("phaseDetail");
    detail.innerHTML = "";

    const bidsContainer = document.createElement("div");
    bidsContainer.className = "bw-bids-list fade-in";

    data.bids.forEach(b => {
        const row = document.createElement("div");
        row.className = "bw-bid-row";
        if (b.name === data.winner_name) row.classList.add("bw-bid-winner");

        const avatarEl = createAvatarEl(b.avatar);
        if (avatarEl) row.appendChild(avatarEl);

        const nameSpan = document.createElement("span");
        nameSpan.className = "bw-bid-name";
        nameSpan.textContent = b.name;
        if (b.is_insider) nameSpan.textContent += " (Insider)";
        row.appendChild(nameSpan);

        const bidSpan = document.createElement("span");
        bidSpan.className = "bw-bid-amount";
        bidSpan.textContent = `${b.bid} coins`;
        row.appendChild(bidSpan);

        bidsContainer.appendChild(row);
    });

    detail.appendChild(bidsContainer);
}

function showCardFlip(data) {
    console.log(`[game] showCardFlip: is_real=${data.is_real}`);
    updatePlayerListWithScores(data.players);

    const titleEl = document.getElementById("phaseTitle");
    if (data.is_real) {
        titleEl.textContent = "It's REAL!";
        titleEl.style.color = "#4cff4c";
    } else {
        titleEl.textContent = "\uD83D\uDCA3 BOMB!";
        titleEl.style.color = "#ff4c4c";
    }

    const changeText = data.points_change >= 0 ? `+${data.points_change}` : `${data.points_change}`;
    document.getElementById("phaseSubtitle").textContent =
        `${escapeHtml(data.winner_name)} gets ${changeText} points!`;

    const detail = document.getElementById("phaseDetail");
    detail.innerHTML = "";

    const flipCard = document.createElement("div");
    flipCard.className = `bw-flip-card fade-in ${data.is_real ? "bw-flip-real" : "bw-flip-bomb"}`;

    const valueDiv = document.createElement("div");
    valueDiv.className = "bw-flip-value";
    valueDiv.textContent = data.is_real ? `+${data.card_value}` : "-25";
    flipCard.appendChild(valueDiv);

    const labelDiv = document.createElement("div");
    labelDiv.className = "bw-flip-label";
    labelDiv.textContent = data.is_real ? "PRIZE" : "BOMB";
    flipCard.appendChild(labelDiv);

    detail.appendChild(flipCard);

    // Reset title color after a moment
    setTimeout(() => {
        if (titleEl) titleEl.style.color = "";
    }, 4000);
}

// --- Vehicle Select display ---

var VEHICLE_INFO = {
    tank:     { emoji: "\uD83D\uDD30", name: "Tank",     hp: 120, desc: "20% less damage" },
    buggy:    { emoji: "\uD83C\uDFCE\uFE0F", name: "Buggy",    hp: 80,  desc: "Range +2 tiles" },
    mech:     { emoji: "\uD83E\uDD16", name: "Mech",     hp: 100, desc: "+10 weapon damage" },
    fortress: { emoji: "\uD83C\uDFF0", name: "Fortress", hp: 150, desc: "Auto-heals 2 HP/s" },
};

function showVehicleSelect(data) {
    console.log("[game] showVehicleSelect");
    updatePlayerListWithScores(data.players);
    const startBtn = document.getElementById("startGameBtn");
    if (startBtn) startBtn.style.display = "none";

    document.getElementById("phaseTitle").textContent = "Choose Your Vehicle!";
    document.getElementById("phaseSubtitle").textContent = "Players are picking their rides...";

    const detail = document.getElementById("phaseDetail");
    detail.innerHTML = "";

    const grid = document.createElement("div");
    grid.className = "bw-vehicle-grid fade-in";

    Object.entries(VEHICLE_INFO).forEach(([key, v]) => {
        const card = document.createElement("div");
        card.className = "bw-vehicle-card";

        const emoji = document.createElement("div");
        emoji.className = "bw-vehicle-emoji";
        emoji.textContent = v.emoji;
        card.appendChild(emoji);

        const name = document.createElement("div");
        name.className = "bw-vehicle-name";
        name.textContent = v.name;
        card.appendChild(name);

        const hp = document.createElement("div");
        hp.className = "bw-vehicle-hp";
        hp.textContent = v.hp + " HP";
        card.appendChild(hp);

        const desc = document.createElement("div");
        desc.className = "bw-vehicle-desc";
        desc.textContent = v.desc;
        card.appendChild(desc);

        grid.appendChild(card);
    });

    detail.appendChild(grid);
}

// --- Battle Arena display ---

function showBattleArena(data) {
    hideGamePanels();

    let container = document.getElementById("battleArena");
    if (!container) {
        container = document.createElement("div");
        container.id = "battleArena";
        container.className = "bw-arena-container";
        document.querySelector(".center-panel").appendChild(container);
    }

    const arena = data.arena;
    const players = data.players || [];
    const projectiles = data.projectiles || [];
    const explosions = data.explosions || [];
    const timeLeft = Math.ceil(data.time_left || 0);

    // Build player position lookup
    const playerMap = {};
    players.forEach(p => {
        const key = p.x + "," + p.y;
        playerMap[key] = p;
    });

    // Build projectile position lookup
    const projMap = {};
    projectiles.forEach(pr => {
        const key = pr.x + "," + pr.y;
        projMap[key] = pr;
    });

    // Build explosion position lookup
    const expMap = {};
    explosions.forEach(e => {
        const key = e.x + "," + e.y;
        expMap[key] = e;
    });

    // Render arena grid
    let html = '<div class="bw-arena-grid">';
    for (let y = 0; y < arena.length; y++) {
        for (let x = 0; x < arena[y].length; x++) {
            const tile = arena[y][x];
            const key = x + "," + y;
            const player = playerMap[key];
            const proj = projMap[key];
            const exp = expMap[key];

            let cls = "bw-arena-cell";
            if (tile === 1) cls += " bw-wall";
            else if (tile === 2) cls += " bw-crate";

            let content = "";

            // Explosion effect (top priority visual)
            if (exp) {
                let expCls = "bw-explosion";
                if (exp.type === "dud") expCls += " bw-exp-dud";
                else if (exp.type === "emp") expCls += " bw-exp-emp";
                else if (exp.type === "mine_explosion") expCls += " bw-exp-mine";
                content += '<div class="' + expCls + '">';
                if (exp.type === "dud" && exp.player_name) {
                    content += '<span class="bw-dud-text">DUD!</span>';
                }
                content += '</div>';
            }

            // Player
            if (player && player.alive) {
                const emoji = escapeHtml((player.avatar && player.avatar.emoji) || "🔰");
                const color = escapeHtml((player.avatar && player.avatar.color) || "#ffcc00");
                const vEmoji = VEHICLE_INFO[player.vehicle] ? VEHICLE_INFO[player.vehicle].emoji : "🔰";
                const shieldCls = player.shield ? " bw-shielded" : "";
                const stunnedCls = player.stunned ? " bw-stunned" : "";
                const facingCls = " bw-facing-" + (player.facing || "right");

                // HP bar
                const hpPct = Math.max(0, (player.hp / player.max_hp) * 100);
                const hpColor = hpPct > 50 ? "#4cff4c" : hpPct > 25 ? "#ffcc00" : "#ff4c4c";

                content += '<div class="bw-tank' + shieldCls + stunnedCls + facingCls + '" style="background:' + color + '">';
                content += '<span class="bw-tank-emoji">' + emoji + '</span>';
                content += '</div>';
                content += '<div class="bw-tank-hp"><div class="bw-tank-hp-fill" style="width:' + hpPct + '%;background:' + hpColor + '"></div></div>';
                content += '<div class="bw-tank-name">' + escapeHtml(player.name) + '</div>';
                cls += " bw-has-player";
            } else if (player && !player.alive) {
                content += '<div class="bw-wreck">💀</div>';
            }

            // Projectile
            if (proj) {
                content += '<div class="bw-projectile">' + escapeHtml(proj.emoji || "•") + '</div>';
            }

            html += '<div class="' + cls + '">' + content + '</div>';
        }
    }
    html += '</div>';

    // Timer with color coding
    let timerClass = "bw-battle-timer";
    if (timeLeft <= 10) timerClass += " danger";
    else if (timeLeft <= 20) timerClass += " warning";

    // Scoreboard
    html += '<div class="bw-battle-hud">';
    html += '<span class="' + timerClass + '">' + timeLeft + 's</span>';
    players.forEach(p => {
        const vInfo = VEHICLE_INFO[p.vehicle] || { emoji: "?", name: "?" };
        const status = p.alive ? (Math.round(p.hp) + "hp") : "DEAD";
        const deadCls = p.alive ? "" : " bw-hud-dead";
        html += '<span class="bw-hud-player' + deadCls + '">'
            + vInfo.emoji + ' ' + escapeHtml(p.name) + ': ' + status
            + '</span>';
    });
    html += '</div>';

    container.innerHTML = html;
}

function showBattleEnd(data) {
    // Restore panels hidden during battle
    const playersPanel = document.querySelector(".players-panel");
    if (playersPanel) playersPanel.style.display = "";
    const phaseDisplay = document.getElementById("phaseDisplay");
    if (phaseDisplay) phaseDisplay.style.display = "";
    const titleEl = document.getElementById("gameTitle");
    if (titleEl) titleEl.style.display = "";
    const arenaContainer = document.getElementById("battleArena");
    if (arenaContainer) arenaContainer.remove();

    updatePlayerList(data.players);

    const winnerText = escapeHtml(data.winner) + " Wins!";
    const phaseTitle = document.getElementById("phaseTitle");
    phaseTitle.innerHTML = "";
    const banner = document.createElement("div");
    banner.className = "winner-banner fade-in";
    banner.textContent = winnerText;
    phaseTitle.appendChild(banner);

    document.getElementById("phaseSubtitle").textContent = "";

    const detail = document.getElementById("phaseDetail");
    detail.innerHTML = "";

    const rolesContainer = document.createElement("div");
    rolesContainer.className = "final-roles";

    data.players.forEach(p => {
        const card = document.createElement("div");
        card.className = "final-role-card fade-in";

        const avatarEl = createAvatarEl(p.avatar);
        if (avatarEl) card.appendChild(avatarEl);

        const nameDiv = document.createElement("div");
        nameDiv.className = "player-name";
        nameDiv.textContent = p.name + (p.alive ? "" : " (destroyed)");
        card.appendChild(nameDiv);

        const vInfo = VEHICLE_INFO[p.vehicle] || { emoji: "?", name: "?" };
        const roleDiv = document.createElement("div");
        roleDiv.className = "player-role";
        roleDiv.textContent = vInfo.emoji + " " + vInfo.name
            + " \u2014 " + Math.round(p.hp) + " HP"
            + (p.weapons_used !== undefined ? " \u2022 " + p.weapons_used + " weapons used" : "");
        card.appendChild(roleDiv);

        rolesContainer.appendChild(card);
    });

    detail.appendChild(rolesContainer);
}

// Back button — return to menu
var backBtn = document.getElementById("backBtn");
if (backBtn) {
    backBtn.addEventListener("click", () => {
        console.log("[game] Back to menu");
        window.loadScreen("menu");
    });
}

// Expose to window for websocket.js
window.gameScreen = {
    updatePlayerList,
    showLobby,
    showRoleReveal,
    showVoting,
    showVoteResult,
    showGameState,
    showHotPotatoReady,
    showGameEnd,
    showCardReveal,
    showInsiderClaim,
    showBidding,
    showBidReveal,
    showCardFlip,
    showVehicleSelect,
    showBattleEnd,
};
