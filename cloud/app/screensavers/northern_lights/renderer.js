window._registerScene("northern_lights", function startNorthernLights(ctx, config) {
    const W = 1920, H = 1080;
    const intensity = config.aurora_intensity || 0.7;
    const seed = config.seed || 42;
    let t = 0;
    let colorPhase = 0;

    function rng(s) { s = Math.sin(s * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); }

    // Stars
    const stars = [];
    for (let i = 0; i < 200; i++) {
        stars.push({
            x: rng(seed + i * 3) * W,
            y: rng(seed + i * 7) * H * 0.65,
            size: 0.5 + rng(seed + i * 11) * 1.5,
            twinkleSpeed: 0.5 + rng(seed + i * 13) * 2,
            twinklePhase: rng(seed + i * 17) * Math.PI * 2,
        });
    }

    // Mountain silhouette points
    const mountainPts = [];
    for (let x = 0; x <= W; x += 40) {
        const h = 80 + rng(seed + x * 0.1) * 120 + Math.sin(x * 0.003 + seed) * 60;
        mountainPts.push({ x, y: H - h });
    }

    // Shooting star
    let meteor = null;
    let meteorTimer = 10 + rng(seed) * 20;

    // Aurora ribbon control points
    const ribbonCount = 3;
    const ribbons = [];
    for (let r = 0; r < ribbonCount; r++) {
        const pts = [];
        for (let i = 0; i <= 20; i++) {
            pts.push({
                baseY: H * 0.15 + r * H * 0.12 + rng(seed + r * 100 + i) * H * 0.1,
                phase1: rng(seed + r * 200 + i * 3) * Math.PI * 2,
                phase2: rng(seed + r * 300 + i * 7) * Math.PI * 2,
                amp1: 20 + rng(seed + r * 400 + i * 11) * 40,
                amp2: 10 + rng(seed + r * 500 + i * 13) * 20,
            });
        }
        ribbons.push({ pts, hueOffset: r * 40 });
    }

    function draw() {
        t += 0.016;
        colorPhase += 0.002;

        // Night sky
        const sky = ctx.createLinearGradient(0, 0, 0, H * 0.7);
        sky.addColorStop(0, "#020510");
        sky.addColorStop(1, "#040818");
        ctx.fillStyle = sky;
        ctx.fillRect(0, 0, W, H);

        // Stars with twinkle
        for (const s of stars) {
            const twinkle = 0.3 + Math.sin(t * s.twinkleSpeed + s.twinklePhase) * 0.35 + 0.35;
            ctx.fillStyle = `rgba(220,230,255,${twinkle})`;
            ctx.beginPath(); ctx.arc(s.x, s.y, s.size, 0, Math.PI * 2); ctx.fill();
        }

        // Aurora ribbons
        for (const ribbon of ribbons) {
            const baseHue = (120 + colorPhase * 50 + ribbon.hueOffset) % 360; // greens to purples

            // Calculate ribbon points
            const upper = [], lower = [];
            for (let i = 0; i <= 20; i++) {
                const p = ribbon.pts[i];
                const x = (i / 20) * W;
                const wave1 = Math.sin(t * 0.5 + p.phase1 + i * 0.3) * p.amp1;
                const wave2 = Math.sin(t * 0.8 + p.phase2 + i * 0.5) * p.amp2;
                const y = p.baseY + wave1 + wave2 + Math.sin(t * 0.2 + i * 0.15) * 30;
                const ribbonWidth = 40 + Math.sin(t * 0.3 + i * 0.4) * 20;
                upper.push({ x, y: y - ribbonWidth });
                lower.push({ x, y: y + ribbonWidth });
            }

            // Draw ribbon as gradient-filled shape
            for (let i = 0; i < 20; i++) {
                const localHue = (baseHue + i * 3) % 360;
                const localAlpha = intensity * (0.08 + Math.sin(t * 0.5 + i * 0.3) * 0.04);
                const grad = ctx.createLinearGradient(0, upper[i].y, 0, lower[i].y);
                grad.addColorStop(0, "transparent");
                grad.addColorStop(0.3, `hsla(${localHue}, 70%, 50%, ${localAlpha})`);
                grad.addColorStop(0.5, `hsla(${localHue}, 80%, 60%, ${localAlpha * 1.5})`);
                grad.addColorStop(0.7, `hsla(${(localHue + 20) % 360}, 70%, 50%, ${localAlpha})`);
                grad.addColorStop(1, "transparent");
                ctx.fillStyle = grad;
                ctx.beginPath();
                ctx.moveTo(upper[i].x, upper[i].y);
                ctx.lineTo(upper[i + 1].x, upper[i + 1].y);
                ctx.lineTo(lower[i + 1].x, lower[i + 1].y);
                ctx.lineTo(lower[i].x, lower[i].y);
                ctx.closePath();
                ctx.fill();
            }
        }

        // Shooting star
        meteorTimer -= 0.016;
        if (meteorTimer <= 0 && !meteor) {
            meteor = {
                x: Math.random() * W * 0.8,
                y: Math.random() * H * 0.3,
                vx: 8 + Math.random() * 6,
                vy: 3 + Math.random() * 3,
                life: 0.8,
            };
            meteorTimer = 12 + Math.random() * 25;
        }
        if (meteor) {
            meteor.x += meteor.vx; meteor.y += meteor.vy; meteor.life -= 0.02;
            ctx.strokeStyle = `rgba(255,255,240,${meteor.life})`;
            ctx.lineWidth = 2;
            ctx.beginPath();
            ctx.moveTo(meteor.x, meteor.y);
            ctx.lineTo(meteor.x - meteor.vx * 4, meteor.y - meteor.vy * 4);
            ctx.stroke();
            if (meteor.life <= 0) meteor = null;
        }

        // Snow ground
        const snowGrad = ctx.createLinearGradient(0, H * 0.75, 0, H);
        snowGrad.addColorStop(0, "#1a2030");
        snowGrad.addColorStop(0.3, "#222838");
        snowGrad.addColorStop(1, "#2a3040");
        ctx.fillStyle = snowGrad;
        ctx.fillRect(0, H * 0.75, W, H * 0.25);

        // Aurora reflection on snow surface (faint colored glow)
        const auroraHue = (120 + colorPhase * 50) % 360;
        const reflGrad = ctx.createLinearGradient(0, H * 0.75, 0, H);
        reflGrad.addColorStop(0, `hsla(${auroraHue}, 50%, 40%, ${0.06 * intensity})`);
        reflGrad.addColorStop(0.5, `hsla(${(auroraHue + 30) % 360}, 40%, 30%, ${0.03 * intensity})`);
        reflGrad.addColorStop(1, "transparent");
        ctx.fillStyle = reflGrad;
        ctx.fillRect(0, H * 0.75, W, H * 0.25);

        // Snow sparkle (tiny glinting points)
        for (let i = 0; i < 60; i++) {
            const sx = rng(seed + i * 97) * W;
            const sy = H * 0.78 + rng(seed + i * 101) * H * 0.2;
            const sparkle = Math.sin(t * (2 + rng(seed + i * 103) * 3) + rng(seed + i * 107) * 10);
            if (sparkle > 0.7) {
                const bright = (sparkle - 0.7) / 0.3;
                ctx.fillStyle = `rgba(220,230,255,${bright * 0.5})`;
                ctx.beginPath(); ctx.arc(sx, sy, 1, 0, Math.PI * 2); ctx.fill();
            }
        }

        // Mountain silhouette
        ctx.fillStyle = "#0a0e18";
        ctx.beginPath();
        ctx.moveTo(0, H);
        for (const p of mountainPts) ctx.lineTo(p.x, p.y);
        ctx.lineTo(W, H);
        ctx.closePath();
        ctx.fill();

        // Snow highlights on mountain peaks
        ctx.strokeStyle = "rgba(180,190,210,0.15)";
        ctx.lineWidth = 2;
        ctx.beginPath();
        for (let i = 1; i < mountainPts.length - 1; i++) {
            if (mountainPts[i].y < mountainPts[i - 1].y && mountainPts[i].y < mountainPts[i + 1].y) {
                ctx.moveTo(mountainPts[i].x - 15, mountainPts[i].y + 5);
                ctx.lineTo(mountainPts[i].x, mountainPts[i].y);
                ctx.lineTo(mountainPts[i].x + 15, mountainPts[i].y + 5);
            }
        }
        ctx.stroke();

        // Aurora-tinted glow on mountain silhouette edges
        for (let i = 0; i < mountainPts.length - 1; i++) {
            const p1 = mountainPts[i], p2 = mountainPts[i + 1];
            const midX = (p1.x + p2.x) / 2, midY = (p1.y + p2.y) / 2;
            const edgeGlow = ctx.createRadialGradient(midX, midY, 0, midX, midY, 40);
            edgeGlow.addColorStop(0, `hsla(${auroraHue}, 60%, 50%, ${0.04 * intensity})`);
            edgeGlow.addColorStop(1, "transparent");
            ctx.fillStyle = edgeGlow;
            ctx.fillRect(midX - 40, midY - 40, 80, 80);
        }

        _sceneAnimId = requestAnimationFrame(draw);
    }
    draw();
});
