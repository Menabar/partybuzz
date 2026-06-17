window._registerScene("warehouse", function startWarehouse(ctx, config) {
    const W = 1920, H = 1080;
    const beltSpeed = config.belt_speed || 1.5;
    const boxSpawnRate = config.box_spawn_rate || 0.015;
    const workerCount = config.worker_count || 4;
    const seed = config.seed || 42;
    let t = 0;

    function rng(s) { s = Math.sin(s * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); }

    // Conveyor belt path
    const beltY = H * 0.55;
    const beltLeft = 100, beltRight = W - 100;

    // Box types
    const boxTypes = [
        { w: 30, h: 25, color: "#8B6914" },
        { w: 40, h: 30, color: "#9B7424" },
        { w: 25, h: 20, color: "#7B5904" },
        { w: 35, h: 35, color: "#A07830" },
    ];

    // Active boxes on belt
    const boxes = [];

    // Sort lanes
    const lanes = [
        { x: W * 0.35, y: beltY + 120, label: "A" },
        { x: W * 0.55, y: beltY + 120, label: "B" },
        { x: W * 0.75, y: beltY + 120, label: "C" },
    ];

    // Workers
    const workers = [];
    for (let i = 0; i < workerCount; i++) {
        const aisle = i % 2 === 0 ? 0 : 1;
        workers.push({
            x: 200 + rng(seed + i * 3) * (W - 400),
            y: beltY - 120 - aisle * 150,
            targetX: 200 + rng(seed + i * 7) * (W - 400),
            speed: 0.5 + rng(seed + i * 11) * 0.5,
            pauseTimer: 0,
            color: `hsl(${rng(seed + i * 13) * 360}, 40%, 45%)`,
        });
    }

    // Forklift
    let forklift = { x: 150, y: beltY - 200, targetX: W - 200, speed: 1, hasPallet: true, dir: 1 };

    // Shelving racks
    const racks = [];
    for (let i = 0; i < 6; i++) {
        racks.push({ x: 100 + i * 310, y: beltY - 280, w: 250, h: 160 });
    }

    // Overhead lights
    const lights = [];
    for (let i = 0; i < 5; i++) {
        lights.push({ x: 200 + i * 380, phase: rng(seed + i * 17) * Math.PI * 2 });
    }

    function draw() {
        t += 0.016;

        // Warehouse interior
        ctx.fillStyle = "#12100e";
        ctx.fillRect(0, 0, W, H);

        // Ceiling with beams
        ctx.fillStyle = "#1a1814";
        ctx.fillRect(0, 0, W, 60);
        for (let x = 0; x < W; x += 300) {
            ctx.fillStyle = "#1e1c18"; ctx.fillRect(x, 0, 20, 60);
        }

        // Overhead lights
        for (const l of lights) {
            const sway = Math.sin(t * 0.3 + l.phase) * 2;
            const flicker = 0.7 + Math.sin(t * 0.8 + l.phase) * 0.1;
            // Fixture
            ctx.fillStyle = "#3a3830"; ctx.fillRect(l.x - 15 + sway, 55, 30, 8);
            // Light cone
            const cone = ctx.createRadialGradient(l.x + sway, 63, 0, l.x + sway, 63, 300);
            cone.addColorStop(0, `rgba(255,240,200,${flicker * 0.08})`);
            cone.addColorStop(1, "transparent");
            ctx.fillStyle = cone;
            ctx.beginPath();
            ctx.moveTo(l.x - 20 + sway, 63);
            ctx.lineTo(l.x - 200 + sway, beltY + 200);
            ctx.lineTo(l.x + 200 + sway, beltY + 200);
            ctx.lineTo(l.x + 20 + sway, 63);
            ctx.closePath(); ctx.fill();
        }

        // Shelving racks
        for (const r of racks) {
            ctx.fillStyle = "#2a2820";
            ctx.fillRect(r.x, r.y, r.w, r.h);
            ctx.strokeStyle = "#3a3830"; ctx.lineWidth = 2;
            ctx.strokeRect(r.x, r.y, r.w, r.h);
            // Shelves
            for (let s = 0; s < 3; s++) {
                const sy = r.y + (s + 1) * (r.h / 3.5);
                ctx.fillStyle = "#3a3830"; ctx.fillRect(r.x, sy, r.w, 3);
                // Items on shelf
                for (let j = 0; j < 5; j++) {
                    const ix = r.x + 10 + j * 48;
                    const ih = 10 + rng(r.x + s * 10 + j) * 20;
                    ctx.fillStyle = `hsl(${rng(r.x + j + s * 100) * 60 + 20}, 30%, ${20 + rng(r.x + j * 3 + s) * 15}%)`;
                    ctx.fillRect(ix, sy - ih, 38, ih);
                }
            }
        }

        // Forklift
        forklift.x += forklift.speed * forklift.dir;
        if (forklift.x > W - 200) { forklift.dir = -1; forklift.hasPallet = !forklift.hasPallet; }
        if (forklift.x < 150) { forklift.dir = 1; forklift.hasPallet = !forklift.hasPallet; }
        ctx.fillStyle = "#d4a020"; // body
        ctx.fillRect(forklift.x - 20, forklift.y, 40, 25);
        ctx.fillStyle = "#b08818"; // cab
        ctx.fillRect(forklift.x - 15, forklift.y - 15, 30, 15);
        // Forks
        ctx.fillStyle = "#888";
        ctx.fillRect(forklift.x + (forklift.dir > 0 ? 20 : -35), forklift.y + 20, 15, 3);
        ctx.fillRect(forklift.x + (forklift.dir > 0 ? 20 : -35), forklift.y + 28, 15, 3);
        // Pallet
        if (forklift.hasPallet) {
            const px = forklift.x + (forklift.dir > 0 ? 25 : -40);
            ctx.fillStyle = "#8B6914"; ctx.fillRect(px - 10, forklift.y + 5, 25, 18);
        }
        // Wheels
        ctx.fillStyle = "#333";
        ctx.beginPath(); ctx.arc(forklift.x - 12, forklift.y + 28, 5, 0, Math.PI * 2); ctx.fill();
        ctx.beginPath(); ctx.arc(forklift.x + 12, forklift.y + 28, 5, 0, Math.PI * 2); ctx.fill();

        // Workers
        for (const w of workers) {
            if (w.pauseTimer > 0) {
                w.pauseTimer -= 0.016;
            } else {
                const dx = w.targetX - w.x;
                if (Math.abs(dx) < 2) {
                    w.pauseTimer = 1 + Math.random() * 3;
                    w.targetX = 200 + Math.random() * (W - 400);
                } else {
                    w.x += Math.sign(dx) * w.speed;
                }
            }
            // Body
            ctx.fillStyle = w.color;
            ctx.beginPath(); ctx.arc(w.x, w.y - 8, 5, 0, Math.PI * 2); ctx.fill(); // head
            ctx.fillRect(w.x - 4, w.y - 3, 8, 12); // body
            // Legs (walking animation)
            const legPhase = Math.sin(t * 4 + w.x * 0.1) * 3;
            ctx.fillRect(w.x - 3, w.y + 9, 3, 6 + (w.pauseTimer > 0 ? 0 : legPhase));
            ctx.fillRect(w.x + 1, w.y + 9, 3, 6 - (w.pauseTimer > 0 ? 0 : legPhase));
        }

        // Conveyor belt
        ctx.fillStyle = "#2a2828";
        ctx.fillRect(beltLeft, beltY - 5, beltRight - beltLeft, 30);
        ctx.fillStyle = "#3a3838";
        ctx.fillRect(beltLeft, beltY - 5, beltRight - beltLeft, 3);
        // Belt rollers
        const rollerOffset = (t * beltSpeed * 40) % 30;
        ctx.strokeStyle = "#4a4848"; ctx.lineWidth = 1;
        for (let x = beltLeft + rollerOffset; x < beltRight; x += 30) {
            ctx.beginPath(); ctx.moveTo(x, beltY - 2); ctx.lineTo(x, beltY + 22); ctx.stroke();
        }
        // Belt legs
        for (let x = beltLeft; x <= beltRight; x += 300) {
            ctx.fillStyle = "#3a3830"; ctx.fillRect(x - 5, beltY + 25, 10, 80);
        }

        // Spawn boxes
        if (Math.random() < boxSpawnRate) {
            const bt = boxTypes[Math.floor(Math.random() * boxTypes.length)];
            const lane = Math.floor(Math.random() * 3);
            boxes.push({ x: beltLeft - 10, y: beltY - bt.h - 5, w: bt.w, h: bt.h, color: bt.color, lane, sorted: false, sortX: lanes[lane].x });
        }

        // Move and draw boxes
        for (let i = boxes.length - 1; i >= 0; i--) {
            const b = boxes[i];
            if (!b.sorted) {
                b.x += beltSpeed;
                // Sort when reaching lane position
                if (b.x > b.sortX - 10 && b.x < b.sortX + 10) { b.sorted = true; }
                if (b.x > beltRight + 20) { boxes.splice(i, 1); continue; }
            } else {
                // Slide down to lane
                if (b.y < lanes[b.lane].y) b.y += 2;
                else { b.x += 0.3; } // slide away slowly
                if (b.x > W + 50) { boxes.splice(i, 1); continue; }
            }
            // Draw box
            ctx.fillStyle = b.color; ctx.fillRect(b.x - b.w / 2, b.y, b.w, b.h);
            ctx.strokeStyle = "rgba(0,0,0,0.3)"; ctx.lineWidth = 1; ctx.strokeRect(b.x - b.w / 2, b.y, b.w, b.h);
            // Tape stripe
            ctx.fillStyle = "rgba(200,180,140,0.4)"; ctx.fillRect(b.x - 2, b.y, 4, b.h);
        }
        if (boxes.length > 40) boxes.splice(0, 5);

        // Sort lane labels
        ctx.font = "bold 20px -apple-system, sans-serif";
        ctx.fillStyle = "rgba(255,255,255,0.3)";
        ctx.textAlign = "center";
        for (const l of lanes) {
            ctx.fillText(l.label, l.x, l.y + 50);
            // Lane ramp
            ctx.strokeStyle = "#3a3830"; ctx.lineWidth = 2;
            ctx.beginPath();
            ctx.moveTo(l.x - 30, beltY + 25); ctx.lineTo(l.x - 40, l.y); ctx.lineTo(l.x + 40, l.y); ctx.lineTo(l.x + 30, beltY + 25);
            ctx.stroke();
        }

        // Floor
        ctx.fillStyle = "#0e0c0a";
        ctx.fillRect(0, beltY + 105, W, H - beltY - 105);

        _sceneAnimId = requestAnimationFrame(draw);
    }
    draw();
});
