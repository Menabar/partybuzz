const mainContent = document.getElementById('mainContent');
let currentScreen = null;
let _screenScript = null;
let _screenLink = null;

function loadScreen(screenName, onReady) {
    console.log(`[app] Loading screen: ${screenName}`);

    // Remove previous screen's script and style before loading new ones
    if (_screenScript) { _screenScript.remove(); _screenScript = null; }
    if (_screenLink) { _screenLink.remove(); _screenLink = null; }

    window.electronAPI.readScreenFile(screenName, (err, data) => {
        if (err) {
            console.error(`[app] Failed to load ${screenName}:`, err);
            mainContent.innerHTML = `<h1>Error loading ${screenName}</h1>`;
            if (onReady) onReady();
            return;
        }

        mainContent.innerHTML = data;
        currentScreen = screenName;
        console.log(`[app] Screen HTML loaded: ${screenName}`);

        // Load screen JS (use relative URL, not absolute OS path)
        const script = document.createElement('script');
        script.src = `${screenName}/${screenName}.js`;
        if (onReady) {
            script.onload = () => onReady();
            script.onerror = () => {
                console.error(`[app] Failed to load JS: ${screenName}/${screenName}.js`);
                onReady();
            };
        }
        document.body.appendChild(script);
        _screenScript = script;
        console.log(`[app] Loading JS: ${screenName}/${screenName}.js`);

        // Load screen CSS (use relative URL, not absolute OS path)
        const link = document.createElement('link');
        link.rel = 'stylesheet';
        link.href = `${screenName}/${screenName}.css`;
        document.head.appendChild(link);
        _screenLink = link;
        console.log(`[app] Loading CSS: ${screenName}/${screenName}.css`);
    });
}

// Game-screen loader with a ready queue: callbacks passed while game.js is
// still loading all fire once it has executed (no fixed timeout race).
let _gameScreenLoading = false;
let _gameScreenReadyCbs = [];

function loadGameScreen(onReady) {
    if (currentScreen === 'game' && window.gameScreen && !_gameScreenLoading) {
        if (onReady) onReady();
        return;
    }
    if (onReady) _gameScreenReadyCbs.push(onReady);
    if (_gameScreenLoading) return;
    _gameScreenLoading = true;
    loadScreen('game', () => {
        _gameScreenLoading = false;
        const cbs = _gameScreenReadyCbs;
        _gameScreenReadyCbs = [];
        cbs.forEach(cb => {
            try { cb(); } catch (e) { console.error('[app] gameScreen callback error:', e); }
        });
    });
}

// Expose screen loader
window.loadScreen = loadScreen;
window.loadGameScreen = loadGameScreen;

// Load menu as default screen
loadScreen('menu');

function updateDisplay(code) {
    const codeElement = document.getElementById("game-code");
    if (codeElement) codeElement.textContent = code;
}

// Start WebSocket
connectWebSocket(updateDisplay);
