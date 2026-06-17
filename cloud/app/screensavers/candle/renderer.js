window._registerScene("candle", function startCandle(ctx, config) {
    const W = 1920, H = 1080;
    const candleCount = config.candle_count || 3;
    const seed = config.seed || 42;
    let t = 0;

    function rng(s) { s = Math.sin(s * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); }

    const candles = [];
    const spacing = W / (candleCount + 1);
    for (let i = 0; i < candleCount; i++) {
        const h = 120 + rng(seed + i * 7) * 100;
        candles.push({
            x: spacing * (i + 1) + (rng(seed + i * 3) - 0.5) * 60,
            bodyTop: H * 0.75 - h,
            bodyBot: H * 0.75,
            width: 24 + rng(seed + i * 11) * 16,
            height: h,
            flickerPhase: rng(seed + i * 13) * Math.PI * 2,
            flickerSpeed: 2 + rng(seed + i * 17) * 3,
            drips: [],
            dripTimer: 3 + rng(seed + i * 19) * 5,
        });
    }

    // Surface
    const surfaceY = H * 0.75;

    function draw() {
        t += 0.016;

        // Dark room
        ctx.fillStyle = "#080604";
        ctx.fillRect(0, 0, W, H);

        // Surface
        ctx.fillStyle = "#0e0a06";
        ctx.fillRect(0, surfaceY, W, H - surfaceY);
        ctx.fillStyle = "#120e08";
        ctx.fillRect(0, surfaceY, W, 3);

        for (const c of candles) {
            const flicker1 = Math.sin(t * c.flickerSpeed + c.flickerPhase);
            const flicker2 = Math.sin(t * c.flickerSpeed * 2.7 + c.flickerPhase * 1.3);
            const flicker = 0.6 + flicker1 * 0.2 + flicker2 * 0.12;
            const sway = Math.sin(t * 1.5 + c.flickerPhase) * 3 + Math.sin(t * 3.7 + c.flickerPhase * 2) * 1.5;

            // Warm light pool on surface
            const lightR = 200 + flicker * 100;
            const lightGlow = ctx.createRadialGradient(c.x, surfaceY, 0, c.x, surfaceY, lightR);
            lightGlow.addColorStop(0, `rgba(255,160,60,${flicker * 0.08})`);
            lightGlow.addColorStop(0.5, `rgba(255,120,40,${flicker * 0.03})`);
            lightGlow.addColorStop(1, "transparent");
            ctx.fillStyle = lightGlow;
            ctx.fillRect(c.x - lightR, surfaceY - lightR * 0.3, lightR * 2, lightR);

            // Ambient room glow
            const roomGlow = ctx.createRadialGradient(c.x, c.bodyTop, 0, c.x, c.bodyTop, 350);
            roomGlow.addColorStop(0, `rgba(255,140,50,${flicker * 0.04})`);
            roomGlow.addColorStop(1, "transparent");
            ctx.fillStyle = roomGlow;
            ctx.beginPath(); ctx.arc(c.x, c.bodyTop, 350, 0, Math.PI * 2); ctx.fill();

            // Wax body
            ctx.fillStyle = "#ddd0b8";
            ctx.beginPath();
            ctx.moveTo(c.x - c.width / 2, c.bodyBot);
            ctx.lineTo(c.x - c.width / 2 + 2, c.bodyTop + 5);
            ctx.quadraticCurveTo(c.x, c.bodyTop - 3, c.x + c.width / 2 - 2, c.bodyTop + 5);
            ctx.lineTo(c.x + c.width / 2, c.bodyBot);
            ctx.closePath();
            ctx.fill();

            // Wax rim melted edge
            ctx.fillStyle = "#c8bca8";
            ctx.beginPath();
            for (let a = 0; a <= Math.PI; a += 0.1) {
                const rx = c.x + Math.cos(a + Math.PI) * (c.width / 2 - 2);
                const ry = c.bodyTop + 3 + Math.sin(t * 0.5 + a * 3 + c.flickerPhase) * 3;
                if (a === 0) ctx.moveTo(rx, ry); else ctx.lineTo(rx, ry);
            }
            ctx.fill();

            // Wax drips
            c.dripTimer -= 0.016;
            if (c.dripTimer <= 0) {
                const side = Math.random() > 0.5 ? 1 : -1;
                c.drips.push({
                    x: c.x + side * (c.width / 2 - 2),
                    y: c.bodyTop + 10 + Math.random() * 30,
                    targetY: c.bodyTop + 30 + Math.random() * (c.height * 0.6),
                    speed: 0.3 + Math.random() * 0.3,
                });
                c.dripTimer = 4 + Math.random() * 8;
            }
            for (const d of c.drips) {
                ctx.fillStyle = "#ccc4b0";
                ctx.beginPath(); ctx.ellipse(d.x, d.y, 3, 4, 0, 0, Math.PI * 2); ctx.fill();
                if (d.y < d.targetY) d.y += d.speed;
            }
            if (c.drips.length > 8) c.drips.shift();

            // Wick
            ctx.strokeStyle = "#2a2018";
            ctx.lineWidth = 2;
            ctx.beginPath();
            ctx.moveTo(c.x, c.bodyTop + 2);
            ctx.quadraticCurveTo(c.x + sway * 0.3, c.bodyTop - 8, c.x + sway * 0.2, c.bodyTop - 14);
            ctx.stroke();

            // Flame
            const flameX = c.x + sway;
            const flameY = c.bodyTop - 14;
            const flameH = 22 + flicker * 10;
            const flameW = 8 + flicker * 4;

            // Flame outer glow
            const fGlow = ctx.createRadialGradient(flameX, flameY - flameH * 0.3, 0, flameX, flameY - flameH * 0.3, flameH * 2);
            fGlow.addColorStop(0, `rgba(255,180,60,${flicker * 0.2})`);
            fGlow.addColorStop(1, "transparent");
            ctx.fillStyle = fGlow;
            ctx.beginPath(); ctx.arc(flameX, flameY - flameH * 0.3, flameH * 2, 0, Math.PI * 2); ctx.fill();

            // Flame body (outer orange)
            ctx.fillStyle = `rgba(255,140,30,${flicker * 0.8})`;
            ctx.beginPath();
            ctx.moveTo(flameX, flameY - flameH);
            ctx.quadraticCurveTo(flameX + flameW, flameY - flameH * 0.3, flameX + flameW * 0.5, flameY);
            ctx.quadraticCurveTo(flameX, flameY + 4, flameX - flameW * 0.5, flameY);
            ctx.quadraticCurveTo(flameX - flameW, flameY - flameH * 0.3, flameX, flameY - flameH);
            ctx.fill();

            // Flame inner (yellow-white)
            ctx.fillStyle = `rgba(255,240,180,${flicker * 0.9})`;
            ctx.beginPath();
            ctx.moveTo(flameX, flameY - flameH * 0.7);
            ctx.quadraticCurveTo(flameX + flameW * 0.5, flameY - flameH * 0.2, flameX + flameW * 0.2, flameY - 2);
            ctx.quadraticCurveTo(flameX, flameY + 2, flameX - flameW * 0.2, flameY - 2);
            ctx.quadraticCurveTo(flameX - flameW * 0.5, flameY - flameH * 0.2, flameX, flameY - flameH * 0.7);
            ctx.fill();

            // Blue base
            ctx.fillStyle = `rgba(80,120,255,${flicker * 0.3})`;
            ctx.beginPath(); ctx.ellipse(flameX, flameY + 2, flameW * 0.4, 3, 0, 0, Math.PI * 2); ctx.fill();
        }

        _sceneAnimId = requestAnimationFrame(draw);
    }
    draw();
});
