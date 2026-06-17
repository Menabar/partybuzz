window._registerScene("fun_facts", function startFunFacts(ctx, config) {
    const W = 1920, H = 1080;
    let currentFact = config.fact || "";
    let factAlpha = 0;
    let factPhase = "in"; // in, hold, out
    let factTimer = 0;
    let hue = Math.random() * 360;

    // More floating circles with varied properties
    const circles = [];
    for (let i = 0; i < 12; i++) {
        circles.push({
            baseX: Math.random() * W,
            baseY: Math.random() * H,
            r: 60 + Math.random() * 100,
            speedX: 0.15 + Math.random() * 0.3,
            speedY: 0.1 + Math.random() * 0.25,
            phaseX: Math.random() * Math.PI * 2,
            phaseY: Math.random() * Math.PI * 2,
            hueOff: Math.random() * 120,
        });
    }

    // Tiny sparkle particles
    const sparkles = [];
    for (let i = 0; i < 30; i++) {
        sparkles.push({
            x: Math.random() * W, y: Math.random() * H,
            vy: -0.2 - Math.random() * 0.4,
            size: 1 + Math.random() * 2,
            alpha: Math.random(),
            twinkleSpeed: 1 + Math.random() * 3,
            twinklePhase: Math.random() * Math.PI * 2,
        });
    }

    function draw() {
        hue += 0.15;
        const t = Date.now() * 0.001;

        // Animated gradient background
        const grad = ctx.createLinearGradient(0, 0, W, H);
        grad.addColorStop(0, `hsl(${hue % 360}, 40%, 12%)`);
        grad.addColorStop(0.5, `hsl(${(hue + 60) % 360}, 35%, 15%)`);
        grad.addColorStop(1, `hsl(${(hue + 120) % 360}, 40%, 10%)`);
        ctx.fillStyle = grad;
        ctx.fillRect(0, 0, W, H);

        // Floating translucent circles
        for (const c of circles) {
            const cx = c.baseX + Math.sin(t * c.speedX + c.phaseX) * 200;
            const cy = c.baseY + Math.cos(t * c.speedY + c.phaseY) * 150;
            const r = c.r + Math.sin(t * 0.5 + c.phaseX) * 20;
            const circGrad = ctx.createRadialGradient(cx, cy, 0, cx, cy, r);
            circGrad.addColorStop(0, `hsla(${(hue + c.hueOff) % 360}, 50%, 30%, 0.12)`);
            circGrad.addColorStop(0.7, `hsla(${(hue + c.hueOff + 30) % 360}, 40%, 25%, 0.06)`);
            circGrad.addColorStop(1, "transparent");
            ctx.fillStyle = circGrad;
            ctx.beginPath();
            ctx.arc(cx, cy, r, 0, Math.PI * 2);
            ctx.fill();
        }

        // Sparkle particles
        for (const sp of sparkles) {
            sp.y += sp.vy;
            sp.x += Math.sin(t * 0.3 + sp.twinklePhase) * 0.3;
            if (sp.y < -5) { sp.y = H + 5; sp.x = Math.random() * W; }
            const twinkle = 0.2 + Math.sin(t * sp.twinkleSpeed + sp.twinklePhase) * 0.3 + 0.3;
            ctx.fillStyle = `rgba(200,210,240,${twinkle * 0.25})`;
            ctx.beginPath(); ctx.arc(sp.x, sp.y, sp.size, 0, Math.PI * 2); ctx.fill();
        }

        // Fact text
        if (factPhase === "in") {
            factAlpha = Math.min(1, factAlpha + 0.02);
            if (factAlpha >= 1) { factPhase = "hold"; factTimer = config.display_seconds || 8; }
        } else if (factPhase === "hold") {
            factTimer -= 0.016;
            if (factTimer <= 0) factPhase = "out";
        } else if (factPhase === "out") {
            factAlpha = Math.max(0, factAlpha - 0.02);
        }

        if (currentFact && factAlpha > 0) {
            ctx.save();
            ctx.globalAlpha = factAlpha;
            ctx.font = "bold 42px -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif";
            ctx.textAlign = "center";
            ctx.textBaseline = "middle";

            // Word wrap
            const words = currentFact.split(" ");
            const lines = [];
            let line = "";
            for (const word of words) {
                const test = line ? line + " " + word : word;
                if (ctx.measureText(test).width > 1400) {
                    lines.push(line);
                    line = word;
                } else {
                    line = test;
                }
            }
            if (line) lines.push(line);

            const lineHeight = 60;
            const startY = H / 2 - ((lines.length - 1) * lineHeight) / 2;

            // Text glow for readability
            ctx.shadowColor = `hsla(${(hue + 60) % 360}, 60%, 40%, 0.6)`;
            ctx.shadowBlur = 30;
            ctx.fillStyle = "#f0f0f0";
            lines.forEach((l, i) => {
                ctx.fillText(l, W / 2, startY + i * lineHeight);
            });
            // Second pass without shadow for crisp text
            ctx.shadowBlur = 0;
            ctx.fillStyle = "#e8e8e8";
            lines.forEach((l, i) => {
                ctx.fillText(l, W / 2, startY + i * lineHeight);
            });

            ctx.restore();
        }

        _sceneAnimId = requestAnimationFrame(draw);
    }

    // When a new scene_state arrives with a new fact, update
    window._funFactsUpdate = (newConfig) => {
        currentFact = newConfig.fact || currentFact;
        factAlpha = 0;
        factPhase = "in";
    };

    draw();
});
