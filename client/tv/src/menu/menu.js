function getCurrentGameCode() {
    return window.getGameCode();
}

// Function to update the HTML span
function updateGameCodeDisplay() {
    const display = document.getElementById("gameCodeDisplay");
    if (display) {
        display.textContent = getCurrentGameCode();
    }
}

// Initialize menu click handlers
document.querySelectorAll('.menu-item').forEach(item => {
    item.addEventListener('click', () => {
        const action = item.dataset.action;
        console.log("Clicked:", action);
        handleMenuAction(action, item);
    });
});

// Handle menu actions
function handleMenuAction(action, element) {
    switch(action) {
        case "selectGame":
            const gameId = element.dataset.game;
            console.log("Selecting game:", gameId);
            window.sendMessage({ type: "select_game", game_id: gameId });
            break;
        case "playVideo":
            console.log("Play video");
            break;
        case "settings":
            console.log("Settings");
            break;
        case "credits":
            console.log("Credits");
            break;
    }
}

// Update the game code display once the DOM is loaded
if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", updateGameCodeDisplay);
} else {
    updateGameCodeDisplay();
}
