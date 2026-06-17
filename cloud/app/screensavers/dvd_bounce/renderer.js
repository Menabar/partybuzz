window._registerScene("dvd_bounce", function startDVDBounce(ctx, config) {
    const W = 1920, H = 1080;
    const text = config.logo_text || "PartyBuzz";
    const speed = config.speed || 3;
    let x = config.start_x || 400;
    let y = config.start_y || 300;
    let dx = speed;
    let dy = speed;
    let hue = Math.random() * 360;
    let cornerHits = 0;
    let confetti = [];
    let t = 0;
    const seed = config.seed || 42;

    function rng(s) { s = Math.sin(s * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); }

    // Logo dimensions
    ctx.font = "bold 60px -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif";
    const textWidth = ctx.measureText(text).width;
    const logoW = textWidth + 50;
    const logoH = 90;

    // Floating background shapes
    const bgShapes = [];
    for (let i = 0; i < 15; i++) {
        bgShapes.push({
            x: rng(seed + i * 3) * W,
            y: rng(seed + i * 7) * H,
            vx: (rng(seed + i * 11) - 0.5) * 0.4,
            vy: (rng(seed + i * 13) - 0.5) * 0.4,
            size: 30 + rng(seed + i * 17) * 80,
            sides: 3 + Math.floor(rng(seed + i * 19) * 4), // 3-6 sides
            rot: rng(seed + i * 23) * Math.PI * 2,
            rotSpeed: (rng(seed + i * 29) - 0.5) * 0.005,
        });
    }

    function spawnConfetti(cx, cy) {
        for (let i = 0; i < 50; i++) {
            confetti.push({
                x: cx, y: cy,
                vx: (Math.random() - 0.5) * 18,
                vy: (Math.random() - 0.5) * 18,
                size: 4 + Math.random() * 8,
                hue: Math.random() * 360,
                life: 2.0,
            });
        }
    }

    function drawLogo(lx, ly, h) {
        const cx = lx + logoW / 2;
        const cy = ly - logoH / 2;

        // Glow
        const glow = ctx.createRadialGradient(cx, cy, 0, cx, cy, logoW * 0.7);
        glow.addColorStop(0, `hsla(${h}, 80%, 60%, 0.08)`);
        glow.addColorStop(1, "transparent");
        ctx.fillStyle = glow;
        ctx.beginPath(); ctx.arc(cx, cy, logoW * 0.7, 0, Math.PI * 2); ctx.fill();

        // Badge shape — rounded rectangle with bevel
        const bx = lx, by = ly - logoH, bw = logoW, bh = logoH, br = 14;
        ctx.beginPath();
        ctx.moveTo(bx + br, by);
        ctx.lineTo(bx + bw - br, by);
        ctx.quadraticCurveTo(bx + bw, by, bx + bw, by + br);
        ctx.lineTo(bx + bw, by + bh - br);
        ctx.quadraticCurveTo(bx + bw, by + bh, bx + bw - br, by + bh);
        ctx.lineTo(bx + br, by + bh);
        ctx.quadraticCurveTo(bx, by + bh, bx, by + bh - br);
        ctx.lineTo(bx, by + br);
        ctx.quadraticCurveTo(bx, by, bx + br, by);
        ctx.closePath();

        // Fill with gradient
        const badgeGrad = ctx.createLinearGradient(bx, by, bx, by + bh);
        badgeGrad.addColorStop(0, `hsla(${h}, 70%, 50%, 0.9)`);
        badgeGrad.addColorStop(1, `hsla(${h}, 80%, 35%, 0.9)`);
        ctx.fillStyle = badgeGrad;
        ctx.fill();

        // Border
        ctx.strokeStyle = `hsla(${h}, 90%, 70%, 0.6)`;
        ctx.lineWidth = 2;
        ctx.stroke();

        // Text
        ctx.font = "bold 60px -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif";
        ctx.fillStyle = "#fff";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(text, cx, cy + 2);
        ctx.textAlign = "start";
        ctx.textBaseline = "alphabetic";
    }

    function draw() {
        t += 0.016;

        // Animated gradient background
        const bgHue1 = (t * 3 + seed) % 360;
        const bgHue2 = (bgHue1 + 120) % 360;
        const bg = ctx.createLinearGradient(0, 0, W, H);
        bg.addColorStop(0, `hsl(${bgHue1}, 15%, 6%)`);
        bg.addColorStop(0.5, `hsl(${(bgHue1 + bgHue2) / 2}, 12%, 4%)`);
        bg.addColorStop(1, `hsl(${bgHue2}, 15%, 6%)`);
        ctx.fillStyle = bg;
        ctx.fillRect(0, 0, W, H);

        // Floating background shapes
        for (const s of bgShapes) {
            s.x += s.vx; s.y += s.vy; s.rot += s.rotSpeed;
            if (s.x < -s.size) s.x = W + s.size;
            if (s.x > W + s.size) s.x = -s.size;
            if (s.y < -s.size) s.y = H + s.size;
            if (s.y > H + s.size) s.y = -s.size;

            ctx.save();
            ctx.translate(s.x, s.y);
            ctx.rotate(s.rot);
            ctx.beginPath();
            for (let i = 0; i < s.sides; i++) {
                const angle = (i / s.sides) * Math.PI * 2 - Math.PI / 2;
                const px = Math.cos(angle) * s.size;
                const py = Math.sin(angle) * s.size;
                i === 0 ? ctx.moveTo(px, py) : ctx.lineTo(px, py);
            }
            ctx.closePath();
            ctx.strokeStyle = `rgba(255,255,255,0.04)`;
            ctx.lineWidth = 1.5;
            ctx.stroke();
            ctx.restore();
        }

        // Move logo
        x += dx;
        y += dy;

        let bounced = false;
        let cornerX = false, cornerY = false;

        if (x <= 0) { x = 0; dx = speed; bounced = true; cornerX = true; }
        else if (x + logoW >= W) { x = W - logoW; dx = -speed; bounced = true; cornerX = true; }

        if (y - logoH <= 0) { y = logoH; dy = speed; bounced = true; cornerY = true; }
        else if (y >= H) { y = H; dy = -speed; bounced = true; cornerY = true; }

        if (bounced) {
            hue = (hue + 50 + Math.random() * 40) % 360;
        }

        if (cornerX && cornerY) {
            cornerHits++;
            spawnConfetti(x + logoW / 2, y - logoH / 2);
        }

        // Draw logo badge
        drawLogo(x, y, hue);

        // Draw confetti
        for (let i = confetti.length - 1; i >= 0; i--) {
            const c = confetti[i];
            ctx.save();
            ctx.translate(c.x, c.y);
            ctx.rotate(c.life * 3);
            ctx.fillStyle = `hsla(${c.hue}, 90%, 60%, ${Math.min(1, c.life)})`;
            ctx.fillRect(-c.size / 2, -c.size / 2, c.size, c.size * 0.6);
            ctx.restore();
            c.x += c.vx;
            c.y += c.vy;
            c.vy += 0.3;
            c.vx *= 0.99;
            c.life -= 0.015;
            if (c.life <= 0) confetti.splice(i, 1);
        }

        // Corner counter
        if (cornerHits > 0) {
            ctx.font = "24px monospace";
            ctx.fillStyle = "rgba(255,255,255,0.25)";
            ctx.textAlign = "right";
            ctx.fillText(`CORNER x${cornerHits}`, W - 40, H - 30);
            ctx.textAlign = "start";
        }

        _sceneAnimId = requestAnimationFrame(draw);
    }
    draw();
});
