window._registerScene("parkour", function startParkour(ctx, config) {
    const W = 1920, H = 1080;
    const seed = config.seed || 42;
    const baseSpeed = config.scroll_speed || 5;
    const bMinH = config.building_min_h || 200;
    const bMaxH = config.building_max_h || 450;
    let t = 0;

    function rng(s) { s = Math.sin(s * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); }

    // --- Sky / day-night ---
    let timeOfDay = 0.4; // start daytime

    // --- Parallax background buildings ---
    const bgBuildings = [];
    for (let i = 0; i < 25; i++) {
        bgBuildings.push({ x: i * 160, w: 80 + rng(seed + i * 7) * 100, h: 120 + rng(seed + i * 11) * 250 });
    }
    const mgBuildings = [];
    for (let i = 0; i < 20; i++) {
        mgBuildings.push({ x: i * 200, w: 100 + rng(seed + i * 13) * 120, h: 180 + rng(seed + i * 17) * 200 });
    }

    // --- Foreground buildings (the rooftops the runner runs on) ---
    const buildings = [];
    let nextBuildingX = 0;
    let bSeed = 0;

    function spawnBuilding() {
        const w = 200 + rng(seed + bSeed * 31) * 300;
        const h = bMinH + rng(seed + bSeed * 37) * (bMaxH - bMinH);
        const gap = 40 + rng(seed + bSeed * 41) * 80; // gap before this building
        const x = nextBuildingX + (buildings.length === 0 ? 0 : gap);
        // Rooftop obstacles
        const obstacles = [];
        const obsCount = Math.floor(rng(seed + bSeed * 43) * 3);
        for (let i = 0; i < obsCount; i++) {
            const ox = 60 + rng(seed + bSeed * 47 + i * 53) * (w - 120);
            const ow = 20 + rng(seed + bSeed * 59 + i * 61) * 30;
            const oh = 25 + rng(seed + bSeed * 67 + i * 71) * 35;
            const type = rng(seed + bSeed * 73 + i * 79) < 0.5 ? "vent" : "crate";
            obstacles.push({ ox, ow, oh, type });
        }
        buildings.push({ x, w, h, obstacles });
        nextBuildingX = x + w;
        bSeed++;
    }
    // Pre-fill screen
    while (nextBuildingX < W + 600) spawnBuilding();

    // --- Runner state ---
    const RUNNER_X = 350; // fixed screen X
    const GRAVITY = 0.6;
    const JUMP_VEL = -14;
    let runnerY = 0; // set per frame to building top
    let vy = 0;
    let onGround = true;
    let jumping = false;
    let falling = false;
    let runFrame = 0;
    let score = 0;
    let highScore = 0;
    let deadTimer = 0;
    let dustParticles = [];
    let scrollX = 0;

    // --- Birds ---
    const birds = [];
    let birdTimer = 8 + rng(seed * 97) * 15;

    // --- AI ---
    const AI_LOOKAHEAD = 180;
    const AI_REACTION = 0.12; // seconds of delay
    let aiJumpQueued = false;
    let aiReactionTimer = 0;

    function getGroundAt(sx) {
        // Returns the Y of the building top at world-x = sx, or null if gap
        for (const b of buildings) {
            if (sx >= b.x && sx < b.x + b.w) return H - b.h;
        }
        return null;
    }

    function getObstacleAt(sx) {
        for (const b of buildings) {
            if (sx >= b.x && sx < b.x + b.w) {
                for (const o of b.obstacles) {
                    const absOx = b.x + o.ox;
                    if (sx >= absOx && sx < absOx + o.ow) return { y: (H - b.h) - o.oh, h: o.oh };
                }
            }
        }
        return null;
    }

    function draw() {
        t += 0.016;
        const speed = deadTimer > 0 ? 0 : baseSpeed;

        // --- Scroll ---
        scrollX += speed;
        timeOfDay = (timeOfDay + 0.00003) % 1.0;

        // Spawn buildings as needed
        while (nextBuildingX - scrollX < W + 400) spawnBuilding();
        // Cull off-screen buildings
        while (buildings.length > 0 && buildings[0].x + buildings[0].w < scrollX - 100) buildings.shift();

        // --- Sky ---
        const tod = timeOfDay;
        let skyTop, skyBot;
        if (tod < 0.25) { skyTop = "#06081a"; skyBot = "#101830"; }
        else if (tod < 0.35) {
            const f = (tod - 0.25) / 0.1;
            skyTop = `rgb(${6 + f * 60},${8 + f * 50},${26 + f * 80})`; skyBot = `rgb(${16 + f * 160},${24 + f * 80},${48 + f * 80})`;
        } else if (tod < 0.7) { skyTop = "#1a2a50"; skyBot = "#506888"; }
        else if (tod < 0.8) {
            const f = (tod - 0.7) / 0.1;
            skyTop = `rgb(${26 + f * 50},${42 - f * 30},${80 - f * 50})`; skyBot = `rgb(${80 + f * 100},${104 - f * 60},${136 - f * 100})`;
        } else { skyTop = "#06081a"; skyBot = "#101830"; }

        const sky = ctx.createLinearGradient(0, 0, 0, H);
        sky.addColorStop(0, skyTop); sky.addColorStop(1, skyBot);
        ctx.fillStyle = sky;
        ctx.fillRect(0, 0, W, H);

        // Stars at night
        if (tod < 0.25 || tod > 0.8) {
            for (let i = 0; i < 60; i++) {
                const sx = rng(seed + i * 101) * W;
                const sy = rng(seed + i * 103) * H * 0.4;
                const bright = 0.3 + Math.sin(t * (0.5 + rng(seed + i * 107) * 2)) * 0.3;
                ctx.fillStyle = `rgba(255,255,255,${bright})`;
                ctx.fillRect(sx, sy, 2, 2);
            }
        }

        // --- Background buildings (far) ---
        const bgScroll = scrollX * 0.08;
        const isNight = tod < 0.25 || tod > 0.8;
        ctx.fillStyle = isNight ? "#0a0e1e" : "#1a2040";
        for (const b of bgBuildings) {
            const bx = ((b.x - bgScroll) % 4000 + 4000) % 4000 - 200;
            ctx.fillRect(bx, H - b.h - 50, b.w, b.h + 50);
            // Windows
            if (isNight) {
                for (let wy = H - b.h - 30; wy < H - 60; wy += 30) {
                    for (let wx = bx + 10; wx < bx + b.w - 10; wx += 22) {
                        if (rng(wx * 0.01 + wy * 0.01 + seed) > 0.5) {
                            ctx.fillStyle = `rgba(255,220,120,${0.15 + rng(wx + wy) * 0.15})`;
                            ctx.fillRect(wx, wy, 10, 14);
                        }
                    }
                }
                ctx.fillStyle = "#0a0e1e";
            }
        }

        // --- Mid-ground buildings ---
        const mgScroll = scrollX * 0.25;
        ctx.fillStyle = isNight ? "#0e1228" : "#253050";
        for (const b of mgBuildings) {
            const bx = ((b.x - mgScroll) % 4000 + 4000) % 4000 - 200;
            ctx.fillRect(bx, H - b.h - 20, b.w, b.h + 20);
            if (isNight) {
                for (let wy = H - b.h; wy < H - 30; wy += 26) {
                    for (let wx = bx + 8; wx < bx + b.w - 8; wx += 20) {
                        if (rng(wx * 0.02 + wy * 0.02 + seed + 99) > 0.45) {
                            ctx.fillStyle = `rgba(255,230,140,${0.1 + rng(wx + wy + 1) * 0.2})`;
                            ctx.fillRect(wx, wy, 8, 12);
                        }
                    }
                }
                ctx.fillStyle = "#0e1228";
            }
        }

        // --- Foreground buildings (rooftops) ---
        for (const b of buildings) {
            const bx = b.x - scrollX;
            if (bx > W + 50 || bx + b.w < -50) continue;
            const by = H - b.h;

            // Building body
            ctx.fillStyle = isNight ? "#141828" : "#2a3050";
            ctx.fillRect(bx, by, b.w, b.h);

            // Rooftop edge
            ctx.fillStyle = isNight ? "#1e2440" : "#3a4568";
            ctx.fillRect(bx, by, b.w, 6);

            // Building side detail (vertical lines)
            ctx.strokeStyle = isNight ? "rgba(30,40,60,0.5)" : "rgba(50,60,80,0.3)";
            ctx.lineWidth = 1;
            for (let lx = bx + 40; lx < bx + b.w - 10; lx += 50) {
                ctx.beginPath(); ctx.moveTo(lx, by + 6); ctx.lineTo(lx, H); ctx.stroke();
            }

            // Windows
            for (let wy = by + 30; wy < H - 20; wy += 32) {
                for (let wx = bx + 15; wx < bx + b.w - 15; wx += 40) {
                    if (rng(wx * 0.03 + wy * 0.03 + seed + b.x) > 0.4) {
                        ctx.fillStyle = isNight ? `rgba(255,220,100,${0.15 + rng(wx + wy + b.x) * 0.25})` : "rgba(140,170,200,0.2)";
                        ctx.fillRect(wx, wy, 16, 20);
                    }
                }
            }

            // Obstacles
            for (const o of b.obstacles) {
                const ox = bx + o.ox;
                const oy = by - o.oh;
                if (o.type === "vent") {
                    ctx.fillStyle = isNight ? "#252a3e" : "#404860";
                    ctx.fillRect(ox, oy, o.ow, o.oh);
                    // Vent slats
                    ctx.strokeStyle = isNight ? "#1a1e30" : "#303848";
                    ctx.lineWidth = 1;
                    for (let sy = oy + 5; sy < oy + o.oh; sy += 6) {
                        ctx.beginPath(); ctx.moveTo(ox + 2, sy); ctx.lineTo(ox + o.ow - 2, sy); ctx.stroke();
                    }
                } else {
                    ctx.fillStyle = isNight ? "#2a2218" : "#6a5838";
                    ctx.fillRect(ox, oy, o.ow, o.oh);
                    // Crate cross
                    ctx.strokeStyle = isNight ? "#1e1a10" : "#504228";
                    ctx.lineWidth = 1;
                    ctx.beginPath(); ctx.moveTo(ox, oy); ctx.lineTo(ox + o.ow, oy + o.oh); ctx.stroke();
                    ctx.beginPath(); ctx.moveTo(ox + o.ow, oy); ctx.lineTo(ox, oy + o.oh); ctx.stroke();
                }
            }
        }

        // --- Runner physics ---
        if (deadTimer > 0) {
            deadTimer -= 0.016;
            if (deadTimer <= 0) {
                // Respawn
                vy = 0; onGround = true; jumping = false; falling = false;
                score = 0;
            }
            // Draw falling runner
            ctx.save();
            ctx.globalAlpha = Math.max(0, deadTimer / 1.5);
            drawRunner(RUNNER_X, runnerY, 0, true);
            ctx.restore();
        } else {
            const worldX = scrollX + RUNNER_X;
            const ground = getGroundAt(worldX);

            // AI decision: look ahead for gaps and obstacles
            if (onGround) {
                const lookX = worldX + AI_LOOKAHEAD;
                const futureGround = getGroundAt(lookX);
                const obs = getObstacleAt(lookX);

                let shouldJump = false;
                if (futureGround === null) shouldJump = true; // gap ahead
                if (obs) shouldJump = true; // obstacle ahead

                if (shouldJump && !aiJumpQueued) {
                    aiJumpQueued = true;
                    aiReactionTimer = AI_REACTION + rng(t * 100) * 0.06; // slight randomness
                }

                if (aiJumpQueued) {
                    aiReactionTimer -= 0.016;
                    if (aiReactionTimer <= 0) {
                        vy = JUMP_VEL;
                        onGround = false;
                        jumping = true;
                        aiJumpQueued = false;
                        // Dust on takeoff
                        for (let i = 0; i < 5; i++) {
                            dustParticles.push({
                                x: RUNNER_X + (Math.random() - 0.5) * 20,
                                y: runnerY,
                                vx: (Math.random() - 0.5) * 3 - 1,
                                vy: -Math.random() * 2,
                                life: 0.3 + Math.random() * 0.3,
                                size: 3 + Math.random() * 4,
                            });
                        }
                    }
                }
            }

            if (!onGround) {
                vy += GRAVITY;
                runnerY += vy;
            }

            if (ground !== null && !onGround && vy >= 0 && runnerY >= ground) {
                runnerY = ground;
                vy = 0;
                onGround = true;
                jumping = false;
                // Landing dust
                for (let i = 0; i < 4; i++) {
                    dustParticles.push({
                        x: RUNNER_X + (Math.random() - 0.5) * 16,
                        y: runnerY,
                        vx: (Math.random() - 0.5) * 4,
                        vy: -Math.random() * 1.5,
                        life: 0.2 + Math.random() * 0.2,
                        size: 2 + Math.random() * 3,
                    });
                }
            } else if (ground !== null && onGround) {
                runnerY = ground; // stay on building top
            }

            // Fell off screen
            if (runnerY > H + 50) {
                deadTimer = 2.0;
                if (score > highScore) highScore = score;
                runnerY = H + 100;
            }

            // Gap detection — if on ground but ground vanished, start falling
            if (onGround && ground === null) {
                onGround = false;
            }

            // Obstacle collision
            const obs = getObstacleAt(worldX);
            if (obs && onGround && runnerY >= obs.y) {
                // Hit obstacle — stumble off
                vy = -6;
                onGround = false;
                falling = true;
            }

            score += speed * 0.1;
            runFrame += speed * 0.3;

            drawRunner(RUNNER_X, runnerY, onGround ? runFrame : 0, falling);
        }

        // --- Dust particles ---
        for (let i = dustParticles.length - 1; i >= 0; i--) {
            const p = dustParticles[i];
            p.x += p.vx; p.y += p.vy; p.vy += 0.05; p.life -= 0.016;
            ctx.fillStyle = `rgba(180,170,150,${p.life * 1.5})`;
            ctx.beginPath(); ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2); ctx.fill();
            if (p.life <= 0) dustParticles.splice(i, 1);
        }

        // --- Birds ---
        birdTimer -= 0.016;
        if (birdTimer <= 0) {
            const by = 50 + Math.random() * 200;
            const count = 3 + Math.floor(Math.random() * 5);
            for (let i = 0; i < count; i++) {
                birds.push({
                    x: W + 30 + i * (20 + Math.random() * 15),
                    y: by + (Math.random() - 0.5) * 40,
                    vx: -(1.5 + Math.random() * 1.5),
                    wing: Math.random() * Math.PI * 2,
                });
            }
            birdTimer = 10 + Math.random() * 20;
        }
        for (let i = birds.length - 1; i >= 0; i--) {
            const b = birds[i];
            b.x += b.vx; b.wing += 0.08;
            const wingY = Math.sin(b.wing) * 4;
            ctx.strokeStyle = isNight ? "rgba(150,150,180,0.5)" : "rgba(40,40,50,0.6)";
            ctx.lineWidth = 2;
            ctx.beginPath();
            ctx.moveTo(b.x - 6, b.y + wingY); ctx.lineTo(b.x, b.y); ctx.lineTo(b.x + 6, b.y + wingY);
            ctx.stroke();
            if (b.x < -20) birds.splice(i, 1);
        }

        // --- Score ---
        const displayScore = Math.floor(score);
        const displayHigh = Math.floor(highScore);
        ctx.font = "bold 28px monospace";
        ctx.textAlign = "right";
        if (highScore > 0) {
            ctx.fillStyle = "rgba(255,255,255,0.3)";
            ctx.fillText(`HI ${String(displayHigh).padStart(5, "0")}`, W - 40, 50);
        }
        ctx.fillStyle = "rgba(255,255,255,0.7)";
        ctx.fillText(String(displayScore).padStart(5, "0"), W - 40, 82);

        _sceneAnimId = requestAnimationFrame(draw);
    }

    // --- Draw pixel art runner ---
    function drawRunner(x, y, frame, isFalling) {
        const P = 4; // pixel scale

        function px(bx, by, w, h, color) {
            ctx.fillStyle = color;
            ctx.fillRect(x + bx * P, y + by * P, w * P, h * P);
        }

        // Colors
        const hair = "#2a1a0e";
        const skin = "#d4a574";
        const shirt = "#e04040";
        const pants = "#2840a0";
        const shoes = "#1a1a1a";

        const legAnim = onGround ? Math.sin(frame * 0.5) : 0;
        const armAnim = onGround ? Math.sin(frame * 0.5 + Math.PI) : 0;

        if (isFalling) {
            // Tumbling pose
            const rot = t * 8;
            ctx.save();
            ctx.translate(x, y - P * 6);
            ctx.rotate(rot);
            // Simplified tumble body
            ctx.fillStyle = shirt;
            ctx.fillRect(-P * 2, -P * 3, P * 4, P * 4);
            ctx.fillStyle = skin;
            ctx.fillRect(-P * 1.5, -P * 5, P * 3, P * 3);
            ctx.fillStyle = pants;
            ctx.fillRect(-P * 2, P * 1, P * 4, P * 2);
            ctx.restore();
            return;
        }

        // Offset: character is drawn above ground (y = ground surface)
        const baseY = -14; // top of character relative to feet

        // Hair
        px(-2, baseY, 4, 2, hair);
        // Head
        px(-2, baseY + 2, 4, 3, skin);
        // Eyes
        px(-1, baseY + 3, 1, 1, "#222");
        // Body / shirt
        px(-2, baseY + 5, 4, 4, shirt);
        // Arms (animated)
        const armBack = Math.floor(armAnim * 1.5);
        const armFront = -armBack;
        px(-3, baseY + 5 + armBack, 1, 3, shirt);
        px(2, baseY + 5 + armFront, 1, 3, shirt);
        // Hands
        px(-3, baseY + 8 + armBack, 1, 1, skin);
        px(2, baseY + 8 + armFront, 1, 1, skin);
        // Pants
        px(-2, baseY + 9, 4, 2, pants);
        // Legs (animated)
        const legBack = Math.floor(legAnim * 2);
        const legFront = -legBack;
        px(-2, baseY + 11, 2, 2 + legBack, pants);
        px(0, baseY + 11, 2, 2 + legFront, pants);
        // Shoes
        px(-2, baseY + 13 + Math.max(0, legBack), 2, 1, shoes);
        px(0, baseY + 13 + Math.max(0, legFront), 2, 1, shoes);

        if (jumping && !onGround && vy < 0) {
            // Cape/trail effect while ascending
            ctx.fillStyle = "rgba(255,80,80,0.2)";
            ctx.fillRect(x - P * 3, y + (baseY + 5) * P, P, P * 4);
        }
    }

    draw();
});
