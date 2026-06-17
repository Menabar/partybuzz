window._registerScene("fireplace", function startFireplace(ctx, config) {
    const W = 1920, H = 1080;
    const flames = [];
    const embers = [];
    const logCount = config.log_count || 3;
    let t = 0;

    function spawnFlame() {
        return {
            x: 660 + Math.random() * 600,
            y: H - 140 - Math.random() * 40,
            vx: (Math.random() - 0.5) * 1.5,
            vy: -(2 + Math.random() * 4),
            life: 0.5 + Math.random() * 0.5,
            maxLife: 0.5 + Math.random() * 0.5,
            size: 15 + Math.random() * 25,
        };
    }

    function spawnEmber() {
        return {
            x: 700 + Math.random() * 520,
            y: H - 170,
            vx: (Math.random() - 0.5) * 2,
            vy: -(1 + Math.random() * 3),
            life: 1.5 + Math.random() * 3,
            maxLife: 1.5 + Math.random() * 3,
            size: 1.5 + Math.random() * 2.5,
        };
    }

    for (let i = 0; i < (config.flame_count || 60); i++) flames.push(spawnFlame());
    for (let i = 0; i < (config.ember_count || 25); i++) embers.push(spawnEmber());

    // Hearth dimensions
    const hx = 460, hy = H - 320, hw = 1000, hh = 320;
    // Mantle
    const mx = hx - 40, my = hy - 30, mw = hw + 80, mh = 30;

    function draw() {
        t += 0.016;
        const flicker = 0.85 + Math.sin(t * 8.3) * 0.05 + Math.sin(t * 13.7) * 0.05 + Math.sin(t * 5.1) * 0.05;

        // Dark room background with flickering warm tint
        ctx.fillStyle = "#0a0604";
        ctx.fillRect(0, 0, W, H);

        // Wall with subtle warm light cast from fire
        const wallGlow = ctx.createRadialGradient(960, H - 200, 100, 960, H - 200, 800);
        wallGlow.addColorStop(0, `rgba(80,35,8,${0.12 * flicker})`);
        wallGlow.addColorStop(0.5, `rgba(40,18,4,${0.06 * flicker})`);
        wallGlow.addColorStop(1, "rgba(0,0,0,0)");
        ctx.fillStyle = wallGlow;
        ctx.fillRect(0, 0, W, H);

        // Brick surround
        ctx.fillStyle = "#1c0e06";
        ctx.fillRect(hx - 60, hy - 30, hw + 120, hh + 30);
        // Brick pattern inside surround
        for (let by = hy - 25; by < hy + hh; by += 18) {
            const rowOff = (Math.floor((by - hy) / 18) % 2) * 22;
            for (let bx = hx - 55; bx < hx + hw + 55; bx += 44) {
                // Skip bricks inside the firebox opening
                if (bx > hx + 5 && bx < hx + hw - 5 && by > hy + 5) continue;
                ctx.fillStyle = (Math.floor((by - hy) / 18 + bx * 0.1) % 3 === 0) ? "#2a1208" : "#221008";
                ctx.fillRect(bx + rowOff, by, 40, 15);
                ctx.strokeStyle = "#140a04";
                ctx.lineWidth = 1;
                ctx.strokeRect(bx + rowOff, by, 40, 15);
            }
        }

        // Firebox interior (dark opening)
        ctx.fillStyle = "#0e0804";
        ctx.fillRect(hx, hy, hw, hh);
        // Firebox back wall gradient
        const backWall = ctx.createLinearGradient(0, hy, 0, hy + hh);
        backWall.addColorStop(0, "#1a0e06");
        backWall.addColorStop(1, "#0e0804");
        ctx.fillStyle = backWall;
        ctx.fillRect(hx + 10, hy + 5, hw - 20, hh - 5);

        // Mantle (stone ledge)
        ctx.fillStyle = "#2a1e14";
        ctx.fillRect(mx, my, mw, mh);
        ctx.fillStyle = "#342518";
        ctx.fillRect(mx, my, mw, 6);
        // Mantle shadow
        ctx.fillStyle = "rgba(0,0,0,0.3)";
        ctx.fillRect(mx + 5, my + mh, mw - 10, 8);

        // Hearth floor
        ctx.fillStyle = "#1a1008";
        ctx.fillRect(hx - 20, H - 10, hw + 40, 10);

        // Logs with bark texture and coal glow
        for (let i = 0; i < logCount; i++) {
            const lx = 680 + i * 180;
            const ly = H - 120;
            ctx.save();
            ctx.translate(lx, ly);
            ctx.rotate((i - 1) * 0.3);
            // Log body
            ctx.fillStyle = "#3a2010";
            ctx.beginPath();
            ctx.ellipse(0, 0, 100, 20, 0, 0, Math.PI * 2);
            ctx.fill();
            // Bark lines
            ctx.strokeStyle = "#2a1808";
            ctx.lineWidth = 1;
            for (let k = -80; k < 80; k += 16) {
                ctx.beginPath();
                ctx.moveTo(k, -8 + Math.sin(k * 0.1) * 3);
                ctx.lineTo(k + 10, 8 + Math.sin(k * 0.1 + 1) * 3);
                ctx.stroke();
            }
            ctx.strokeStyle = "#2a1808";
            ctx.lineWidth = 2;
            ctx.beginPath();
            ctx.ellipse(0, 0, 100, 20, 0, 0, Math.PI * 2);
            ctx.stroke();
            // Emissive coal glow on log surface
            const coalPulse = 0.3 + Math.sin(t * 2.5 + i * 1.7) * 0.15;
            const coalGrad = ctx.createRadialGradient(0, 0, 10, 0, 0, 80);
            coalGrad.addColorStop(0, `rgba(255,80,10,${coalPulse * flicker})`);
            coalGrad.addColorStop(1, "rgba(255,40,0,0)");
            ctx.fillStyle = coalGrad;
            ctx.beginPath();
            ctx.ellipse(0, 0, 80, 16, 0, 0, Math.PI * 2);
            ctx.fill();
            ctx.restore();
        }

        // Flames with turbulence
        for (const f of flames) {
            const lt = f.life / f.maxLife;
            const alpha = lt * 0.8;
            const turbX = Math.sin(t * 12 + f.y * 0.05) * 3 + Math.sin(t * 7.3 + f.x * 0.03) * 2;
            const r = Math.floor(255 - (1 - lt) * 60);
            const g = Math.floor(140 * lt + 40);
            const b = Math.floor(30 * lt * lt);
            ctx.beginPath();
            ctx.arc(f.x + turbX, f.y, f.size * lt, 0, Math.PI * 2);
            ctx.fillStyle = `rgba(${r},${g},${b},${alpha})`;
            ctx.fill();

            f.x += f.vx + (Math.random() - 0.5) * 2;
            f.y += f.vy;
            f.life -= 0.016;
            if (f.life <= 0) Object.assign(f, spawnFlame());
        }

        // Embers drifting upward
        for (const e of embers) {
            const et = e.life / e.maxLife;
            ctx.beginPath();
            ctx.arc(e.x, e.y, e.size * et, 0, Math.PI * 2);
            ctx.fillStyle = `rgba(255,${Math.floor(160 * et)},0,${et * 0.9})`;
            ctx.fill();

            e.x += e.vx + (Math.random() - 0.5) * 0.5;
            e.y += e.vy + Math.sin(t * 3 + e.x * 0.1) * 0.3;
            e.life -= 0.016;
            if (e.life <= 0) Object.assign(e, spawnEmber());
        }

        // Flickering warm glow on room
        const glowR = 580 + Math.sin(t * 6.7) * 30;
        const glow = ctx.createRadialGradient(960, H - 150, 50, 960, H - 150, glowR);
        glow.addColorStop(0, `rgba(255,120,20,${0.1 * flicker})`);
        glow.addColorStop(0.6, `rgba(200,80,10,${0.04 * flicker})`);
        glow.addColorStop(1, "rgba(0,0,0,0)");
        ctx.fillStyle = glow;
        ctx.fillRect(0, 0, W, H);

        _sceneAnimId = requestAnimationFrame(draw);
    }
    draw();
});
