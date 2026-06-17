window._registerScene("rainy_porch", function startRainyPorch(ctx, config) {
    const W = 1920, H = 1080;
    const drops = [];
    const puddles = [];
    let lightningTimer = config.lightning_interval_min + Math.random() * (config.lightning_interval_max - config.lightning_interval_min);
    let lightningFlash = 0;

    for (let i = 0; i < (config.rain_density || 120); i++) {
        drops.push({
            x: Math.random() * W,
            y: Math.random() * H,
            len: 15 + Math.random() * 25,
            speed: 12 + Math.random() * 8,
        });
    }

    for (let i = 0; i < (config.puddle_count || 5); i++) {
        puddles.push({
            x: 200 + Math.random() * 1520,
            y: H - 80 + Math.random() * 50,
            ripples: [],
        });
    }

    function draw() {
        // Sky
        const bg = lightningFlash > 0 ? `rgba(60,60,80,${0.3 + lightningFlash * 0.7})` : "#0c0e14";
        ctx.fillStyle = bg;
        ctx.fillRect(0, 0, W, H);

        // Porch silhouette
        ctx.fillStyle = "#0a0c10";
        ctx.fillRect(0, H - 120, W, 120);
        // Porch roof overhang
        ctx.fillStyle = "#08090d";
        ctx.fillRect(0, 0, W, 60);
        // Porch columns
        ctx.fillStyle = "#0e1018";
        ctx.fillRect(100, 60, 30, H - 180);
        ctx.fillRect(W - 130, 60, 30, H - 180);

        // Distant treeline
        ctx.fillStyle = "#0e1018";
        for (let x = 0; x < W; x += 80) {
            const treeH = 100 + Math.random() * 60;
            ctx.beginPath();
            ctx.moveTo(x, H - 120);
            ctx.lineTo(x + 40, H - 120 - treeH);
            ctx.lineTo(x + 80, H - 120);
            ctx.fill();
        }

        // Rain
        ctx.strokeStyle = "rgba(150,170,200,0.3)";
        ctx.lineWidth = 1;
        for (const d of drops) {
            ctx.beginPath();
            ctx.moveTo(d.x, d.y);
            ctx.lineTo(d.x - 3, d.y + d.len);
            ctx.stroke();

            d.y += d.speed;
            d.x -= 1.5;
            if (d.y > H - 120) {
                d.y = -d.len;
                d.x = Math.random() * W;
                // Maybe trigger a puddle ripple
                for (const p of puddles) {
                    if (Math.abs(d.x - p.x) < 40 && Math.random() < 0.1) {
                        p.ripples.push({ r: 2, maxR: 15 + Math.random() * 15, alpha: 0.6 });
                    }
                }
            }
        }

        // Puddle ripples
        for (const p of puddles) {
            for (let i = p.ripples.length - 1; i >= 0; i--) {
                const rip = p.ripples[i];
                ctx.beginPath();
                ctx.ellipse(p.x, p.y, rip.r, rip.r * 0.4, 0, 0, Math.PI * 2);
                ctx.strokeStyle = `rgba(150,170,200,${rip.alpha})`;
                ctx.lineWidth = 1;
                ctx.stroke();
                rip.r += 0.5;
                rip.alpha -= 0.015;
                if (rip.alpha <= 0) p.ripples.splice(i, 1);
            }
            // Occasional new ripple from rain
            if (Math.random() < 0.02) {
                p.ripples.push({ r: 2, maxR: 15 + Math.random() * 15, alpha: 0.6 });
            }
        }

        // Lightning
        lightningTimer -= 0.016;
        if (lightningTimer <= 0) {
            lightningFlash = 0.8;
            lightningTimer = config.lightning_interval_min + Math.random() * (config.lightning_interval_max - config.lightning_interval_min);
        }
        if (lightningFlash > 0) lightningFlash -= 0.03;

        _sceneAnimId = requestAnimationFrame(draw);
    }
    draw();
});
