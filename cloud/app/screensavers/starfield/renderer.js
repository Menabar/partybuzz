window._registerScene("starfield", function startStarfield(ctx, config) {
    const W = 1920, H = 1080, CX = W / 2, CY = H / 2;
    const starCount = config.star_count || 300;
    const warpSpeed = config.warp_speed || 20;
    const cruiseSpeed = config.cruise_speed || 2;
    const seed = config.seed || 42;
    let t = 0;
    let currentSpeed = cruiseSpeed;
    let targetSpeed = cruiseSpeed;
    let warpTimer = 5 + (seed % 10);
    let nebulaHue = 0;
    let nebulaAlpha = 0;

    function rng(s) { s = Math.sin(s * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); }

    const stars = [];
    for (let i = 0; i < starCount; i++) {
        stars.push({
            x: (rng(seed + i * 3) - 0.5) * W * 3,
            y: (rng(seed + i * 7) - 0.5) * H * 3,
            z: rng(seed + i * 11) * 1000,
        });
    }

    function resetStar(s, i) {
        s.x = (Math.random() - 0.5) * W * 3;
        s.y = (Math.random() - 0.5) * H * 3;
        s.z = 800 + Math.random() * 200;
    }

    function draw() {
        t += 0.016;

        // Speed oscillation (cruise <-> warp)
        warpTimer -= 0.016;
        if (warpTimer <= 0) {
            targetSpeed = targetSpeed === cruiseSpeed ? warpSpeed : cruiseSpeed;
            warpTimer = targetSpeed === warpSpeed ? (2 + Math.random() * 3) : (5 + Math.random() * 8);
            if (targetSpeed === warpSpeed) { nebulaHue = Math.random() * 360; }
        }
        currentSpeed += (targetSpeed - currentSpeed) * 0.02;

        // Nebula tint during warp
        const warpRatio = (currentSpeed - cruiseSpeed) / (warpSpeed - cruiseSpeed);
        nebulaAlpha += ((warpRatio > 0.5 ? 0.06 : 0) - nebulaAlpha) * 0.02;

        // Background with slight trail
        ctx.fillStyle = `rgba(2,2,8,${0.3 + (1 - warpRatio) * 0.7})`;
        ctx.fillRect(0, 0, W, H);

        // Vignette during warp
        if (warpRatio > 0.3) {
            const vig = ctx.createRadialGradient(CX, CY, W * 0.2, CX, CY, W * 0.7);
            vig.addColorStop(0, "transparent");
            vig.addColorStop(1, `rgba(0,0,10,${warpRatio * 0.4})`);
            ctx.fillStyle = vig;
            ctx.fillRect(0, 0, W, H);
        }

        // Nebula color wash
        if (nebulaAlpha > 0.005) {
            ctx.fillStyle = `hsla(${nebulaHue}, 60%, 30%, ${nebulaAlpha})`;
            ctx.fillRect(0, 0, W, H);
        }

        // Stars
        for (let i = 0; i < stars.length; i++) {
            const s = stars[i];
            s.z -= currentSpeed;
            if (s.z <= 1) resetStar(s, i);

            const sx = CX + (s.x / s.z) * 100;
            const sy = CY + (s.y / s.z) * 100;

            if (sx < -50 || sx > W + 50 || sy < -50 || sy > H + 50) { resetStar(s, i); continue; }

            const brightness = Math.min(1, (1000 - s.z) / 600);
            const streakLen = Math.min(80, currentSpeed * 2 * (1000 - s.z) / 1000);
            const size = Math.max(0.5, 3 * brightness);

            // Star streak (line from current to previous position)
            const prevZ = s.z + currentSpeed;
            const px = CX + (s.x / prevZ) * 100;
            const py = CY + (s.y / prevZ) * 100;

            if (streakLen > 2) {
                ctx.strokeStyle = `rgba(200,210,255,${brightness * 0.7})`;
                ctx.lineWidth = size * 0.6;
                ctx.beginPath(); ctx.moveTo(px, py); ctx.lineTo(sx, sy); ctx.stroke();
            }

            ctx.fillStyle = `rgba(220,225,255,${brightness})`;
            ctx.beginPath(); ctx.arc(sx, sy, size, 0, Math.PI * 2); ctx.fill();
        }

        _sceneAnimId = requestAnimationFrame(draw);
    }
    draw();
});
