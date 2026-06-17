window._registerScene("train_window", function startTrainWindow(ctx, config) {
    const W = 1920, H = 1080;
    const scrollSpeed = config.scroll_speed || 4;
    const seed = config.seed || 42;
    let t = 0;
    let timeOfDay = config.time_of_day || 0.3; // 0-1 cycle
    let scrollX = 0;

    function rng(s) { s = Math.sin(s * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); }

    // Generate terrain layers (far to near)
    // Mountains (far)
    const mountains = [];
    for (let i = 0; i < 20; i++) { mountains.push({ x: i * 200, h: 150 + rng(seed + i) * 200 }); }
    // Hills (mid)
    const hills = [];
    for (let i = 0; i < 30; i++) { hills.push({ x: i * 140, h: 80 + rng(seed + i * 3) * 100 }); }
    // Poles (near)
    const poles = [];
    for (let i = 0; i < 40; i++) { poles.push({ x: i * 120 }); }
    // Trees scattered on hills
    const trees = [];
    for (let i = 0; i < 50; i++) { trees.push({ x: rng(seed + i * 17) * 6000, h: 30 + rng(seed + i * 19) * 40, w: 15 + rng(seed + i * 23) * 10 }); }

    let tunnelTimer = 15 + rng(seed) * 30;
    let inTunnel = 0; // countdown

    function draw() {
        t += 0.016;
        scrollX += scrollSpeed;
        timeOfDay = (timeOfDay + 0.00005) % 1.0; // very slow day/night cycle

        // Time-of-day colors
        const tod = timeOfDay;
        let skyTop, skyBot, groundColor, mountainColor, hillColor;
        if (tod < 0.25) { // night
            skyTop = "#020818"; skyBot = "#0a1228"; groundColor = "#080e10"; mountainColor = "#0a1018"; hillColor = "#0c1520";
        } else if (tod < 0.35) { // dawn
            const f = (tod - 0.25) / 0.1;
            skyTop = `rgb(${Math.floor(2 + f * 60)},${Math.floor(8 + f * 40)},${Math.floor(24 + f * 60)})`;
            skyBot = `rgb(${Math.floor(10 + f * 180)},${Math.floor(18 + f * 100)},${Math.floor(40 + f * 60)})`;
            groundColor = "#1a2820"; mountainColor = "#1a2030"; hillColor = "#1e2838";
        } else if (tod < 0.7) { // day
            skyTop = "#2a4a70"; skyBot = "#6a9ac0"; groundColor = "#2a4020"; mountainColor = "#3a4858"; hillColor = "#2a5030";
        } else if (tod < 0.8) { // dusk
            const f = (tod - 0.7) / 0.1;
            skyTop = `rgb(${Math.floor(42 + f * 40)},${Math.floor(74 - f * 50)},${Math.floor(112 - f * 80)})`;
            skyBot = `rgb(${Math.floor(106 + f * 100)},${Math.floor(154 - f * 80)},${Math.floor(192 - f * 140)})`;
            groundColor = "#1a2018"; mountainColor = "#1a1828"; hillColor = "#1e2028";
        } else { // night
            skyTop = "#020818"; skyBot = "#0a1228"; groundColor = "#080e10"; mountainColor = "#0a1018"; hillColor = "#0c1520";
        }

        // Tunnel
        tunnelTimer -= 0.016;
        if (tunnelTimer <= 0 && inTunnel <= 0) { inTunnel = 2 + Math.random() * 2; tunnelTimer = 20 + Math.random() * 40; }
        if (inTunnel > 0) {
            inTunnel -= 0.016;
            ctx.fillStyle = "#020202";
            ctx.fillRect(0, 0, W, H);
            // Brief light flickers
            if (Math.random() < 0.03) {
                ctx.fillStyle = "rgba(40,30,20,0.3)";
                ctx.fillRect(0, 0, W, H);
            }
            _sceneAnimId = requestAnimationFrame(draw);
            return;
        }

        // Sky gradient
        const sky = ctx.createLinearGradient(0, 0, 0, H * 0.6);
        sky.addColorStop(0, skyTop); sky.addColorStop(1, skyBot);
        ctx.fillStyle = sky; ctx.fillRect(0, 0, W, H);

        // Sun/moon
        if (tod > 0.3 && tod < 0.75) {
            const sunAngle = ((tod - 0.3) / 0.45) * Math.PI;
            const sunX = W * 0.2 + Math.cos(sunAngle) * W * 0.3;
            const sunY = H * 0.5 - Math.sin(sunAngle) * H * 0.4;
            ctx.fillStyle = "rgba(255,240,180,0.6)";
            ctx.beginPath(); ctx.arc(sunX, sunY, 30, 0, Math.PI * 2); ctx.fill();
        }

        // Mountains (far layer — slow scroll)
        const mScroll = scrollX * 0.05;
        ctx.fillStyle = mountainColor;
        for (const m of mountains) {
            const mx = ((m.x - mScroll) % 4000 + 4000) % 4000 - 200;
            ctx.beginPath(); ctx.moveTo(mx - 120, H * 0.6); ctx.lineTo(mx, H * 0.6 - m.h); ctx.lineTo(mx + 120, H * 0.6); ctx.fill();
        }

        // Hills (mid layer)
        const hScroll = scrollX * 0.2;
        ctx.fillStyle = hillColor;
        for (const h of hills) {
            const hx = ((h.x - hScroll) % 4200 + 4200) % 4200 - 200;
            ctx.beginPath(); ctx.arc(hx, H * 0.7, h.h, Math.PI, 0); ctx.fill();
        }

        // Trees on hills
        const tScroll = scrollX * 0.25;
        ctx.fillStyle = tod > 0.25 && tod < 0.8 ? "#1a3a18" : "#0a1810";
        for (const tr of trees) {
            const tx = ((tr.x - tScroll) % 6000 + 6000) % 6000 - 200;
            // Trunk
            ctx.fillRect(tx - 3, H * 0.65, 6, 20);
            // Crown
            ctx.beginPath(); ctx.arc(tx, H * 0.65 - tr.h * 0.3, tr.w, 0, Math.PI * 2); ctx.fill();
        }

        // Ground
        ctx.fillStyle = groundColor;
        ctx.fillRect(0, H * 0.7, W, H * 0.3);

        // Fence/poles (near layer — fast scroll)
        const pScroll = scrollX * 1.0;
        ctx.strokeStyle = tod > 0.25 && tod < 0.8 ? "rgba(80,60,40,0.7)" : "rgba(30,25,20,0.7)";
        ctx.lineWidth = 3;
        for (const p of poles) {
            const px = ((p.x - pScroll) % 4800 + 4800) % 4800 - 200;
            ctx.beginPath(); ctx.moveTo(px, H * 0.65); ctx.lineTo(px, H * 0.85); ctx.stroke();
        }
        // Wire between poles
        ctx.strokeStyle = tod > 0.25 && tod < 0.8 ? "rgba(60,50,35,0.4)" : "rgba(20,18,15,0.4)";
        ctx.lineWidth = 1;
        ctx.beginPath(); ctx.moveTo(0, H * 0.68); ctx.lineTo(W, H * 0.68); ctx.stroke();

        // Window frame overlay
        ctx.fillStyle = "#1a1814";
        ctx.fillRect(0, 0, 40, H); ctx.fillRect(W - 40, 0, 40, H);
        ctx.fillRect(0, 0, W, 30); ctx.fillRect(0, H - 30, W, 30);
        // Window divider
        ctx.fillRect(W / 2 - 15, 0, 30, H);

        // Glass reflection
        ctx.fillStyle = "rgba(150,180,200,0.03)";
        ctx.fillRect(40, 30, W - 80, H - 60);

        _sceneAnimId = requestAnimationFrame(draw);
    }
    draw();
});
