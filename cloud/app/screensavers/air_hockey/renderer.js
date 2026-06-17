window._registerScene("air_hockey", function startAirHockey(ctx, config) {
    const W = config.table_width || 1600;
    const H = config.table_height || 900;
    const offsetX = (1920 - W) / 2;
    const offsetY = (1080 - H) / 2;
    const paddleR = config.paddle_radius || 40;
    const puckR = config.puck_radius || 20;
    const puckSpeed = config.puck_speed || 6;
    const aiDelay = config.ai_reaction_delay || 0.08;

    let puck = { x: W / 2, y: H / 2, vx: puckSpeed * (Math.random() > 0.5 ? 1 : -1), vy: (Math.random() - 0.5) * puckSpeed };
    let p1 = { x: 80, y: H / 2, targetY: H / 2 }; // Left
    let p2 = { x: W - 80, y: H / 2, targetY: H / 2 }; // Right
    let score = [0, 0];
    let goalFlash = 0;
    let t = 0;
    const puckTrail = [];

    function resetPuck(dir) {
        puck.x = W / 2;
        puck.y = H / 2;
        puck.vx = puckSpeed * dir;
        puck.vy = (Math.random() - 0.5) * puckSpeed;
        goalFlash = 0.5;
    }

    function aiMove(paddle, side) {
        // Track puck with slight delay and imperfection
        if ((side === "left" && puck.vx < 0) || (side === "right" && puck.vx > 0)) {
            paddle.targetY = puck.y + (Math.random() - 0.5) * 40;
        } else {
            paddle.targetY = H / 2 + Math.sin(Date.now() * 0.001) * 100;
        }
        paddle.y += (paddle.targetY - paddle.y) * aiDelay;
        paddle.y = Math.max(paddleR, Math.min(H - paddleR, paddle.y));
    }

    function draw() {
        t += 0.016;
        const c = ctx;
        c.save();
        c.translate(offsetX, offsetY);

        // Table background
        c.fillStyle = "#0a2a1a";
        c.fillRect(0, 0, W, H);

        // Air hole dot grid
        c.fillStyle = "rgba(20,60,40,0.4)";
        for (let dx = 20; dx < W; dx += 30) {
            for (let dy = 20; dy < H; dy += 30) {
                c.beginPath(); c.arc(dx, dy, 1.5, 0, Math.PI * 2); c.fill();
            }
        }

        // Surface shimmer (subtle light sweep)
        const shimmerX = (t * 80) % (W + 400) - 200;
        const shimmer = c.createLinearGradient(shimmerX - 100, 0, shimmerX + 100, 0);
        shimmer.addColorStop(0, "transparent");
        shimmer.addColorStop(0.5, "rgba(80,200,120,0.03)");
        shimmer.addColorStop(1, "transparent");
        c.fillStyle = shimmer;
        c.fillRect(0, 0, W, H);

        // Table border — raised rail
        c.strokeStyle = "#30a050";
        c.lineWidth = 6;
        c.strokeRect(3, 3, W - 6, H - 6);
        c.strokeStyle = "#50d070";
        c.lineWidth = 2;
        c.strokeRect(6, 6, W - 12, H - 12);

        // Center line
        c.setLineDash([10, 10]);
        c.strokeStyle = "rgba(64,192,96,0.3)";
        c.lineWidth = 2;
        c.beginPath(); c.moveTo(W / 2, 0); c.lineTo(W / 2, H); c.stroke();
        c.setLineDash([]);

        // Center circle
        c.beginPath(); c.arc(W / 2, H / 2, 60, 0, Math.PI * 2);
        c.strokeStyle = "rgba(64,192,96,0.3)"; c.stroke();
        // Center dot
        c.fillStyle = "rgba(64,192,96,0.3)";
        c.beginPath(); c.arc(W / 2, H / 2, 5, 0, Math.PI * 2); c.fill();

        // Goals
        const goalH = 200;
        c.fillStyle = "rgba(255,60,60,0.25)";
        c.fillRect(-10, H / 2 - goalH / 2, 14, goalH);
        c.fillStyle = "rgba(60,60,255,0.25)";
        c.fillRect(W - 4, H / 2 - goalH / 2, 14, goalH);
        // Goal glow
        const glowL = c.createRadialGradient(0, H / 2, 10, 0, H / 2, 120);
        glowL.addColorStop(0, "rgba(255,60,60,0.06)"); glowL.addColorStop(1, "transparent");
        c.fillStyle = glowL; c.fillRect(0, H / 2 - 120, 120, 240);
        const glowR = c.createRadialGradient(W, H / 2, 10, W, H / 2, 120);
        glowR.addColorStop(0, "rgba(60,60,255,0.06)"); glowR.addColorStop(1, "transparent");
        c.fillStyle = glowR; c.fillRect(W - 120, H / 2 - 120, 120, 240);

        // AI
        aiMove(p1, "left");
        aiMove(p2, "right");

        // Puck trail
        puckTrail.push({ x: puck.x, y: puck.y });
        if (puckTrail.length > 12) puckTrail.shift();

        // Puck physics
        puck.x += puck.vx;
        puck.y += puck.vy;

        // Wall bounce
        if (puck.y - puckR <= 0) { puck.y = puckR; puck.vy = Math.abs(puck.vy); }
        if (puck.y + puckR >= H) { puck.y = H - puckR; puck.vy = -Math.abs(puck.vy); }

        // Paddle collision
        [p1, p2].forEach(paddle => {
            const pdx = puck.x - paddle.x;
            const pdy = puck.y - paddle.y;
            const dist = Math.sqrt(pdx * pdx + pdy * pdy);
            if (dist < paddleR + puckR) {
                const angle = Math.atan2(pdy, pdx);
                const spd = Math.sqrt(puck.vx * puck.vx + puck.vy * puck.vy);
                puck.vx = Math.cos(angle) * (spd + 0.5);
                puck.vy = Math.sin(angle) * (spd + 0.5);
                puck.x = paddle.x + Math.cos(angle) * (paddleR + puckR + 1);
                puck.y = paddle.y + Math.sin(angle) * (paddleR + puckR + 1);
                const newSpd = Math.sqrt(puck.vx * puck.vx + puck.vy * puck.vy);
                if (newSpd > puckSpeed * 2) {
                    puck.vx = (puck.vx / newSpd) * puckSpeed * 2;
                    puck.vy = (puck.vy / newSpd) * puckSpeed * 2;
                }
            }
        });

        // Goal detection
        const goalH2 = goalH / 2;
        if (puck.x - puckR <= 0 && Math.abs(puck.y - H / 2) < goalH2) {
            score[1]++; resetPuck(1); puckTrail.length = 0;
        } else if (puck.x + puckR >= W && Math.abs(puck.y - H / 2) < goalH2) {
            score[0]++; resetPuck(-1); puckTrail.length = 0;
        } else if (puck.x < -puckR * 2 || puck.x > W + puckR * 2) {
            resetPuck(puck.x < 0 ? 1 : -1); puckTrail.length = 0;
        }

        if (score[0] + score[1] >= 10) { score = [0, 0]; }

        // Draw puck trail
        for (let i = 0; i < puckTrail.length; i++) {
            const alpha = (i / puckTrail.length) * 0.15;
            const r = puckR * (0.4 + (i / puckTrail.length) * 0.6);
            c.fillStyle = `rgba(255,255,255,${alpha})`;
            c.beginPath(); c.arc(puckTrail[i].x, puckTrail[i].y, r, 0, Math.PI * 2); c.fill();
        }

        // Draw paddles
        // Paddle shadow
        c.fillStyle = "rgba(0,0,0,0.2)";
        c.beginPath(); c.ellipse(p1.x + 3, p1.y + 4, paddleR, paddleR * 0.8, 0, 0, Math.PI * 2); c.fill();
        c.beginPath(); c.ellipse(p2.x + 3, p2.y + 4, paddleR, paddleR * 0.8, 0, 0, Math.PI * 2); c.fill();

        c.fillStyle = "#ff4040";
        c.beginPath(); c.arc(p1.x, p1.y, paddleR, 0, Math.PI * 2); c.fill();
        c.strokeStyle = "#ff8080"; c.lineWidth = 3; c.stroke();
        // Paddle grip ring
        c.strokeStyle = "rgba(255,200,200,0.3)"; c.lineWidth = 2;
        c.beginPath(); c.arc(p1.x, p1.y, paddleR * 0.5, 0, Math.PI * 2); c.stroke();

        c.fillStyle = "#4040ff";
        c.beginPath(); c.arc(p2.x, p2.y, paddleR, 0, Math.PI * 2); c.fill();
        c.strokeStyle = "#8080ff"; c.lineWidth = 3; c.stroke();
        c.strokeStyle = "rgba(200,200,255,0.3)"; c.lineWidth = 2;
        c.beginPath(); c.arc(p2.x, p2.y, paddleR * 0.5, 0, Math.PI * 2); c.stroke();

        // Draw puck (raised look with shadow)
        c.fillStyle = "rgba(0,0,0,0.25)";
        c.beginPath(); c.ellipse(puck.x + 2, puck.y + 3, puckR, puckR * 0.85, 0, 0, Math.PI * 2); c.fill();
        c.fillStyle = "#e8e8e8";
        c.beginPath(); c.arc(puck.x, puck.y, puckR, 0, Math.PI * 2); c.fill();
        c.fillStyle = "#ffffff";
        c.beginPath(); c.arc(puck.x - 3, puck.y - 3, puckR * 0.5, 0, Math.PI * 2); c.fill();

        // Score
        c.font = "bold 64px monospace";
        c.fillStyle = "rgba(255,100,100,0.5)";
        c.textAlign = "center";
        c.fillText(`${score[0]}`, W / 2 - 80, 70);
        c.fillStyle = "rgba(100,100,255,0.5)";
        c.fillText(`${score[1]}`, W / 2 + 80, 70);
        c.font = "28px monospace";
        c.fillStyle = "rgba(255,255,255,0.25)";
        c.fillText(":", W / 2, 65);

        // Goal flash
        if (goalFlash > 0) {
            c.fillStyle = `rgba(255,255,255,${goalFlash * 0.2})`;
            c.fillRect(0, 0, W, H);
            goalFlash -= 0.02;
        }

        c.restore();

        // Clear outside table area
        ctx.fillStyle = "#050510";
        ctx.fillRect(0, 0, 1920, offsetY);
        ctx.fillRect(0, offsetY + H, 1920, offsetY);
        ctx.fillRect(0, 0, offsetX, 1080);
        ctx.fillRect(offsetX + W, 0, offsetX, 1080);

        _sceneAnimId = requestAnimationFrame(draw);
    }
    draw();
});
