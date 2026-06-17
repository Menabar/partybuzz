window._registerScene("jellyfish", function startJellyfish(ctx, config) {
    const W = 1920, H = 1080;
    const count = config.jellyfish_count || 6;
    const glowIntensity = config.glow_intensity || 0.7;
    const seed = config.seed || 42;
    let t = 0;

    function rng(s) { s = Math.sin(s * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); }

    const jellies = [];
    for (let i = 0; i < count; i++) {
        const hue = 220 + rng(seed + i * 7) * 100;
        const depth = rng(seed + i * 31);
        jellies.push({
            x: rng(seed + i * 3) * W,
            y: rng(seed + i * 5) * H,
            size: (20 + rng(seed + i * 11) * 30) * (0.6 + depth * 0.6),
            hue: hue,
            pulsePhase: rng(seed + i * 13) * Math.PI * 2,
            pulseSpeed: 0.8 + rng(seed + i * 17) * 0.6,
            driftX: ((rng(seed + i * 19) - 0.5) * 0.5) * (0.5 + depth * 0.5),
            driftY: (-0.15 - rng(seed + i * 23) * 0.3) * (0.5 + depth * 0.5),
            tentacles: 4 + Math.floor(rng(seed + i * 29) * 4),
            tentacleSegs: [],
            depth: depth,
        });
        const j = jellies[i];
        for (let tn = 0; tn < j.tentacles; tn++) {
            const segs = [];
            for (let s = 0; s < 10; s++) {
                segs.push({ x: j.x + (tn - j.tentacles / 2) * 8, y: j.y + j.size + s * 10 });
            }
            j.tentacleSegs.push(segs);
        }
    }
    jellies.sort((a, b) => a.depth - b.depth);

    const specks = [];
    for (let i = 0; i < 50; i++) {
        specks.push({ x: rng(seed + i * 61) * W, y: rng(seed + i * 67) * H, size: 1 + rng(seed + i * 71) * 1.5, alpha: rng(seed + i * 73), life: 999 });
    }

    const causticPts = [];
    for (let i = 0; i < 8; i++) {
        causticPts.push({
            x: rng(seed + i * 83) * W,
            y: rng(seed + i * 89) * H,
            speedX: 0.1 + rng(seed + i * 91) * 0.2,
            speedY: 0.08 + rng(seed + i * 97) * 0.15,
            phaseX: rng(seed + i * 101) * Math.PI * 2,
            phaseY: rng(seed + i * 103) * Math.PI * 2,
        });
    }

    function draw() {
        t += 0.016;

        const bg = ctx.createLinearGradient(0, 0, 0, H);
        bg.addColorStop(0, "#02010a");
        bg.addColorStop(0.4, "#050320");
        bg.addColorStop(1, "#040218");
        ctx.fillStyle = bg;
        ctx.fillRect(0, 0, W, H);

        for (const cp of causticPts) {
            const cx = cp.x + Math.sin(t * cp.speedX + cp.phaseX) * 200;
            const cy = cp.y + Math.cos(t * cp.speedY + cp.phaseY) * 150;
            const causticGrad = ctx.createRadialGradient(cx, cy, 0, cx, cy, 120);
            causticGrad.addColorStop(0, "rgba(60,80,140,0.03)");
            causticGrad.addColorStop(0.5, "rgba(40,60,120,0.015)");
            causticGrad.addColorStop(1, "transparent");
            ctx.fillStyle = causticGrad;
            ctx.beginPath(); ctx.arc(cx, cy, 120, 0, Math.PI * 2); ctx.fill();
        }

        for (let i = specks.length - 1; i >= 0; i--) {
            const sp = specks[i];
            sp.y -= 0.15;
            sp.x += Math.sin(t * 0.5 + sp.y * 0.01) * 0.2;
            if (sp.life < 999) {
                sp.life -= 0.016;
                sp.alpha -= 0.008;
                if (sp.alpha <= 0 || sp.life <= 0) { specks.splice(i, 1); continue; }
            }
            if (sp.y < -5) { sp.y = H + 5; sp.x = Math.random() * W; }
            ctx.fillStyle = `rgba(120,130,180,${sp.alpha * 0.3})`;
            ctx.beginPath(); ctx.arc(sp.x, sp.y, sp.size, 0, Math.PI * 2); ctx.fill();
        }

        for (const j of jellies) {
            const depthAlpha = 0.5 + j.depth * 0.5;
            j.x += j.driftX + Math.sin(t * 0.3 + j.pulsePhase) * 0.3 + Math.sin(t * 0.17 + j.pulsePhase * 2) * 0.15;
            j.y += j.driftY + Math.cos(t * 0.2 + j.pulsePhase) * 0.2;
            if (j.y < -j.size * 4) { j.y = H + j.size * 3; j.x = rng(j.y + t) * W; }
            if (j.x < -150) j.x = W + 150;
            if (j.x > W + 150) j.x = -150;

            const pulse = Math.sin(t * j.pulseSpeed + j.pulsePhase);
            const bellSquash = 1.0 + pulse * 0.18;
            const bellStretch = 1.0 - pulse * 0.12;
            const glowPulse = glowIntensity * (0.5 + (pulse + 1) * 0.25) * depthAlpha;

            const glow = ctx.createRadialGradient(j.x, j.y, 0, j.x, j.y, j.size * 3.5);
            glow.addColorStop(0, `hsla(${j.hue}, 80%, 60%, ${glowPulse * 0.12})`);
            glow.addColorStop(0.5, `hsla(${j.hue + 20}, 70%, 50%, ${glowPulse * 0.05})`);
            glow.addColorStop(1, "transparent");
            ctx.fillStyle = glow;
            ctx.beginPath(); ctx.arc(j.x, j.y, j.size * 3.5, 0, Math.PI * 2); ctx.fill();

            ctx.save();
            ctx.translate(j.x, j.y);
            ctx.scale(bellSquash, bellStretch);
            ctx.fillStyle = `hsla(${j.hue}, 70%, 50%, ${glowPulse * 0.25})`;
            ctx.beginPath();
            ctx.arc(0, 0, j.size, Math.PI, 0);
            ctx.quadraticCurveTo(j.size * 0.3, j.size * 0.3, 0, j.size * 0.15);
            ctx.quadraticCurveTo(-j.size * 0.3, j.size * 0.3, -j.size, 0);
            ctx.fill();
            ctx.strokeStyle = `hsla(${j.hue}, 80%, 65%, ${glowPulse * 0.3})`;
            ctx.lineWidth = 2;
            ctx.beginPath();
            ctx.moveTo(-j.size, 0);
            ctx.quadraticCurveTo(-j.size * 0.3, j.size * 0.3, 0, j.size * 0.15);
            ctx.quadraticCurveTo(j.size * 0.3, j.size * 0.3, j.size, 0);
            ctx.stroke();
            ctx.fillStyle = `hsla(${j.hue}, 90%, 70%, ${glowPulse * 0.15})`;
            ctx.beginPath(); ctx.arc(0, -j.size * 0.2, j.size * 0.5, Math.PI, 0); ctx.fill();
            ctx.fillStyle = `hsla(${j.hue + 30}, 80%, 55%, ${glowPulse * 0.1})`;
            ctx.beginPath(); ctx.arc(0, -j.size * 0.1, j.size * 0.2, 0, Math.PI * 2); ctx.fill();
            ctx.restore();

            for (let tn = 0; tn < j.tentacles; tn++) {
                const segs = j.tentacleSegs[tn];
                const anchorX = j.x + (tn - (j.tentacles - 1) / 2) * (j.size * 0.35);
                const anchorY = j.y + j.size * 0.1 * bellStretch;
                segs[0].x += (anchorX - segs[0].x) * 0.3;
                segs[0].y += (anchorY - segs[0].y) * 0.3;
                for (let s = 1; s < segs.length; s++) {
                    segs[s].x += (segs[s - 1].x - segs[s].x) * 0.1 + Math.sin(t * 1.5 + tn + s * 0.5) * 0.5;
                    segs[s].y += (segs[s - 1].y + 10 - segs[s].y) * 0.08;
                }
                for (let s = 0; s < segs.length - 1; s++) {
                    const taper = 1.0 - (s / segs.length);
                    const segAlpha = glowPulse * 0.25 * taper;
                    ctx.strokeStyle = `hsla(${j.hue}, 60%, 55%, ${segAlpha})`;
                    ctx.lineWidth = 3 * taper + 0.5;
                    ctx.beginPath();
                    ctx.moveTo(segs[s].x, segs[s].y);
                    ctx.lineTo(segs[s + 1].x, segs[s + 1].y);
                    ctx.stroke();
                }
            }

            if (Math.random() < 0.12 * depthAlpha) {
                const lastTentacle = j.tentacleSegs[Math.floor(Math.random() * j.tentacles)];
                const tip = lastTentacle[lastTentacle.length - 1];
                specks.push({ x: tip.x, y: tip.y, size: 0.8 + Math.random() * 0.8, alpha: 0.5 * depthAlpha, life: 2 + Math.random() * 2 });
                if (specks.length > 100) specks.shift();
            }
        }

        _sceneAnimId = requestAnimationFrame(draw);
    }
    draw();
});
