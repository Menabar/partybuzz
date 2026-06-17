window._registerScene("rainforest", function startRainforest(ctx, config) {
    const W = 1920, H = 1080;
    const mistDensity = config.mist_density || 0.6;
    const wildlifeFreq = config.wildlife_frequency || 0.3;
    const seed = config.seed || 42;
    let t = 0;

    function rng(s) { s = Math.sin(s * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); }

    // Tree trunks (multiple layers)
    const farTrees = [], midTrees = [], nearTrees = [];
    for (let i = 0; i < 8; i++) farTrees.push({ x: rng(seed + i * 3) * W, w: 15 + rng(seed + i * 7) * 15 });
    for (let i = 0; i < 6; i++) midTrees.push({ x: rng(seed + i * 11) * W, w: 25 + rng(seed + i * 13) * 20 });
    for (let i = 0; i < 4; i++) nearTrees.push({ x: rng(seed + i * 17) * W, w: 40 + rng(seed + i * 19) * 30 });

    // Vines
    const vines = [];
    for (let i = 0; i < 12; i++) {
        vines.push({ x: rng(seed + i * 23) * W, len: 200 + rng(seed + i * 29) * 400, phase: rng(seed + i * 31) * Math.PI * 2 });
    }

    // Mist particles
    const mist = [];
    for (let i = 0; i < Math.floor(30 * mistDensity); i++) {
        mist.push({ x: rng(seed + i * 37) * W, y: 200 + rng(seed + i * 41) * (H - 300), size: 100 + rng(seed + i * 43) * 200, speed: 0.2 + rng(seed + i * 47) * 0.4 });
    }

    // Rain drips from leaves
    const drips = [];

    // Light shafts
    const shafts = [];
    for (let i = 0; i < 4; i++) {
        shafts.push({ x: rng(seed + i * 51) * W, width: 40 + rng(seed + i * 53) * 80, phase: rng(seed + i * 57) * Math.PI * 2 });
    }

    // Wildlife
    const birds = [];
    let monkeyTimer = 10 + rng(seed * 61) * 20 / wildlifeFreq;
    let monkey = null;

    // Insect dots
    const insects = [];
    for (let i = 0; i < 15; i++) {
        insects.push({ x: rng(seed + i * 67) * W, y: rng(seed + i * 71) * H, vx: 0, vy: 0 });
    }

    function draw() {
        t += 0.016;

        // Deep jungle green background
        const bg = ctx.createLinearGradient(0, 0, 0, H);
        bg.addColorStop(0, "#020a04");
        bg.addColorStop(0.4, "#041208");
        bg.addColorStop(1, "#030e06");
        ctx.fillStyle = bg;
        ctx.fillRect(0, 0, W, H);

        // Light shafts (background layer)
        for (const s of shafts) {
            const brightness = Math.max(0, Math.sin(t * 0.15 + s.phase) * 0.5 + 0.3);
            if (brightness > 0.1) {
                const grad = ctx.createLinearGradient(s.x, 0, s.x + s.width, H);
                grad.addColorStop(0, `rgba(180,220,120,${brightness * 0.06})`);
                grad.addColorStop(0.5, `rgba(160,200,100,${brightness * 0.03})`);
                grad.addColorStop(1, "transparent");
                ctx.fillStyle = grad;
                ctx.beginPath();
                ctx.moveTo(s.x, 0); ctx.lineTo(s.x + s.width, 0);
                ctx.lineTo(s.x + s.width + 60, H); ctx.lineTo(s.x - 20, H);
                ctx.closePath(); ctx.fill();
            }
        }

        // Far trees
        for (const tr of farTrees) {
            ctx.fillStyle = "#0a1e0c";
            ctx.fillRect(tr.x - tr.w / 2, 100, tr.w, H - 100);
            // Canopy blobs
            ctx.fillStyle = "#0c2a10";
            for (let b = 0; b < 3; b++) {
                ctx.beginPath();
                ctx.arc(tr.x + (b - 1) * tr.w, 100 + b * 40, 40 + rng(tr.x + b) * 30, 0, Math.PI * 2);
                ctx.fill();
            }
        }

        // Birds
        if (Math.random() < 0.002 * wildlifeFreq) {
            const by = 100 + Math.random() * H * 0.3;
            birds.push({ x: -30, y: by, speed: 1.5 + Math.random() * 2, wingPhase: Math.random() * Math.PI * 2 });
        }
        for (let i = birds.length - 1; i >= 0; i--) {
            const b = birds[i];
            b.x += b.speed; b.wingPhase += 0.15;
            const wing = Math.sin(b.wingPhase) * 8;
            ctx.strokeStyle = "rgba(10,20,10,0.6)"; ctx.lineWidth = 2;
            ctx.beginPath();
            ctx.moveTo(b.x - 10, b.y + wing); ctx.lineTo(b.x, b.y); ctx.lineTo(b.x + 10, b.y + wing);
            ctx.stroke();
            if (b.x > W + 30) birds.splice(i, 1);
        }

        // Mid trees
        for (const tr of midTrees) {
            ctx.fillStyle = "#081a08";
            ctx.fillRect(tr.x - tr.w / 2, 50, tr.w, H - 50);
            ctx.fillStyle = "#0a2410";
            for (let b = 0; b < 4; b++) {
                ctx.beginPath();
                ctx.arc(tr.x + (b - 1.5) * tr.w * 0.6, 60 + b * 30, 50 + rng(tr.x + b * 10) * 40, 0, Math.PI * 2);
                ctx.fill();
            }
        }

        // Vines
        for (const v of vines) {
            ctx.strokeStyle = "rgba(20,80,30,0.4)"; ctx.lineWidth = 3;
            ctx.beginPath(); ctx.moveTo(v.x, 0);
            for (let y = 0; y < v.len; y += 15) {
                const sway = Math.sin(t * 0.5 + v.phase + y * 0.02) * 10;
                ctx.lineTo(v.x + sway, y);
            }
            ctx.stroke();
        }

        // Monkey swing (occasional)
        monkeyTimer -= 0.016;
        if (monkeyTimer <= 0 && !monkey) {
            monkey = { x: -40, y: H * 0.25 + Math.random() * H * 0.2, speed: 2 + Math.random() * 2, swing: 0 };
            monkeyTimer = 15 + Math.random() * 30 / wildlifeFreq;
        }
        if (monkey) {
            monkey.x += monkey.speed; monkey.swing += 0.08;
            const my = monkey.y + Math.sin(monkey.swing) * 30;
            ctx.fillStyle = "rgba(20,15,10,0.7)";
            ctx.beginPath(); ctx.arc(monkey.x, my, 12, 0, Math.PI * 2); ctx.fill(); // head
            ctx.fillRect(monkey.x - 5, my + 10, 10, 15); // body
            // Arms reaching for vine
            ctx.strokeStyle = "rgba(20,15,10,0.7)"; ctx.lineWidth = 3;
            ctx.beginPath(); ctx.moveTo(monkey.x, my + 12); ctx.lineTo(monkey.x + 15, my - 5); ctx.stroke();
            // Tail
            ctx.beginPath(); ctx.moveTo(monkey.x - 5, my + 25);
            ctx.quadraticCurveTo(monkey.x - 25, my + 15, monkey.x - 20, my); ctx.stroke();
            if (monkey.x > W + 40) monkey = null;
        }

        // Mist
        for (const m of mist) {
            m.x += m.speed + Math.sin(t * 0.2 + m.y * 0.005) * 0.3;
            if (m.x > W + m.size) m.x = -m.size;
            const mGrad = ctx.createRadialGradient(m.x, m.y, 0, m.x, m.y, m.size);
            mGrad.addColorStop(0, `rgba(120,160,120,${0.04 * mistDensity})`);
            mGrad.addColorStop(1, "transparent");
            ctx.fillStyle = mGrad;
            ctx.beginPath(); ctx.arc(m.x, m.y, m.size, 0, Math.PI * 2); ctx.fill();
        }

        // Rain drips from leaves
        if (Math.random() < 0.05) {
            drips.push({ x: Math.random() * W, y: 50 + Math.random() * 100, speed: 2 + Math.random() * 3 });
        }
        ctx.fillStyle = "rgba(120,180,140,0.3)";
        for (let i = drips.length - 1; i >= 0; i--) {
            const d = drips[i];
            ctx.beginPath(); ctx.ellipse(d.x, d.y, 1.5, 4, 0, 0, Math.PI * 2); ctx.fill();
            d.y += d.speed;
            if (d.y > H) drips.splice(i, 1);
        }
        if (drips.length > 30) drips.splice(0, 5);

        // Insects drawn toward light shafts
        for (const ins of insects) {
            // Find nearest active shaft
            let nearShaft = null; let nearDist = 999;
            for (const s of shafts) {
                const brightness = Math.sin(t * 0.15 + s.phase) * 0.5 + 0.3;
                if (brightness > 0.2) {
                    const d = Math.abs(ins.x - s.x);
                    if (d < nearDist) { nearDist = d; nearShaft = s; }
                }
            }
            if (nearShaft && nearDist > 5) {
                ins.vx += (nearShaft.x - ins.x) * 0.0003;
            }
            ins.vx += (Math.random() - 0.5) * 0.1;
            ins.vy += (Math.random() - 0.5) * 0.1;
            ins.vx *= 0.95; ins.vy *= 0.95;
            ins.x += ins.vx; ins.y += ins.vy;
            if (ins.x < 0) ins.x = W; if (ins.x > W) ins.x = 0;
            if (ins.y < 0) ins.y = H; if (ins.y > H) ins.y = 0;
            ctx.fillStyle = "rgba(180,200,120,0.4)";
            ctx.beginPath(); ctx.arc(ins.x, ins.y, 1.5, 0, Math.PI * 2); ctx.fill();
        }

        // Near tree trunks (foreground, partially cropped)
        for (const tr of nearTrees) {
            ctx.fillStyle = "#061408";
            ctx.fillRect(tr.x - tr.w / 2, 0, tr.w, H);
            // Bark texture lines
            ctx.strokeStyle = "rgba(10,30,12,0.5)"; ctx.lineWidth = 1;
            for (let y = 0; y < H; y += 30 + rng(tr.x + y) * 20) {
                ctx.beginPath(); ctx.moveTo(tr.x - tr.w / 2, y); ctx.lineTo(tr.x + tr.w / 2, y + 10); ctx.stroke();
            }
            // Foreground leaves
            ctx.fillStyle = "#082010";
            for (let b = 0; b < 5; b++) {
                const lx = tr.x + (rng(tr.x + b * 7) - 0.5) * tr.w * 2;
                const ly = rng(tr.x + b * 11) * H * 0.3;
                ctx.beginPath(); ctx.arc(lx, ly, 60 + rng(tr.x + b * 13) * 40, 0, Math.PI * 2); ctx.fill();
            }
        }

        _sceneAnimId = requestAnimationFrame(draw);
    }
    draw();
});
