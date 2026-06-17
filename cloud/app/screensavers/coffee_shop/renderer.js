window._registerScene("coffee_shop", function startCoffeeShop(ctx, config) {
    const W = 1920, H = 1080;
    const rainIntensity = config.rain_intensity || 0.8;
    const steamCount = config.steam_count || 3;
    const seed = config.seed || 42;
    let t = 0;

    function rng(s) { s = Math.sin(s * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); }

    // Rain drops on window
    const rainDrops = [];
    for (let i = 0; i < Math.floor(60 * rainIntensity); i++) {
        rainDrops.push({
            x: rng(seed + i * 3) * W, y: rng(seed + i * 7) * H,
            speed: 2 + rng(seed + i * 11) * 4 * rainIntensity,
            size: 1 + rng(seed + i * 13) * 3,
            trail: [],
        });
    }

    // Steam wisps from cups
    const cups = [];
    for (let i = 0; i < steamCount; i++) {
        cups.push({ x: 300 + i * 500 + rng(seed + i * 17) * 200, y: H * 0.7 + rng(seed + i * 19) * 50 });
    }
    const steamParticles = [];

    // Edison bulbs
    const bulbs = [];
    for (let i = 0; i < 5; i++) {
        bulbs.push({ x: 200 + i * 380 + rng(seed + i * 23) * 50, y: 120 + rng(seed + i * 29) * 40, phase: rng(seed + i * 31) * Math.PI * 2 });
    }

    // Pedestrian shadows
    let pedX = -100; let pedTimer = 8 + rng(seed) * 12; let pedActive = false;

    function draw() {
        t += 0.016;

        // Warm interior background
        ctx.fillStyle = "#0e0804";
        ctx.fillRect(0, 0, W, H);

        // Ceiling
        ctx.fillStyle = "#1a1008";
        ctx.fillRect(0, 0, W, 80);

        // Back wall
        const wallGrad = ctx.createLinearGradient(0, 80, 0, H * 0.55);
        wallGrad.addColorStop(0, "#1e1208");
        wallGrad.addColorStop(1, "#16100a");
        ctx.fillStyle = wallGrad;
        ctx.fillRect(0, 80, W, H * 0.55 - 80);

        // Shelving on back wall
        for (let row = 0; row < 2; row++) {
            const sy = 150 + row * 80;
            ctx.fillStyle = "#2a1e10";
            ctx.fillRect(100, sy, 400, 6);
            // Jars/books
            for (let j = 0; j < 8; j++) {
                const jx = 110 + j * 48;
                const jh = 20 + rng(seed + row * 100 + j) * 30;
                const hue = rng(seed + row * 200 + j) * 360;
                ctx.fillStyle = `hsla(${hue}, 30%, 25%, 0.6)`;
                ctx.fillRect(jx, sy - jh, 35, jh);
            }
        }

        // Counter
        ctx.fillStyle = "#2a1a0e";
        ctx.fillRect(0, H * 0.55, W * 0.4, H * 0.08);
        // Espresso machine silhouette
        ctx.fillStyle = "#1e1510";
        ctx.fillRect(50, H * 0.55 - 80, 80, 80);
        ctx.fillRect(55, H * 0.55 - 95, 70, 20);

        // Edison bulbs with flicker
        for (const b of bulbs) {
            const flicker = 0.5 + Math.sin(t * 2.5 + b.phase) * 0.15 + Math.sin(t * 7 + b.phase * 2) * 0.1;
            // Cord
            ctx.strokeStyle = "#3a2a18"; ctx.lineWidth = 1;
            ctx.beginPath(); ctx.moveTo(b.x, 0); ctx.lineTo(b.x, b.y); ctx.stroke();
            // Glow
            const glow = ctx.createRadialGradient(b.x, b.y, 0, b.x, b.y, 150);
            glow.addColorStop(0, `rgba(255,180,80,${flicker * 0.15})`);
            glow.addColorStop(1, "transparent");
            ctx.fillStyle = glow;
            ctx.fillRect(b.x - 150, b.y - 150, 300, 300);
            // Bulb
            ctx.fillStyle = `rgba(255,200,100,${flicker})`;
            ctx.beginPath(); ctx.ellipse(b.x, b.y, 6, 10, 0, 0, Math.PI * 2); ctx.fill();
            // Filament
            ctx.strokeStyle = `rgba(255,160,60,${flicker * 0.8})`; ctx.lineWidth = 1;
            ctx.beginPath(); ctx.moveTo(b.x - 3, b.y - 3); ctx.lineTo(b.x, b.y + 3); ctx.lineTo(b.x + 3, b.y - 3); ctx.stroke();
        }

        // Floor
        ctx.fillStyle = "#0c0804";
        ctx.fillRect(0, H * 0.8, W, H * 0.2);

        // Tables and cups
        for (const cup of cups) {
            // Small table
            ctx.fillStyle = "#2a1e14";
            ctx.beginPath(); ctx.ellipse(cup.x, cup.y, 50, 15, 0, 0, Math.PI * 2); ctx.fill();
            // Cup
            ctx.fillStyle = "#c8b090";
            ctx.fillRect(cup.x - 10, cup.y - 22, 20, 18);
            ctx.fillStyle = "#a08060";
            ctx.beginPath(); ctx.ellipse(cup.x, cup.y - 22, 12, 4, 0, 0, Math.PI * 2); ctx.fill();
            // Steam
            if (Math.random() < 0.15) {
                steamParticles.push({
                    x: cup.x + (Math.random() - 0.5) * 10,
                    y: cup.y - 26,
                    vx: (Math.random() - 0.5) * 0.3,
                    vy: -0.5 - Math.random() * 0.5,
                    life: 1.5 + Math.random(),
                    size: 3 + Math.random() * 5,
                });
            }
        }

        // Steam particles
        for (let i = steamParticles.length - 1; i >= 0; i--) {
            const s = steamParticles[i];
            s.x += s.vx + Math.sin(t * 2 + s.y * 0.05) * 0.2;
            s.y += s.vy;
            s.life -= 0.016;
            const alpha = Math.min(0.15, s.life * 0.1);
            ctx.fillStyle = `rgba(200,190,170,${alpha})`;
            ctx.beginPath(); ctx.arc(s.x, s.y, s.size * (2 - s.life), 0, Math.PI * 2); ctx.fill();
            if (s.life <= 0) steamParticles.splice(i, 1);
        }
        if (steamParticles.length > 100) steamParticles.splice(0, 20);

        // Window frame (right side of scene)
        const winL = W * 0.5, winR = W - 40, winT = 40, winB = H * 0.75;
        // Blurred outside (dark blue-grey)
        ctx.fillStyle = "#0a1018";
        ctx.fillRect(winL, winT, winR - winL, winB - winT);

        // Pedestrian shadow on window
        pedTimer -= 0.016;
        if (pedTimer <= 0 && !pedActive) { pedActive = true; pedX = winL - 40; }
        if (pedActive) {
            pedX += 1.2;
            if (pedX > winR + 40) { pedActive = false; pedTimer = 6 + Math.random() * 15; }
            ctx.fillStyle = "rgba(5,8,12,0.4)";
            ctx.beginPath(); ctx.ellipse(pedX, (winT + winB) / 2, 20, 60, 0, 0, Math.PI * 2); ctx.fill();
        }

        // Rain on window glass
        for (const d of rainDrops) {
            // Trail
            d.trail.push({ x: d.x, y: d.y });
            if (d.trail.length > 8) d.trail.shift();
            // Draw trail
            for (let j = 0; j < d.trail.length; j++) {
                const a = (j / d.trail.length) * 0.15;
                ctx.fillStyle = `rgba(140,160,180,${a})`;
                ctx.beginPath(); ctx.arc(d.trail[j].x, d.trail[j].y, d.size * 0.6, 0, Math.PI * 2); ctx.fill();
            }
            // Draw drop
            ctx.fillStyle = `rgba(160,180,200,0.25)`;
            ctx.beginPath(); ctx.arc(d.x, d.y, d.size, 0, Math.PI * 2); ctx.fill();
            d.y += d.speed;
            d.x += Math.sin(d.y * 0.02 + d.x * 0.01) * 0.3;
            if (d.y > winB || d.x < winL || d.x > winR) {
                d.y = winT + Math.random() * 20;
                d.x = winL + Math.random() * (winR - winL);
                d.trail = [];
            }
        }

        // Window frame
        ctx.fillStyle = "#2a1e14";
        ctx.fillRect(winL - 10, winT - 10, 10, winB - winT + 20);
        ctx.fillRect(winR, winT - 10, 50, winB - winT + 20);
        ctx.fillRect(winL - 10, winT - 10, winR - winL + 60, 10);
        ctx.fillRect(winL - 10, winB, winR - winL + 60, 10);
        // Window dividers
        ctx.fillRect((winL + winR) / 2 - 4, winT, 8, winB - winT);
        ctx.fillRect(winL, (winT + winB) / 2 - 4, winR - winL, 8);

        // Glass reflection
        ctx.fillStyle = "rgba(180,200,220,0.015)";
        ctx.fillRect(winL, winT, winR - winL, winB - winT);

        _sceneAnimId = requestAnimationFrame(draw);
    }
    draw();
});
