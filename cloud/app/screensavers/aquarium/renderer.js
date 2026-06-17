window._registerScene("aquarium", function startAquarium(ctx, config) {
    const W = 1920, H = 1080;
    const fishCount = config.fish_count || 15;
    const bubbleRate = config.bubble_rate || 0.03;
    const seed = config.seed || 42;
    let t = 0;

    function rng(s) { s = Math.sin(s * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); }

    // Fish species colors
    const species = [
        { body: "#ff6040", fin: "#ff9060", size: 1.0 },
        { body: "#40a0ff", fin: "#60c0ff", size: 0.8 },
        { body: "#ffcc00", fin: "#ffdd44", size: 0.7 },
        { body: "#ff60a0", fin: "#ff80c0", size: 0.9 },
        { body: "#40dda0", fin: "#60eec0", size: 1.1 },
    ];

    const fish = [];
    for (let i = 0; i < fishCount; i++) {
        const sp = species[Math.floor(rng(seed + i) * species.length)];
        fish.push({
            x: rng(seed + i * 3) * W,
            y: 100 + rng(seed + i * 7) * (H - 250),
            vx: (rng(seed + i * 11) - 0.5) * 3,
            vy: (rng(seed + i * 13) - 0.5) * 0.5,
            size: (15 + rng(seed + i * 17) * 15) * sp.size,
            body: sp.body, fin: sp.fin,
            tailPhase: rng(seed + i * 19) * Math.PI * 2,
            wobble: rng(seed + i * 23) * Math.PI * 2,
        });
    }

    const bubbles = [];
    const aeratorX = W * 0.3 + rng(seed) * W * 0.4;

    // Seaweed
    const weeds = [];
    for (let i = 0; i < 8; i++) {
        weeds.push({ x: 100 + rng(seed + i * 31) * (W - 200), h: 80 + rng(seed + i * 37) * 120, phase: rng(seed + i * 41) * Math.PI * 2 });
    }

    // Sand floor with rocks
    const rocks = [];
    for (let i = 0; i < 12; i++) {
        rocks.push({ x: rng(seed + i * 51) * W, w: 20 + rng(seed + i * 53) * 40, h: 10 + rng(seed + i * 57) * 15 });
    }

    function draw() {
        t += 0.016;

        // Water gradient
        const waterGrad = ctx.createLinearGradient(0, 0, 0, H);
        waterGrad.addColorStop(0, "#041828");
        waterGrad.addColorStop(0.7, "#062040");
        waterGrad.addColorStop(1, "#0a2848");
        ctx.fillStyle = waterGrad;
        ctx.fillRect(0, 0, W, H);

        // Caustic light on floor
        for (let i = 0; i < 8; i++) {
            const cx = (W * 0.1 + i * W * 0.12 + Math.sin(t * 0.3 + i) * 80) % W;
            const cy = H - 60 + Math.sin(t * 0.5 + i * 2) * 20;
            const cGrad = ctx.createRadialGradient(cx, cy, 0, cx, cy, 60 + Math.sin(t * 0.4 + i) * 20);
            cGrad.addColorStop(0, "rgba(80,180,220,0.06)");
            cGrad.addColorStop(1, "transparent");
            ctx.fillStyle = cGrad;
            ctx.beginPath(); ctx.arc(cx, cy, 80, 0, Math.PI * 2); ctx.fill();
        }

        // Sand floor
        ctx.fillStyle = "#1a3040";
        ctx.fillRect(0, H - 80, W, 80);
        ctx.fillStyle = "#1e3848";
        ctx.fillRect(0, H - 80, W, 5);

        // Rocks
        for (const r of rocks) {
            ctx.fillStyle = "#12282e";
            ctx.beginPath(); ctx.ellipse(r.x, H - 75, r.w, r.h, 0, Math.PI, 0); ctx.fill();
        }

        // Seaweed
        for (const w of weeds) {
            ctx.strokeStyle = "rgba(30,140,80,0.6)";
            ctx.lineWidth = 4;
            ctx.beginPath();
            ctx.moveTo(w.x, H - 75);
            for (let y = 0; y < w.h; y += 10) {
                const sway = Math.sin(t * 1.5 + w.phase + y * 0.05) * (8 + y * 0.1);
                ctx.lineTo(w.x + sway, H - 75 - y);
            }
            ctx.stroke();
        }

        // Fish
        for (const f of fish) {
            // Simple noise steering
            f.wobble += 0.02;
            f.vx += Math.sin(f.wobble + t * 0.5) * 0.02;
            f.vy += Math.cos(f.wobble * 1.3 + t * 0.3) * 0.01;
            // Separation from other fish
            for (const other of fish) {
                if (other === f) continue;
                const dx = f.x - other.x, dy = f.y - other.y;
                const dist = Math.sqrt(dx * dx + dy * dy);
                if (dist < 60) {
                    f.vx += (dx / dist) * 0.05;
                    f.vy += (dy / dist) * 0.03;
                }
            }
            // Clamp speed
            const spd = Math.sqrt(f.vx * f.vx + f.vy * f.vy);
            if (spd > 2.5) { f.vx = (f.vx / spd) * 2.5; f.vy = (f.vy / spd) * 2.5; }
            if (spd < 0.5) { f.vx *= 1.1; }
            // Bounds
            if (f.x < -50) f.vx = Math.abs(f.vx);
            if (f.x > W + 50) f.vx = -Math.abs(f.vx);
            if (f.y < 50) f.vy = Math.abs(f.vy);
            if (f.y > H - 100) f.vy = -Math.abs(f.vy);

            f.x += f.vx; f.y += f.vy;

            // Draw fish
            const dir = f.vx > 0 ? 1 : -1;
            const tailWag = Math.sin(t * 6 + f.tailPhase) * 0.3;
            ctx.save();
            ctx.translate(f.x, f.y);
            ctx.scale(dir, 1);
            // Body
            ctx.fillStyle = f.body;
            ctx.beginPath();
            ctx.ellipse(0, 0, f.size, f.size * 0.5, 0, 0, Math.PI * 2);
            ctx.fill();
            // Tail
            ctx.fillStyle = f.fin;
            ctx.beginPath();
            ctx.moveTo(-f.size * 0.8, 0);
            ctx.lineTo(-f.size * 1.4, -f.size * 0.4 + tailWag * f.size);
            ctx.lineTo(-f.size * 1.4, f.size * 0.4 + tailWag * f.size);
            ctx.closePath();
            ctx.fill();
            // Eye
            ctx.fillStyle = "#fff";
            ctx.beginPath(); ctx.arc(f.size * 0.4, -f.size * 0.1, f.size * 0.12, 0, Math.PI * 2); ctx.fill();
            ctx.fillStyle = "#000";
            ctx.beginPath(); ctx.arc(f.size * 0.45, -f.size * 0.1, f.size * 0.06, 0, Math.PI * 2); ctx.fill();
            ctx.restore();
        }

        // Bubbles
        if (Math.random() < bubbleRate) {
            bubbles.push({ x: aeratorX + (Math.random() - 0.5) * 20, y: H - 80, size: 2 + Math.random() * 4, speed: 1 + Math.random() * 2 });
        }
        for (let i = bubbles.length - 1; i >= 0; i--) {
            const b = bubbles[i];
            ctx.strokeStyle = `rgba(150,220,255,${0.3 + Math.sin(t + b.x) * 0.1})`;
            ctx.lineWidth = 1;
            ctx.beginPath(); ctx.arc(b.x, b.y, b.size, 0, Math.PI * 2); ctx.stroke();
            b.y -= b.speed; b.x += Math.sin(t * 2 + b.y * 0.05) * 0.5;
            if (b.y < -10) bubbles.splice(i, 1);
        }

        // Tank glass edge overlay
        ctx.strokeStyle = "rgba(100,180,200,0.1)";
        ctx.lineWidth = 8;
        ctx.strokeRect(4, 4, W - 8, H - 8);

        _sceneAnimId = requestAnimationFrame(draw);
    }
    draw();
});
