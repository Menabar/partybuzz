window._registerScene("restaurant", function startRestaurant(ctx, config) {
    const W = 1920, H = 1080;
    const tableCount = config.table_count || 5;
    const ambientPeople = config.ambient_people || 4;
    const seed = config.seed || 42;
    let t = seed * 0.1;

    function rng(s) { s = Math.sin(s * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); }

    const tables = [{ x: W / 2, y: H * 0.78, scale: 1.0, hasChampers: true }];
    for (let i = 0; i < tableCount - 1; i++) {
        tables.push({
            x: 200 + rng(seed + i * 7) * (W - 400),
            y: H * 0.35 + rng(seed + i * 13) * H * 0.25,
            scale: 0.4 + rng(seed + i * 3) * 0.3,
        });
    }

    const diners = [];
    for (let i = 0; i < ambientPeople; i++) {
        const tbl = tables[1 + (i % (tables.length - 1))];
        diners.push({
            x: tbl.x + (i % 2 === 0 ? -50 : 50) * tbl.scale,
            y: tbl.y - 40 * tbl.scale,
            scale: tbl.scale,
            gesturePhase: rng(seed + i * 99) * Math.PI * 2,
            gestureSpeed: 0.3 + rng(seed + i * 77) * 0.4,
        });
    }

    const bubbles = [];
    for (let i = 0; i < 20; i++) {
        bubbles.push({ x: W / 2 - 30 + rng(seed + i) * 60, y: H * 0.72 + rng(seed + i + 50) * 30, speed: 0.3 + rng(seed + i + 100) * 0.5, size: 1 + rng(seed + i + 200) * 2 });
    }

    let waiter = { x: -80, y: H * 0.55, active: false, timer: 5 + rng(seed) * 10 };

    function draw() {
        t += 0.016;

        ctx.fillStyle = "#0e0804";
        ctx.fillRect(0, 0, W, H);

        // Ceiling and walls
        ctx.fillStyle = "#0c0602";
        ctx.fillRect(0, 0, W, H * 0.15);
        const wallGlow = ctx.createLinearGradient(0, H * 0.15, 0, H);
        wallGlow.addColorStop(0, "#1a0e06");
        wallGlow.addColorStop(1, "#0e0804");
        ctx.fillStyle = wallGlow;
        ctx.fillRect(0, H * 0.15, W, H * 0.7);
        ctx.fillStyle = "#0a0604";
        ctx.fillRect(0, H * 0.85, W, H * 0.15);

        // Chandelier
        const chanX = W / 2, chanY = H * 0.08;
        const chanSway = Math.sin(t * 0.2) * 3;
        ctx.save();
        ctx.translate(chanX + chanSway, chanY);
        ctx.strokeStyle = "#4a3520"; ctx.lineWidth = 2;
        ctx.beginPath(); ctx.moveTo(0, -chanY); ctx.lineTo(0, 0); ctx.stroke();
        for (let i = 0; i < 5; i++) {
            const angle = (i / 5) * Math.PI * 2 + t * 0.05;
            const ax = Math.cos(angle) * 60, ay = Math.sin(angle) * 15 + 10;
            ctx.strokeStyle = "#5a4530"; ctx.lineWidth = 2;
            ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(ax, ay); ctx.stroke();
            const flicker = 0.6 + Math.sin(t * 3 + i * 1.7) * 0.2 + Math.sin(t * 7 + i * 3.1) * 0.1;
            const glow = ctx.createRadialGradient(ax, ay - 5, 0, ax, ay - 5, 40);
            glow.addColorStop(0, `rgba(255,180,60,${flicker * 0.6})`); glow.addColorStop(1, "transparent");
            ctx.fillStyle = glow; ctx.fillRect(ax - 40, ay - 45, 80, 80);
            ctx.fillStyle = `rgba(255,200,80,${flicker})`; ctx.beginPath(); ctx.arc(ax, ay - 5, 3, 0, Math.PI * 2); ctx.fill();
        }
        ctx.restore();

        // Background tables with candles
        for (let i = 1; i < tables.length; i++) {
            const tbl = tables[i]; const s = tbl.scale;
            ctx.fillStyle = `rgba(40,30,25,${0.5 + s * 0.3})`;
            ctx.beginPath(); ctx.ellipse(tbl.x, tbl.y, 70 * s, 20 * s, 0, 0, Math.PI * 2); ctx.fill();
            const cFlicker = 0.5 + Math.sin(t * 4 + i * 2.3) * 0.2 + Math.sin(t * 8.5 + i * 4.1) * 0.15;
            ctx.fillStyle = "#c8a060"; ctx.fillRect(tbl.x - 2 * s, tbl.y - 25 * s, 4 * s, 15 * s);
            const cGlow = ctx.createRadialGradient(tbl.x, tbl.y - 30 * s, 0, tbl.x, tbl.y - 30 * s, 50 * s);
            cGlow.addColorStop(0, `rgba(255,160,40,${cFlicker * 0.4})`); cGlow.addColorStop(1, "transparent");
            ctx.fillStyle = cGlow; ctx.fillRect(tbl.x - 50 * s, tbl.y - 80 * s, 100 * s, 100 * s);
            ctx.fillStyle = `rgba(255,200,80,${cFlicker})`; ctx.beginPath(); ctx.arc(tbl.x, tbl.y - 28 * s, 3 * s, 0, Math.PI * 2); ctx.fill();
        }

        // Diner silhouettes
        for (const d of diners) {
            const gesture = Math.sin(t * d.gestureSpeed + d.gesturePhase);
            const headY = d.y - 25 * d.scale;
            const armRaise = gesture > 0.7 ? (gesture - 0.7) * 15 * d.scale : 0;
            ctx.fillStyle = "rgba(20,15,10,0.8)";
            ctx.beginPath(); ctx.arc(d.x, headY, 12 * d.scale, 0, Math.PI * 2); ctx.fill();
            ctx.beginPath(); ctx.moveTo(d.x - 15 * d.scale, d.y + 10 * d.scale); ctx.lineTo(d.x, headY + 12 * d.scale); ctx.lineTo(d.x + 15 * d.scale, d.y + 10 * d.scale); ctx.fill();
            ctx.strokeStyle = "rgba(20,15,10,0.8)"; ctx.lineWidth = 3 * d.scale;
            ctx.beginPath(); ctx.moveTo(d.x + 10 * d.scale, headY + 15 * d.scale); ctx.lineTo(d.x + 20 * d.scale, headY + 5 * d.scale - armRaise); ctx.stroke();
        }

        // Foreground table
        const ft = tables[0];
        ctx.fillStyle = "#1e1510"; ctx.beginPath(); ctx.ellipse(ft.x, ft.y, 200, 50, 0, 0, Math.PI * 2); ctx.fill();
        ctx.fillStyle = "#2a1e14"; ctx.beginPath(); ctx.ellipse(ft.x, ft.y - 5, 195, 45, 0, 0, Math.PI * 2); ctx.fill();

        // Champagne bottle and glasses
        ctx.fillStyle = "#1a2a15"; ctx.fillRect(ft.x - 8, ft.y - 80, 16, 50); ctx.fillRect(ft.x - 5, ft.y - 95, 10, 20);
        ctx.fillStyle = "#c0a040"; ctx.fillRect(ft.x - 6, ft.y - 95, 12, 8);
        for (let g = -1; g <= 1; g += 2) {
            const gx = ft.x + g * 60;
            ctx.strokeStyle = "rgba(200,200,220,0.3)"; ctx.lineWidth = 1.5;
            ctx.beginPath(); ctx.moveTo(gx - 8, ft.y - 20); ctx.quadraticCurveTo(gx, ft.y - 50, gx + 8, ft.y - 20); ctx.stroke();
            ctx.beginPath(); ctx.moveTo(gx, ft.y - 20); ctx.lineTo(gx, ft.y - 8); ctx.stroke();
            ctx.beginPath(); ctx.moveTo(gx - 10, ft.y - 8); ctx.lineTo(gx + 10, ft.y - 8); ctx.stroke();
        }

        // Champagne bubbles
        for (const b of bubbles) {
            ctx.fillStyle = `rgba(255,240,180,${0.3 + Math.sin(t * 2 + b.x) * 0.15})`;
            ctx.beginPath(); ctx.arc(b.x, b.y, b.size, 0, Math.PI * 2); ctx.fill();
            b.y -= b.speed; b.x += Math.sin(t * 3 + b.y * 0.1) * 0.2;
            if (b.y < ft.y - 50) { b.y = ft.y - 20; b.x = ft.x - 30 + rng(b.y * 100 + t) * 60; }
        }

        // Foreground candle
        const ftFlicker = 0.6 + Math.sin(t * 5) * 0.2 + Math.sin(t * 11) * 0.1;
        ctx.fillStyle = "#ddc8a0"; ctx.fillRect(ft.x - 3, ft.y - 60, 6, 25);
        const ftGlow = ctx.createRadialGradient(ft.x, ft.y - 65, 0, ft.x, ft.y - 65, 120);
        ftGlow.addColorStop(0, `rgba(255,180,60,${ftFlicker * 0.3})`); ftGlow.addColorStop(1, "transparent");
        ctx.fillStyle = ftGlow; ctx.fillRect(ft.x - 120, ft.y - 185, 240, 240);
        ctx.fillStyle = `rgba(255,220,80,${ftFlicker})`; ctx.beginPath(); ctx.arc(ft.x, ft.y - 64, 4, 0, Math.PI * 2); ctx.fill();

        // Waiter silhouette
        waiter.timer -= 0.016;
        if (waiter.timer <= 0 && !waiter.active) { waiter.active = true; waiter.x = -80; }
        if (waiter.active) {
            waiter.x += 1.5;
            const wy = waiter.y + Math.sin(t * 3) * 2;
            ctx.fillStyle = "rgba(15,10,8,0.7)";
            ctx.beginPath(); ctx.arc(waiter.x, wy - 50, 10, 0, Math.PI * 2); ctx.fill();
            ctx.fillRect(waiter.x - 8, wy - 40, 16, 40);
            ctx.fillStyle = "rgba(80,70,60,0.6)"; ctx.fillRect(waiter.x + 8, wy - 48, 30, 3);
            if (waiter.x > W + 80) { waiter.active = false; waiter.timer = 8 + rng(t) * 15; }
        }

        // Warm ambient overlay
        ctx.fillStyle = `rgba(255,140,40,${0.03 + Math.sin(t * 0.1) * 0.01})`;
        ctx.fillRect(0, 0, W, H);

        _sceneAnimId = requestAnimationFrame(draw);
    }
    draw();
});
