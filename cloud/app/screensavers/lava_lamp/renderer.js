window._registerScene("lava_lamp", function startLavaLamp(ctx, config) {
    const W = 1920, H = 1080;
    const blobCount = config.blob_count || 8;
    const mode = config.mode || "fullscreen";
    const seed = config.seed || 42;
    let t = 0;
    let hueShift = 0;

    function rng(s) { s = Math.sin(s * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); }

    const blobs = [];
    for (let i = 0; i < blobCount; i++) {
        blobs.push({
            x: W * 0.3 + rng(seed + i * 3) * W * 0.4,
            y: rng(seed + i * 7) * H,
            r: 40 + rng(seed + i * 11) * 60,
            vy: (rng(seed + i * 13) - 0.5) * 0.8,
            vx: 0,
            heat: rng(seed + i * 17), // 0=cold(sinks), 1=hot(rises)
            hue: rng(seed + i * 19) * 40, // offset from base hue
        });
    }

    // Lamp dimensions (for lamp mode)
    const lampX = W / 2, lampW = 200, lampTop = 80, lampBot = H - 80;

    function draw() {
        t += 0.016;
        hueShift += 0.05;

        // Background
        ctx.fillStyle = "#120810";
        ctx.fillRect(0, 0, W, H);

        const baseHue = (hueShift + seed) % 360;
        const isLamp = mode === "lamp";
        const areaLeft = isLamp ? lampX - lampW / 2 : 0;
        const areaRight = isLamp ? lampX + lampW / 2 : W;
        const areaTop = isLamp ? lampTop : 0;
        const areaBot = isLamp ? lampBot : H;
        const areaW = areaRight - areaLeft;

        // Lamp housing
        if (isLamp) {
            // Base
            ctx.fillStyle = "#2a2030";
            ctx.beginPath();
            ctx.moveTo(lampX - lampW / 2 - 30, H);
            ctx.lineTo(lampX - lampW / 2, lampBot);
            ctx.lineTo(lampX + lampW / 2, lampBot);
            ctx.lineTo(lampX + lampW / 2 + 30, H);
            ctx.fill();
            // Cap
            ctx.beginPath();
            ctx.moveTo(lampX - lampW / 2, lampTop);
            ctx.lineTo(lampX - lampW / 2 + 20, lampTop - 40);
            ctx.lineTo(lampX + lampW / 2 - 20, lampTop - 40);
            ctx.lineTo(lampX + lampW / 2, lampTop);
            ctx.fill();
            // Glass tint
            ctx.fillStyle = "rgba(30,10,25,0.3)";
            ctx.fillRect(areaLeft, areaTop, areaW, areaBot - areaTop);
        }

        // Blob physics
        for (const b of blobs) {
            // Heat changes over time
            b.heat += Math.sin(t * 0.2 + b.hue) * 0.002;
            b.heat = Math.max(0, Math.min(1, b.heat));

            // Rising when hot, sinking when cold
            const buoyancy = (b.heat - 0.5) * -0.08;
            b.vy += buoyancy;
            b.vy *= 0.98; // damping
            b.vx += Math.sin(t * 0.5 + b.y * 0.005) * 0.01;
            b.vx *= 0.95;

            b.x += b.vx;
            b.y += b.vy;

            // Heat source at bottom, cool at top
            if (b.y > areaBot - b.r) { b.y = areaBot - b.r; b.vy *= -0.3; b.heat = Math.min(1, b.heat + 0.01); }
            if (b.y < areaTop + b.r) { b.y = areaTop + b.r; b.vy *= -0.3; b.heat = Math.max(0, b.heat - 0.01); }
            if (b.x < areaLeft + b.r) { b.x = areaLeft + b.r; b.vx *= -0.5; }
            if (b.x > areaRight - b.r) { b.x = areaRight - b.r; b.vx *= -0.5; }

            // Soft collision between blobs
            for (const other of blobs) {
                if (other === b) continue;
                const dx = b.x - other.x, dy = b.y - other.y;
                const dist = Math.sqrt(dx * dx + dy * dy);
                const minDist = b.r + other.r;
                if (dist < minDist && dist > 0) {
                    const push = (minDist - dist) * 0.02;
                    b.vx += (dx / dist) * push;
                    b.vy += (dy / dist) * push;
                }
            }
        }

        // Draw merge bridges between close blobs
        for (let i = 0; i < blobs.length; i++) {
            for (let j = i + 1; j < blobs.length; j++) {
                const a = blobs[i], b = blobs[j];
                const dx = b.x - a.x, dy = b.y - a.y;
                const dist = Math.sqrt(dx * dx + dy * dy);
                const mergeDist = a.r + b.r + 40;
                if (dist < mergeDist && dist > 0) {
                    const strength = 1 - dist / mergeDist;
                    const mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2;
                    const neckR = Math.min(a.r, b.r) * strength * 0.8;
                    const h = (baseHue + (a.hue + b.hue) / 2) % 360;
                    const warmth = 50 + ((a.heat + b.heat) / 2) * 20;

                    // Neck glow
                    const nGlow = ctx.createRadialGradient(mx, my, 0, mx, my, neckR * 2.5);
                    nGlow.addColorStop(0, `hsla(${h}, 80%, ${warmth}%, ${0.12 * strength})`);
                    nGlow.addColorStop(1, "transparent");
                    ctx.fillStyle = nGlow;
                    ctx.beginPath(); ctx.arc(mx, my, neckR * 2.5, 0, Math.PI * 2); ctx.fill();

                    // Neck body
                    ctx.fillStyle = `hsla(${h}, 80%, ${warmth}%, ${0.5 * strength})`;
                    ctx.beginPath(); ctx.ellipse(mx, my, neckR, neckR * 1.8, Math.atan2(dy, dx), 0, Math.PI * 2); ctx.fill();
                }
            }
        }

        // Draw blobs with soft glow (metaball-like appearance)
        for (const b of blobs) {
            const h = (baseHue + b.hue) % 360;
            const warmth = 50 + b.heat * 20;
            const wobble = Math.sin(t * 2 + b.hue) * 5;

            // Outer glow
            const glow = ctx.createRadialGradient(b.x, b.y, 0, b.x, b.y, b.r * 2);
            glow.addColorStop(0, `hsla(${h}, 80%, ${warmth}%, 0.15)`);
            glow.addColorStop(1, "transparent");
            ctx.fillStyle = glow;
            ctx.beginPath(); ctx.arc(b.x, b.y, b.r * 2, 0, Math.PI * 2); ctx.fill();

            // Main blob
            ctx.fillStyle = `hsla(${h}, 80%, ${warmth}%, 0.7)`;
            ctx.beginPath();
            ctx.ellipse(b.x, b.y, b.r + wobble, b.r - wobble * 0.5, 0, 0, Math.PI * 2);
            ctx.fill();

            // Inner highlight
            ctx.fillStyle = `hsla(${h}, 90%, ${warmth + 15}%, 0.3)`;
            ctx.beginPath();
            ctx.ellipse(b.x - b.r * 0.2, b.y - b.r * 0.2, b.r * 0.4, b.r * 0.35, 0, 0, Math.PI * 2);
            ctx.fill();
        }

        // Lamp glass edge highlights
        if (isLamp) {
            ctx.strokeStyle = "rgba(200,180,220,0.1)";
            ctx.lineWidth = 2;
            ctx.beginPath();
            ctx.moveTo(areaLeft, areaTop); ctx.lineTo(areaLeft, areaBot);
            ctx.moveTo(areaRight, areaTop); ctx.lineTo(areaRight, areaBot);
            ctx.stroke();
        }

        _sceneAnimId = requestAnimationFrame(draw);
    }
    draw();
});
