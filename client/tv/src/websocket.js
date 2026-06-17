let currentGameCode = null;
let currentGameTitle = null;
let ws = null;
let _wsRetryDelay = 1000;
let _outbox = [];  // messages queued while the socket is down, flushed on reconnect
const _OUTBOX_MAX = 20;

function showErrorBanner(msg) {
    let banner = document.getElementById('_errorBanner');
    if (!banner) {
        banner = document.createElement('div');
        banner.id = '_errorBanner';
        banner.style.cssText = 'position:fixed;top:1.5rem;left:50%;transform:translateX(-50%);' +
            'background:#c0392b;color:#fff;padding:0.75rem 2.5rem;border-radius:0.5rem;' +
            'font-size:1.5rem;z-index:9999;pointer-events:none;';
        document.body.appendChild(banner);
    }
    banner.textContent = msg;
    banner.style.display = 'block';
    clearTimeout(banner._timer);
    banner._timer = setTimeout(() => { banner.style.display = 'none'; }, 5000);
}

function clearErrorBanner() {
    const banner = document.getElementById('_errorBanner');
    if (banner) {
        clearTimeout(banner._timer);
        banner.style.display = 'none';
    }
}

function connectWebSocket(onGameCodeUpdate) {
    console.log("[ws] Connecting to ws://localhost:8001/partybuzz/ws/tv ...");
    ws = new WebSocket("ws://localhost:8001/partybuzz/ws/tv");

    ws.onopen = () => {
        console.log("[ws] Connected to TV WebSocket");
        _wsRetryDelay = 1000;
        clearErrorBanner();
        // Flush messages queued while disconnected
        while (_outbox.length > 0) {
            const queued = _outbox.shift();
            console.log("[ws] Sending queued:", queued);
            try {
                ws.send(JSON.stringify(queued));
            } catch (e) {
                console.warn('[ws] queued send failed:', e.message);
                _outbox.unshift(queued);
                break;
            }
        }
    };

    ws.onmessage = (event) => {
        try {
            const data = JSON.parse(event.data);
            console.log("[ws] Received:", data.type, data);

            switch (data.type) {
                case "game_code":
                    if (data.code !== currentGameCode) {
                        currentGameCode = data.code;
                        console.log("[ws] Game code set:", currentGameCode);
                        if (onGameCodeUpdate) onGameCodeUpdate(currentGameCode);
                    }
                    break;

                case "game_selected":
                    currentGameTitle = data.title;
                    console.log(`[ws] Game selected: ${data.title} (playable: ${data.playable})`);
                    window.loadGameScreen(() => {
                        window.gameScreen.showLobby([], {
                            gameTitle: data.title,
                            gameCode: currentGameCode,
                            playable: data.playable,
                        });
                    });
                    break;

                case "player_joined":
                    console.log(`[ws] Player joined: ${data.player_name} (total: ${data.players.length})`);
                    window.loadGameScreen(() => {
                        window.gameScreen.showLobby(data.players, {
                            gameTitle: currentGameTitle,
                            gameCode: currentGameCode,
                        });
                    });
                    break;

                case "player_left":
                    console.log(`[ws] Player left: ${data.player_id} (remaining: ${data.players.length})`);
                    window.loadGameScreen(() => {
                        window.gameScreen.showLobby(data.players, {
                            gameTitle: currentGameTitle,
                            gameCode: currentGameCode,
                        });
                    });
                    break;

                case "phase":
                    console.log(`[ws] Phase: ${data.phase} (round: ${data.round || "N/A"})`);
                    window.loadGameScreen(() => {
                        const gs = window.gameScreen;
                        if (data.phase === "ROLE_REVEAL") {
                            gs.showRoleReveal(data.players);
                        } else if (data.phase === "VOTING") {
                            gs.showVoting(data);
                        } else if (data.phase === "READY") {
                            if (gs.showHotPotatoReady) gs.showHotPotatoReady(data);
                        } else if (data.phase === "CARD_REVEAL") {
                            if (gs.showCardReveal) gs.showCardReveal(data);
                        } else if (data.phase === "INSIDER_CLAIM") {
                            if (gs.showInsiderClaim) gs.showInsiderClaim(data);
                        } else if (data.phase === "BIDDING") {
                            if (gs.showBidding) gs.showBidding(data);
                        } else if (data.phase === "BID_REVEAL") {
                            if (gs.showBidReveal) gs.showBidReveal(data);
                        } else if (data.phase === "CARD_FLIP") {
                            if (gs.showCardFlip) gs.showCardFlip(data);
                        } else if (data.phase === "VEHICLE_SELECT") {
                            if (gs.showVehicleSelect) gs.showVehicleSelect(data);
                        }
                    });
                    break;

                case "vote_result":
                    console.log(`[ws] Vote result: ${data.eliminated} eliminated (was ${data.role})`);
                    window.loadGameScreen(() => {
                        window.gameScreen.showVoteResult(data);
                    });
                    break;

                case "game_state":
                    window.loadGameScreen(() => {
                        if (window.gameScreen.showGameState) {
                            window.gameScreen.showGameState(data);
                        }
                    });
                    break;

                case "audio":
                    if (window.audio) {
                        switch (data.action) {
                            case "play_narrator":
                                window.audio.playNarrator(data.voice_pack, data.file);
                                break;
                            case "play_music":
                                window.audio.playMusic(data.category, data.file, data.fade);
                                break;
                            case "stop_music":
                                window.audio.stopMusic(data.fade);
                                break;
                            case "play_sfx":
                                window.audio.playSfx(data.category, data.file);
                                break;
                            case "preload":
                                window.audio.preloadList(data.files);
                                break;
                            case "stop_all":
                                window.audio.stopAll();
                                break;
                            case "set_volume":
                                window.audio.setVolume(data.channel, data.value);
                                break;
                        }
                    }
                    break;

                case "scene_state":
                    console.log(`[ws] Scene state: ${data.scene_id}`);
                    if (window.sceneRenderer) {
                        window.sceneRenderer.start(data.scene_id, data.config);
                    }
                    break;

                case "round_end":
                    console.log(`[ws] Round end: ${data.winner} win!`);
                    window.loadGameScreen(() => {
                        window.gameScreen.showGameEnd(data);
                    });
                    break;

                case "game_end":
                    console.log(`[ws] Game end: ${data.winner} win!`);
                    window.loadGameScreen(() => {
                        window.gameScreen.showGameEnd(data);
                    });
                    break;

                case "error":
                    console.error("[ws] Server error:", data.message);
                    showErrorBanner(data.message);
                    break;

                default:
                    console.log(`[ws] Unknown message type: ${data.type}`);
            }
        } catch (err) {
            console.error("[ws] Error parsing message:", err);
        }
    };

    ws.onclose = () => {
        console.log(`[ws] WebSocket closed, reconnecting in ${_wsRetryDelay / 1000}s...`);
        showErrorBanner("Connection lost — reconnecting...");
        setTimeout(() => connectWebSocket(onGameCodeUpdate), _wsRetryDelay);
        _wsRetryDelay = Math.min(_wsRetryDelay * 2, 30000);
    };

    ws.onerror = (err) => {
        console.error("[ws] WebSocket error:", err);
        ws.close();
    };
}

function getGameCode() {
    return currentGameCode;
}

function _queueMessage(msg) {
    _outbox.push(msg);
    if (_outbox.length > _OUTBOX_MAX) _outbox.shift();
}

function sendMessage(msg) {
    if (ws && ws.readyState === WebSocket.OPEN) {
        console.log("[ws] Sending:", msg);
        try {
            ws.send(JSON.stringify(msg));
        } catch (e) {
            console.warn('[ws] send failed, queueing:', e.message);
            _queueMessage(msg);
        }
    } else {
        console.log("[ws] WebSocket not open, queueing:", msg.type);
        _queueMessage(msg);
    }
}

function getGameTitle() {
    return currentGameTitle;
}

window.getGameCode = getGameCode;
window.getGameTitle = getGameTitle;
window.connectWebSocket = connectWebSocket;
window.sendMessage = sendMessage;
