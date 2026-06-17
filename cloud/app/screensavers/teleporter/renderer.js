window._registerScene("teleporter", function startTeleporter(ctx, config) {
    const W = 1920, H = 1080;
    const seed = config.seed || 42;
    let t = 0;
    const P = 4; // pixel art scale
    let rngCounter = 0;

    function rng(s) { s = Math.sin(s * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); }
    function rand() { return rng(seed + (rngCounter++)); }

    // --- Special characters (fixed look) ---
    const specials = [
        { name: "santa",     skin: "#e0b090", hair: "#f0f0f0", shirt: "#cc2020", pants: "#cc2020", shoes: "#2a1a1a", extra: "santa",     accessories: [] },
        { name: "robot",     skin: "#a0a0b0", hair: "#808090", shirt: "#707880", pants: "#606870", shoes: "#505060", extra: "antenna",    accessories: [] },
        { name: "astronaut", skin: "#d4a574", hair: "#5a3a20", shirt: "#e8e8f0", pants: "#e0e0e8", shoes: "#888",    extra: "helmet",    accessories: [] },
        { name: "wizard",    skin: "#dbb896", hair: "#8a8a8a", shirt: "#6020a0", pants: "#501888", shoes: "#3a2a1a", extra: "wizardhat", accessories: [] },
        { name: "pirate",    skin: "#c49264", hair: "#1a1a1a", shirt: "#e8e8e0", pants: "#2a2a2a", shoes: "#3a2a1a", extra: "pirate",    accessories: [] },
        { name: "ninja",     skin: "#d4a574", hair: "#1a1a1a", shirt: "#1a1a1a", pants: "#1a1a1a", shoes: "#1a1a1a", extra: "ninja",     accessories: [] },
        { name: "king",      skin: "#dbb896", hair: "#6a4a2a", shirt: "#8020c0", pants: "#6018a0", shoes: "#d4a020", extra: "crown",     accessories: [] },
        { name: "alien",     skin: "#80e080", hair: "#40a040", shirt: "#404060", pants: "#303050", shoes: "#404060", extra: "alien",     accessories: [] },
        { name: "vampire",   skin: "#e8dcd0", hair: "#1a1a1a", shirt: "#1a1a1a", pants: "#1a1a1a", shoes: "#1a1a1a", extra: "vampire",   accessories: [] },
        { name: "cowboy",    skin: "#c49264", hair: "#5a3a1a", shirt: "#c08030", pants: "#4060a0", shoes: "#5a3a1a", extra: "cowboy",    accessories: [] },
    ];

    // --- Randomizable parts for non-special characters ---
    const skinTones = ["#f5d0b0","#e8c098","#d4a574","#c49264","#b07848","#8a5a30","#6a4020","#dbb896","#e0c8a8"];
    const hairColors = ["#1a1a1a","#3a2a1a","#5a3a1a","#6a4a2a","#8a6a3a","#c0a060","#f0e0a0","#a02020","#e05020","#e020e0","#2060e0","#20c040","#f0f0f0","#808080"];
    const shirtColors = ["#e03030","#e06020","#e0c020","#20c040","#2080e0","#6020a0","#e020a0","#1a1a1a","#e8e8e8","#4080a0","#a04020","#208060","#c06080","#f8f8f0","#e8c820"];
    const pantsColors = ["#2a2a3a","#3a3a2a","#1a2a5a","#5a2a1a","#2a2a2a","#4a4a5a","#c8a860","#303060","#e0e0e8","#3a5a3a"];
    const shoeColors = ["#1a1a1a","#3a2a1a","#5a4030","#e0e0e0","#888","#505060","#8a6a40"];
    const hatOptions = [null, null, null, "hardhat", "chefhat", "beanie", "cap", "tophat"];
    const accessoryOptions = [null, null, null, null, "glasses", "sunglasses", "tie", "bowtie", "scarf", "headband", "camera", "stethoscope", "backpack"];

    // --- Destinations for display screens ---
    const DESTINATIONS = [
        "MARS COLONY 7", "SECTOR 9-B", "LUNA STATION", "KEPLER-442b",
        "TITAN OUTPOST", "PROXIMA RELAY", "ANDROMEDA ARM", "EUROPA BASE",
        "CERES DEPOT", "OLYMPUS MONS", "DEEP SPACE 4", "ORION NEBULA",
        "VEGA PRIME", "ARCTURUS III", "PLUTO RESEARCH", "GANYMEDE PORT",
        "TRITON NORTH", "ASTEROID BELT", "CENTAURI HUB", "NEBULA CROSSING",
    ];

    // --- Operator palette (always visible at console) ---
    const operatorPal = {
        name: "operator", skin: "#dbb896", hair: "#3a2a1a",
        shirt: "#2060a0", pants: "#2a2a3a", shoes: "#1a1a1a",
        extra: "cap", accessories: [],
    };

    function generateRandomChar() {
        return {
            name: "random",
            skin: skinTones[Math.floor(rand() * skinTones.length)],
            hair: hairColors[Math.floor(rand() * hairColors.length)],
            shirt: shirtColors[Math.floor(rand() * shirtColors.length)],
            pants: pantsColors[Math.floor(rand() * pantsColors.length)],
            shoes: shoeColors[Math.floor(rand() * shoeColors.length)],
            extra: hatOptions[Math.floor(rand() * hatOptions.length)],
            accessories: [accessoryOptions[Math.floor(rand() * accessoryOptions.length)]].filter(Boolean),
        };
    }

    // Capsule positions
    const capsuleW = 140, capsuleH = 240;
    const capsule1X = W * 0.35, capsule2X = W * 0.65;
    const capsuleY = H * 0.38;
    const charStandY = capsuleY + capsuleH - 30;
    const floorY = capsuleY + capsuleH + 20;

    // State machine
    let phase = "waiting";
    let phaseTimer = 1;
    let scanProgress = 0;
    let activeChars = [];
    let prevCharKeys = [];
    let useTwoCapsules = true;
    let particles = [];
    let padPulse = 0;

    // --- Cycle features (randomized each teleport cycle) ---
    let teleportMode = "simultaneous";
    let cycleFeatures = {};
    let cycleDestinations = ["", ""];

    function pickCycleFeatures() {
        const modeRoll = rand();
        if (modeRoll < 0.25) teleportMode = "single";
        else if (modeRoll < 0.60) teleportMode = "simultaneous";
        else teleportMode = "transfer";
        useTwoCapsules = teleportMode !== "single";

        cycleFeatures = {
            energyBeam:      rand() < 0.5,
            glitchScatter:   rand() < 0.4,
            glassReflection: rand() < 0.6,
            destDisplay:     rand() < 0.5,
            floorRings:      rand() < 0.5,
            malfunction:     rand() < 0.10,
            ambientShift:    rand() < 0.5,
            cablePulse:      rand() < 0.4,
        };
        cycleDestinations = [
            DESTINATIONS[Math.floor(rand() * DESTINATIONS.length)],
            DESTINATIONS[Math.floor(rand() * DESTINATIONS.length)],
        ];
    }

    function pickChars() {
        const count = teleportMode === "single" ? 1 : (teleportMode === "transfer" ? 1 : 2);
        const chars = [];
        const keys = [];
        for (let i = 0; i < count; i++) {
            let c, key;
            const attempts = 20;
            for (let a = 0; a < attempts; a++) {
                if (rand() < 0.25) {
                    const idx = Math.floor(rand() * specials.length);
                    c = { ...specials[idx], accessories: [] };
                    key = c.name;
                } else {
                    c = generateRandomChar();
                    key = `${c.skin}_${c.shirt}_${c.extra}`;
                }
                if (!prevCharKeys.includes(key) && !keys.includes(key)) break;
            }
            chars.push(c);
            keys.push(key);
        }
        prevCharKeys = keys;
        return chars;
    }

    // --- Malfunction palette ---
    function getMalfunctionPal(pal, progress) {
        if (!cycleFeatures.malfunction || progress > 0.7) return pal;
        return {
            ...pal,
            skin: progress < 0.3 ? "#60ff60" : pal.skin,
            shirt: progress < 0.5 ? "#ff2060" : pal.shirt,
            pants: progress < 0.4 ? "#2020ff" : pal.pants,
        };
    }

    // Draw pixel art character
    function drawChar(x, y, pal, clipTop, clipBot) {
        const p = P;
        ctx.save();
        if (clipTop !== undefined) {
            ctx.beginPath();
            ctx.rect(x - 20 * p, y + clipTop * p, 40 * p, (clipBot - clipTop) * p);
            ctx.clip();
        }

        function px(bx, gy, w, h, color) {
            ctx.fillStyle = color;
            ctx.fillRect(x + bx * p, y + gy * p, w * p, h * p);
        }

        const acc = pal.accessories || [];
        const extra = pal.extra;

        // --- Hat/head extras drawn above ---
        if (extra === "hardhat") {
            px(-2.5, -12, 5, 2, "#e8c820"); px(-3, -10.5, 6, 1, "#d4b010");
        } else if (extra === "chefhat") {
            px(-1.5, -15, 3, 3, "#f8f8f0"); px(-2, -12, 4, 2, "#f0f0e8");
        } else if (extra === "beanie") {
            px(-2, -11, 4, 2, "#e03030"); px(-2.5, -10, 5, 1, "#c02020");
        } else if (extra === "cap") {
            px(-2, -11, 4, 1.5, "#2060e0"); px(-3, -10, 2, 0.8, "#2060e0");
        } else if (extra === "tophat") {
            px(-1.5, -15, 3, 4, "#1a1a1a"); px(-2.5, -11.5, 5, 1, "#1a1a1a");
        } else if (extra === "santa") {
            px(-2, -12, 4, 2, "#cc2020"); px(-1, -14, 2, 2, "#cc2020"); px(1, -14.5, 1, 1, "#f0f0f0");
            px(-2.5, -10.5, 5, 1, "#f0f0f0");
        } else if (extra === "antenna") {
            px(0, -14, 1, 4, "#808090"); px(-0.5, -15, 2, 1, "#60e060");
        } else if (extra === "helmet") {
            ctx.strokeStyle = "#d0d0e0"; ctx.lineWidth = p * 0.8;
            ctx.beginPath(); ctx.arc(x, y + (-7) * p, 3.5 * p, 0, Math.PI * 2); ctx.stroke();
            ctx.fillStyle = "rgba(180,200,240,0.15)";
            ctx.beginPath(); ctx.arc(x, y + (-7) * p, 3.5 * p, 0, Math.PI * 2); ctx.fill();
        } else if (extra === "wizardhat") {
            px(-2.5, -10.5, 5, 1, "#6020a0");
            px(-2, -12, 4, 2, "#6020a0"); px(-1, -14, 2, 2, "#7030b0"); px(0, -16, 1, 2, "#8040c0");
            px(-0.5, -16.5, 1, 1, "#f0e040");
        } else if (extra === "pirate") {
            px(-2, -11, 4, 1.5, "#1a1a1a"); px(-2.5, -10, 1, 1, "#f0f0f0");
            px(2, -7, 1.5, 0.5, "#1a1a1a");
        } else if (extra === "ninja") {
            // Mask wraps around head — drawn after head
        } else if (extra === "crown") {
            px(-2, -12, 4, 1, "#d4a020"); px(-2, -13, 1, 1, "#d4a020"); px(-0.5, -13.5, 1, 1.5, "#d4a020"); px(1, -13, 1, 1, "#d4a020");
            px(-1.5, -12.5, 0.5, 0.5, "#e04040"); px(0.5, -12.5, 0.5, 0.5, "#4040e0");
        } else if (extra === "alien") {
            px(-2.5, -11, 5, 1.5, pal.skin);
        } else if (extra === "cowboy") {
            px(-3, -11, 6, 1, "#8B6914"); px(-2, -12.5, 4, 2, "#8B6914");
        }

        // Hair
        if (extra !== "helmet" && extra !== "ninja") {
            px(-2, -10, 4, 2, pal.hair);
            px(-2.5, -9, 5, 1, pal.hair);
        }

        // Head
        px(-2, -8, 4, 4, pal.skin);

        // Ninja mask
        if (extra === "ninja") {
            px(-2, -10, 4, 2, "#1a1a1a");
            px(-2.5, -9, 5, 1, "#1a1a1a");
            px(-2, -5, 4, 1, "#1a1a1a");
        }

        // Eyes
        if (extra === "robot") {
            px(-1.5, -7, 1, 1, "#60e060"); px(0.5, -7, 1, 1, "#60e060");
        } else if (extra === "alien") {
            px(-1.5, -7, 1.2, 1.2, "#111"); px(0.5, -7, 1.2, 1.2, "#111");
        } else if (extra === "vampire") {
            px(-1, -7, 1, 1, "#cc2020"); px(1, -7, 1, 1, "#cc2020");
        } else {
            px(-1, -7, 1, 1, "#222"); px(1, -7, 1, 1, "#222");
        }

        // Accessories on face
        if (acc.includes("glasses")) {
            px(-2, -7.5, 1.5, 1, "rgba(80,80,80,0.6)"); px(0.5, -7.5, 1.5, 1, "rgba(80,80,80,0.6)");
            px(-0.5, -7.2, 1, 0.3, "#555");
        }
        if (acc.includes("sunglasses")) {
            px(-2, -7.5, 1.5, 1.2, "#1a1a1a"); px(0.5, -7.5, 1.5, 1.2, "#1a1a1a");
            px(-0.5, -7.2, 1, 0.3, "#1a1a1a");
        }

        // Vampire fangs
        if (extra === "vampire") {
            px(-1, -5, 0.5, 0.8, "#f0f0f0"); px(1, -5, 0.5, 0.8, "#f0f0f0");
        }
        // Santa beard
        if (extra === "santa") {
            px(-2, -5, 4, 2, "#f0f0f0"); px(-1.5, -3, 3, 1, "#e8e8e8");
        }

        // Body/shirt
        px(-2, -4, 4, 4, pal.shirt);

        // Tie / bowtie / scarf
        if (acc.includes("tie")) { px(-0.5, -4, 1, 3, "#cc2020"); }
        if (acc.includes("bowtie")) { px(-1, -4, 2, 0.8, "#cc2020"); }
        if (acc.includes("scarf")) { px(-2.5, -4.5, 5, 1, "#e06020"); px(2, -4, 1, 2, "#e06020"); }
        if (extra === "vampire") { px(-2.5, -4, 5, 0.5, "#3a0a0a"); px(-2.5, -4, 0.5, 4, "#3a0a0a"); px(2, -4, 0.5, 4, "#3a0a0a"); }

        // Stethoscope
        if (acc.includes("stethoscope")) { px(-1.5, -3, 1, 2, "#4080c0"); px(1.5, -3, 1, 2, "#4080c0"); }
        // Headband
        if (acc.includes("headband")) { px(-2.5, -8.5, 5, 0.5, "#e03030"); }
        // Camera
        if (acc.includes("camera")) { px(2, -2, 2, 2, "#2a2a2a"); px(2.5, -2.5, 1, 1, "#606060"); }
        // Backpack
        if (acc.includes("backpack")) { px(-3.5, -3, 1, 4, "#4a6a2a"); px(-3.5, -3, 1.5, 1, "#3a5a1a"); }

        // Arms
        px(-3, -3, 1, 3, pal.shirt);
        px(2, -3, 1, 3, pal.shirt);
        // Hands
        px(-3, 0, 1, 1, pal.skin);
        px(2, 0, 1, 1, pal.skin);
        // Pants
        px(-2, 0, 4, 2, pal.pants);
        // Legs
        px(-2, 2, 2, 2, pal.pants);
        px(0, 2, 2, 2, pal.pants);
        // Shoes
        px(-2, 4, 2, 1, pal.shoes);
        px(0, 4, 2, 1, pal.shoes);

        // Wizard staff
        if (extra === "wizardhat") { px(3, -6, 0.5, 8, "#6a4a2a"); px(2.5, -7, 1.5, 1, "#f0e040"); }
        // Pirate sword
        if (extra === "pirate") { px(2.5, -2, 0.5, 5, "#c0c0c0"); px(2, -2, 1.5, 0.5, "#8B6914"); }
        // Vampire cape tail
        if (extra === "vampire") { px(-3, 0, 1, 4, "#3a0a0a"); px(2, 0, 1, 4, "#3a0a0a"); }

        ctx.restore();
    }

    // Draw capsule
    function drawCapsule(cx, cy, glowAmount, statusColor) {
        const w = capsuleW, h = capsuleH, r = 30;

        ctx.fillStyle = "#3a3640";
        ctx.beginPath(); ctx.ellipse(cx, cy + h + 10, w * 0.7, 12, 0, 0, Math.PI * 2); ctx.fill();

        const ringGlow = ctx.createRadialGradient(cx, cy + h + 10, w * 0.3, cx, cy + h + 10, w * 0.8);
        ringGlow.addColorStop(0, `rgba(140,100,255,${glowAmount * 0.3})`);
        ringGlow.addColorStop(1, "transparent");
        ctx.fillStyle = ringGlow;
        ctx.beginPath(); ctx.ellipse(cx, cy + h + 10, w * 0.8, 15, 0, 0, Math.PI * 2); ctx.fill();

        const bodyGrad = ctx.createLinearGradient(cx - w / 2, 0, cx + w / 2, 0);
        bodyGrad.addColorStop(0, "#4a4650"); bodyGrad.addColorStop(0.2, "#5a5660");
        bodyGrad.addColorStop(0.5, "#6a6670"); bodyGrad.addColorStop(0.8, "#5a5660"); bodyGrad.addColorStop(1, "#4a4650");
        ctx.fillStyle = bodyGrad;
        ctx.beginPath();
        ctx.moveTo(cx - w/2+r, cy); ctx.lineTo(cx + w/2-r, cy);
        ctx.quadraticCurveTo(cx+w/2, cy, cx+w/2, cy+r); ctx.lineTo(cx+w/2, cy+h-r);
        ctx.quadraticCurveTo(cx+w/2, cy+h, cx+w/2-r, cy+h); ctx.lineTo(cx-w/2+r, cy+h);
        ctx.quadraticCurveTo(cx-w/2, cy+h, cx-w/2, cy+h-r); ctx.lineTo(cx-w/2, cy+r);
        ctx.quadraticCurveTo(cx-w/2, cy, cx-w/2+r, cy);
        ctx.closePath(); ctx.fill();

        ctx.fillStyle = `rgba(120,140,180,${0.06 + glowAmount * 0.04})`;
        ctx.fillRect(cx - w/2 + 12, cy + 15, w - 24, h - 25);

        const intGlow = ctx.createLinearGradient(0, cy + h, 0, cy);
        intGlow.addColorStop(0, `rgba(140,100,255,${glowAmount * 0.15})`);
        intGlow.addColorStop(0.5, `rgba(120,80,220,${glowAmount * 0.05})`);
        intGlow.addColorStop(1, "transparent");
        ctx.fillStyle = intGlow;
        ctx.fillRect(cx - w/2 + 12, cy + 15, w - 24, h - 25);

        // Glass reflection
        if (cycleFeatures.glassReflection) {
            const reflectX = cx - w/4 + Math.sin(t * 0.5) * 8;
            const grad = ctx.createLinearGradient(reflectX, cy + 20, reflectX + 20, cy + h - 40);
            grad.addColorStop(0, "rgba(255,255,255,0)");
            grad.addColorStop(0.3, "rgba(255,255,255,0.06)");
            grad.addColorStop(0.7, "rgba(255,255,255,0.03)");
            grad.addColorStop(1, "rgba(255,255,255,0)");
            ctx.fillStyle = grad;
            ctx.fillRect(reflectX, cy + 20, 18, h - 40);
        }

        ctx.strokeStyle = "rgba(160,155,170,0.4)"; ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(cx-w/2+r, cy); ctx.lineTo(cx+w/2-r, cy);
        ctx.quadraticCurveTo(cx+w/2, cy, cx+w/2, cy+r); ctx.lineTo(cx+w/2, cy+h-r);
        ctx.quadraticCurveTo(cx+w/2, cy+h, cx+w/2-r, cy+h); ctx.lineTo(cx-w/2+r, cy+h);
        ctx.quadraticCurveTo(cx-w/2, cy+h, cx-w/2, cy+h-r); ctx.lineTo(cx-w/2, cy+r);
        ctx.quadraticCurveTo(cx-w/2, cy, cx-w/2+r, cy);
        ctx.closePath(); ctx.stroke();

        ctx.fillStyle = statusColor;
        ctx.beginPath(); ctx.arc(cx, cy + 8, 4, 0, Math.PI * 2); ctx.fill();
        const sg = ctx.createRadialGradient(cx, cy + 8, 0, cx, cy + 8, 15);
        sg.addColorStop(0, statusColor.replace(")", ",0.3)").replace("rgb", "rgba"));
        sg.addColorStop(1, "transparent");
        ctx.fillStyle = sg;
        ctx.beginPath(); ctx.arc(cx, cy + 8, 15, 0, Math.PI * 2); ctx.fill();
    }

    // --- Energy beam scan line ---
    function drawEnergyBeam(cx, progress, direction) {
        if (!cycleFeatures.energyBeam) return;
        const beamY = direction === "down"
            ? capsuleY + 15 + progress * (capsuleH - 20)
            : capsuleY + capsuleH - 5 - progress * (capsuleH - 20);
        ctx.fillStyle = "rgba(180,220,255,0.9)";
        ctx.fillRect(cx - capsuleW/2 + 15, beamY - 1, capsuleW - 30, 2);
        const g = ctx.createLinearGradient(0, beamY - 20, 0, beamY + 20);
        g.addColorStop(0, "transparent");
        g.addColorStop(0.5, "rgba(100,180,255,0.25)");
        g.addColorStop(1, "transparent");
        ctx.fillStyle = g;
        ctx.fillRect(cx - capsuleW/2 + 10, beamY - 20, capsuleW - 20, 40);
    }

    // --- Glitch/pixel scatter ---
    function drawGlitchEffect(cx, cy, pal, progress, isMaterializing) {
        if (!cycleFeatures.glitchScatter) return;
        const intensity = isMaterializing ? (1 - progress) : progress;
        if (intensity < 0.05) return;
        const count = Math.floor(intensity * 12);
        const colors = [pal.skin, pal.shirt, pal.pants, pal.hair];
        for (let i = 0; i < count; i++) {
            const ox = (Math.random() - 0.5) * intensity * 100;
            const oy = (Math.random() - 0.5) * intensity * 80;
            ctx.globalAlpha = 0.5 * intensity;
            ctx.fillStyle = colors[Math.floor(Math.random() * colors.length)];
            ctx.fillRect(cx + ox, cy - 20 + oy, P * 2, P * 2);
        }
        ctx.globalAlpha = 1;
    }

    // --- Destination display ---
    function drawDestinationDisplay(cx, text) {
        if (!cycleFeatures.destDisplay) return;
        const dx = cx - 60, dy = capsuleY - 50;
        ctx.fillStyle = "#0a0818";
        ctx.fillRect(dx, dy, 120, 28);
        ctx.strokeStyle = "rgba(80,60,120,0.4)";
        ctx.lineWidth = 1;
        ctx.strokeRect(dx, dy, 120, 28);
        ctx.fillStyle = "rgba(80,220,180,0.8)";
        ctx.font = "11px monospace";
        ctx.textAlign = "center";
        ctx.fillText(text, cx, dy + 18);
        ctx.textAlign = "start";
        const sy = dy + ((t * 30) % 28);
        ctx.fillStyle = "rgba(80,220,180,0.08)";
        ctx.fillRect(dx + 2, sy, 116, 2);
    }

    // --- Floor pad concentric rings ---
    function drawFloorRings(cx) {
        if (!cycleFeatures.floorRings) return;
        if (phase === "waiting" || phase === "idle") return;
        for (let i = 0; i < 4; i++) {
            const radius = 20 + i * 20 + ((padPulse * 40 + i * 15) % 80);
            const alpha = 0.15 - i * 0.03;
            if (alpha <= 0) continue;
            ctx.strokeStyle = `rgba(140,100,255,${alpha})`;
            ctx.lineWidth = 2;
            ctx.beginPath();
            ctx.ellipse(cx, floorY + 10, radius, radius * 0.25, 0, 0, Math.PI * 2);
            ctx.stroke();
        }
    }

    // --- Window with starfield ---
    const windowStars = [];
    for (let i = 0; i < 40; i++) {
        windowStars.push({
            x: rng(seed + 500 + i * 3), y: rng(seed + 500 + i * 7),
            size: 0.5 + rng(seed + 500 + i * 11) * 1.5,
            twinklePhase: rng(seed + 500 + i * 13) * Math.PI * 2,
        });
    }

    function drawWindow() {
        const wx = W * 0.5 - 100, wy = 60, ww = 200, wh = 80;
        ctx.fillStyle = "#2a2438";
        ctx.fillRect(wx - 4, wy - 4, ww + 8, wh + 8);
        ctx.fillStyle = "#04020a";
        ctx.fillRect(wx, wy, ww, wh);
        ctx.save();
        ctx.beginPath(); ctx.rect(wx, wy, ww, wh); ctx.clip();
        for (const s of windowStars) {
            const alpha = 0.4 + Math.sin(t * 0.8 + s.twinklePhase) * 0.3;
            ctx.fillStyle = `rgba(200,210,240,${alpha})`;
            ctx.beginPath();
            ctx.arc(wx + s.x * ww, wy + s.y * wh, s.size, 0, Math.PI * 2);
            ctx.fill();
        }
        ctx.restore();
    }

    // --- Cables from consoles to capsules ---
    const cablePaths = [
        [{x: 250, y: capsuleY - 90}, {x: 250, y: 45}, {x: capsule1X, y: 45}, {x: capsule1X, y: capsuleY}],
        [{x: 850, y: capsuleY - 90}, {x: 850, y: 35}, {x: W * 0.5, y: 35}],
        [{x: 1450, y: capsuleY - 90}, {x: 1450, y: 45}, {x: capsule2X, y: 45}, {x: capsule2X, y: capsuleY}],
    ];

    function drawCables() {
        if (!cycleFeatures.cablePulse) return;
        for (const path of cablePaths) {
            ctx.strokeStyle = "rgba(60,50,80,0.4)";
            ctx.lineWidth = 3;
            ctx.beginPath();
            ctx.moveTo(path[0].x, path[0].y);
            for (let i = 1; i < path.length; i++) ctx.lineTo(path[i].x, path[i].y);
            ctx.stroke();

            if (phase !== "waiting" && phase !== "idle") {
                for (let p = 0; p < 3; p++) {
                    const progress = ((t * 0.5 + p / 3) % 1);
                    const segIdx = Math.floor(progress * (path.length - 1));
                    const segT = (progress * (path.length - 1)) - segIdx;
                    const nextIdx = Math.min(segIdx + 1, path.length - 1);
                    const px = path[segIdx].x + (path[nextIdx].x - path[segIdx].x) * segT;
                    const py = path[segIdx].y + (path[nextIdx].y - path[segIdx].y) * segT;
                    ctx.fillStyle = "rgba(140,100,255,0.7)";
                    ctx.beginPath(); ctx.arc(px, py, 4, 0, Math.PI * 2); ctx.fill();
                    const pg = ctx.createRadialGradient(px, py, 0, px, py, 12);
                    pg.addColorStop(0, "rgba(140,100,255,0.2)"); pg.addColorStop(1, "transparent");
                    ctx.fillStyle = pg;
                    ctx.beginPath(); ctx.arc(px, py, 12, 0, Math.PI * 2); ctx.fill();
                }
            }
        }
    }

    // Dust motes
    const dustMotes = [];
    for (let i = 0; i < 20; i++) {
        dustMotes.push({
            x: rng(seed + i * 41) * W, y: rng(seed + i * 43) * H,
            vy: -0.1 - rng(seed + i * 47) * 0.2, vx: (rng(seed + i * 51) - 0.5) * 0.3,
            size: 1 + rng(seed + i * 53) * 1.5, alpha: 0.1 + rng(seed + i * 57) * 0.15,
        });
    }

    function drawRoom() {
        // Floor
        ctx.fillStyle = "#1a1428";
        ctx.fillRect(0, floorY, W, H - floorY);
        ctx.strokeStyle = "rgba(60,50,80,0.12)"; ctx.lineWidth = 1;
        for (let x = 0; x < W; x += P * 8) { ctx.beginPath(); ctx.moveTo(x, floorY); ctx.lineTo(x, H); ctx.stroke(); }
        for (let y = floorY; y < H; y += P * 8) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }

        const glowAmt = (phase === "materializing" || phase === "dematerializing" || phase === "transferring") ? 0.12 : 0.03;
        for (const cx of [capsule1X, capsule2X]) {
            const flRefl = ctx.createRadialGradient(cx, floorY + 15, 10, cx, floorY + 15, 100);
            flRefl.addColorStop(0, `rgba(120,80,220,${glowAmt})`); flRefl.addColorStop(1, "transparent");
            ctx.fillStyle = flRefl; ctx.fillRect(cx - 100, floorY, 200, 50);
        }

        // Ceiling / wall
        ctx.fillStyle = "#0e0a18"; ctx.fillRect(0, 0, W, capsuleY - 60);
        for (let x = 0; x < W; x += 200) {
            ctx.strokeStyle = "rgba(80,60,120,0.2)"; ctx.lineWidth = 2;
            ctx.strokeRect(x + 20, 50, 160, capsuleY - 160);
        }

        // Window
        drawWindow();

        // Cables
        drawCables();

        ctx.fillStyle = "#12101e"; ctx.fillRect(0, capsuleY - 60, W, 6);

        // Consoles
        for (let i = 0; i < 3; i++) {
            const cx = 250 + i * 600, cy = capsuleY - 140;
            ctx.fillStyle = "#1a1428"; ctx.fillRect(cx - 40, cy, 80, 50);
            ctx.strokeStyle = "rgba(100,80,140,0.3)"; ctx.lineWidth = 1; ctx.strokeRect(cx - 40, cy, 80, 50);

            // LEDs
            for (let j = 0; j < 4; j++) {
                const on = Math.sin(t * 2 + i * 1.5 + j * 0.8) > 0;
                ctx.fillStyle = on ? `hsl(${120 + j * 60}, 70%, 50%)` : "#1e1830";
                ctx.fillRect(cx - 25 + j * 16, cy + 10, P * 2, P * 2);
                if (on) {
                    const lg = ctx.createRadialGradient(cx-25+j*16+P, cy+10+P, 0, cx-25+j*16+P, cy+10+P, 12);
                    lg.addColorStop(0, `hsla(${120+j*60}, 70%, 50%, 0.15)`); lg.addColorStop(1, "transparent");
                    ctx.fillStyle = lg; ctx.fillRect(cx-25+j*16-8, cy+10-8, 24, 24);
                }
            }

            // Console screen — interactive during teleportation
            if (phase === "materializing" || phase === "dematerializing" || phase === "transferring") {
                ctx.fillStyle = "rgba(80,200,180,0.15)";
                ctx.fillRect(cx - 30, cy + 25, 60, 15);
                ctx.fillStyle = "rgba(80,220,180,0.4)";
                ctx.fillRect(cx - 30, cy + 25, 60 * scanProgress, 15);
                ctx.strokeStyle = "rgba(80,220,180,0.5)";
                ctx.lineWidth = 1;
                ctx.beginPath();
                for (let wx = 0; wx < 60; wx++) {
                    const wy = cy + 32 + Math.sin(wx * 0.3 + t * 5) * 4;
                    if (wx === 0) ctx.moveTo(cx - 30 + wx, wy);
                    else ctx.lineTo(cx - 30 + wx, wy);
                }
                ctx.stroke();
            } else {
                ctx.fillStyle = "rgba(80,200,180,0.15)"; ctx.fillRect(cx-30, cy+25, 60, 15);
                const scanY2 = cy + 25 + ((t * 20 + i * 5) % 15);
                ctx.fillStyle = "rgba(100,220,200,0.1)"; ctx.fillRect(cx-30, scanY2, 60, 2);
            }
        }

        // Dust motes
        for (const d of dustMotes) {
            d.x += d.vx + Math.sin(t * 0.3 + d.y * 0.01) * 0.1; d.y += d.vy;
            if (d.y < -5) { d.y = H + 5; d.x = Math.random() * W; }
            if (d.x < -5) d.x = W + 5; if (d.x > W + 5) d.x = -5;
            ctx.fillStyle = `rgba(140,120,180,${d.alpha})`;
            ctx.beginPath(); ctx.arc(d.x, d.y, d.size, 0, Math.PI * 2); ctx.fill();
        }

        // Scanlines
        ctx.fillStyle = "rgba(0,0,0,0.03)";
        for (let y = 0; y < H; y += 4) { ctx.fillRect(0, y, W, 2); }
    }

    function draw() {
        t += 0.016;
        padPulse += 0.03;

        ctx.fillStyle = "#080412";
        ctx.fillRect(0, 0, W, H);
        drawRoom();

        // Phase logic
        if (phase === "waiting") {
            phaseTimer -= 0.016;
            if (phaseTimer <= 0) {
                pickCycleFeatures();
                activeChars = pickChars();
                particles = [];
                scanProgress = 0;
                phase = teleportMode === "transfer" ? "transferring" : "materializing";
            }
        } else if (phase === "materializing") {
            scanProgress = Math.min(1, scanProgress + 0.024);
            if (scanProgress < 0.95) {
                const positions = useTwoCapsules ? [capsule1X, capsule2X] : [capsule1X];
                for (const cx of positions) {
                    if (Math.random() < 0.4) {
                        particles.push({
                            x: cx + (Math.random() - 0.5) * 50, y: charStandY - scanProgress * 70,
                            vy: -1 - Math.random() * 2, vx: (Math.random() - 0.5) * 1.5,
                            life: 0.4 + Math.random() * 0.4, size: P * (0.4 + Math.random() * 0.6), hue: 250 + Math.random() * 40,
                        });
                    }
                }
            }
            if (scanProgress >= 1) { phase = "idle"; phaseTimer = 3.5; }
        } else if (phase === "transferring") {
            scanProgress = Math.min(1, scanProgress + 0.020);
            // Particles at both capsules
            if (scanProgress < 0.95) {
                for (const cx of [capsule1X, capsule2X]) {
                    if (Math.random() < 0.4) {
                        particles.push({
                            x: cx + (Math.random() - 0.5) * 50, y: charStandY - 30,
                            vy: -1.5 - Math.random() * 2, vx: (Math.random() - 0.5) * 2,
                            life: 0.4 + Math.random() * 0.4, size: P * (0.4 + Math.random() * 0.6), hue: 250 + Math.random() * 40,
                        });
                    }
                }
            }
            if (scanProgress >= 1) { phase = "idle"; phaseTimer = 3.5; }
        } else if (phase === "idle") {
            phaseTimer -= 0.016;
            if (phaseTimer <= 0) {
                if (teleportMode === "transfer") {
                    // Transfer mode: skip dematerializing, go straight to waiting
                    phase = "waiting"; phaseTimer = 1.5;
                } else {
                    phase = "dematerializing"; scanProgress = 0; particles = [];
                }
            }
        } else if (phase === "dematerializing") {
            scanProgress = Math.min(1, scanProgress + 0.024);
            if (scanProgress < 0.95) {
                const positions = useTwoCapsules ? [capsule1X, capsule2X] : [capsule1X];
                for (const cx of positions) {
                    if (Math.random() < 0.4) {
                        particles.push({
                            x: cx + (Math.random() - 0.5) * 50, y: charStandY - (1 - scanProgress) * 70 - 10,
                            vy: -2 - Math.random() * 3, vx: (Math.random() - 0.5) * 2,
                            life: 0.4 + Math.random() * 0.4, size: P * (0.4 + Math.random() * 0.6), hue: 250 + Math.random() * 40,
                        });
                    }
                }
            }
            if (scanProgress >= 1) { phase = "waiting"; phaseTimer = 1.5; }
        }

        // --- Floor rings ---
        if (teleportMode === "transfer") {
            drawFloorRings(capsule1X);
            drawFloorRings(capsule2X);
        } else if (useTwoCapsules) {
            drawFloorRings(capsule1X);
            drawFloorRings(capsule2X);
        } else {
            drawFloorRings(capsule1X);
        }

        // --- Operator character at center console ---
        let opX = W * 0.5;
        if (phase === "materializing" || phase === "dematerializing" || phase === "transferring") {
            if (teleportMode === "single") opX = W * 0.5 - 40;
            else if (teleportMode === "transfer") opX = W * 0.5 + Math.sin(t * 2) * 8;
        }
        drawChar(opX, capsuleY - 15, operatorPal);

        // --- Capsule glow + status color ---
        let glow1 = 0.15 + Math.sin(padPulse) * 0.05;
        let glow2 = 0.15 + Math.sin(padPulse) * 0.05;
        let status1 = "rgb(40,180,80)";
        let status2 = "rgb(40,180,80)";

        if (teleportMode === "transfer") {
            if (phase === "transferring") {
                // Capsule 1 dematerializes (red), capsule 2 materializes (blue)
                glow1 = 0.7 - scanProgress * 0.4; status1 = "rgb(255,60,60)";
                glow2 = 0.3 + scanProgress * 0.4; status2 = "rgb(60,120,255)";
            } else if (phase === "idle") {
                glow1 = 0.1 + Math.sin(padPulse) * 0.05; status1 = "rgb(80,80,100)";
                glow2 = 0.15 + Math.sin(padPulse) * 0.05; status2 = "rgb(40,180,80)";
            } else {
                glow1 = 0.1 + Math.sin(padPulse) * 0.05; status1 = "rgb(80,80,100)";
                glow2 = 0.1 + Math.sin(padPulse) * 0.05; status2 = "rgb(80,80,100)";
            }
        } else if (teleportMode === "simultaneous") {
            if (phase === "materializing") { glow1 = glow2 = 0.3 + scanProgress * 0.4; status1 = status2 = "rgb(60,120,255)"; }
            else if (phase === "dematerializing") { glow1 = glow2 = 0.7 - scanProgress * 0.4; status1 = status2 = "rgb(255,60,60)"; }
            else if (phase === "waiting") { glow1 = glow2 = 0.1 + Math.sin(padPulse) * 0.05; status1 = status2 = "rgb(80,80,100)"; }
        } else {
            // single
            if (phase === "materializing") { glow1 = 0.3 + scanProgress * 0.4; status1 = "rgb(60,120,255)"; }
            else if (phase === "dematerializing") { glow1 = 0.7 - scanProgress * 0.4; status1 = "rgb(255,60,60)"; }
            else if (phase === "waiting") { glow1 = 0.1 + Math.sin(padPulse) * 0.05; status1 = "rgb(80,80,100)"; }
            glow2 = 0.05 + Math.sin(padPulse) * 0.02; status2 = "rgb(50,50,60)";
        }

        drawCapsule(capsule1X, capsuleY, glow1, status1);
        drawCapsule(capsule2X, capsuleY, glow2, status2);

        // --- Destination displays ---
        drawDestinationDisplay(capsule1X, cycleDestinations[0]);
        drawDestinationDisplay(capsule2X, cycleDestinations[1]);

        // --- Draw characters ---
        if (teleportMode === "transfer") {
            if (phase === "transferring" && activeChars.length > 0) {
                // Capsule 1: dematerializing (clip shrinks)
                const clipTop1 = -18 + scanProgress * 23;
                drawChar(capsule1X, charStandY, activeChars[0], clipTop1, 6);
                // Capsule 2: materializing (clip expands)
                const revealTop2 = 5 - scanProgress * 18;
                drawChar(capsule2X, charStandY, getMalfunctionPal(activeChars[0], scanProgress), revealTop2, 6);
                drawEnergyBeam(capsule1X, scanProgress, "up");
                drawEnergyBeam(capsule2X, scanProgress, "down");
                drawGlitchEffect(capsule1X, charStandY, activeChars[0], scanProgress, false);
                drawGlitchEffect(capsule2X, charStandY, activeChars[0], scanProgress, true);
            } else if (phase === "idle" && activeChars.length > 0) {
                drawChar(capsule2X, charStandY, activeChars[0]);
            }
        } else if (useTwoCapsules) {
            if (phase === "materializing") {
                const revealTop = 5 - scanProgress * 18;
                drawChar(capsule1X, charStandY, getMalfunctionPal(activeChars[0], scanProgress), revealTop, 6);
                drawChar(capsule2X, charStandY, getMalfunctionPal(activeChars[1], scanProgress), revealTop, 6);
                drawEnergyBeam(capsule1X, scanProgress, "down");
                drawEnergyBeam(capsule2X, scanProgress, "down");
                drawGlitchEffect(capsule1X, charStandY, activeChars[0], scanProgress, true);
                drawGlitchEffect(capsule2X, charStandY, activeChars[1], scanProgress, true);
            } else if (phase === "idle") {
                drawChar(capsule1X, charStandY, activeChars[0]);
                drawChar(capsule2X, charStandY, activeChars[1]);
            } else if (phase === "dematerializing") {
                const clipTop = -18 + scanProgress * 23;
                drawChar(capsule1X, charStandY, activeChars[0], clipTop, 6);
                drawChar(capsule2X, charStandY, activeChars[1], clipTop, 6);
                drawEnergyBeam(capsule1X, scanProgress, "up");
                drawEnergyBeam(capsule2X, scanProgress, "up");
                drawGlitchEffect(capsule1X, charStandY, activeChars[0], scanProgress, false);
                drawGlitchEffect(capsule2X, charStandY, activeChars[1], scanProgress, false);
            }
        } else if (activeChars.length > 0) {
            if (phase === "materializing") {
                const revealTop = 5 - scanProgress * 18;
                drawChar(capsule1X, charStandY, getMalfunctionPal(activeChars[0], scanProgress), revealTop, 6);
                drawEnergyBeam(capsule1X, scanProgress, "down");
                drawGlitchEffect(capsule1X, charStandY, activeChars[0], scanProgress, true);
            } else if (phase === "idle") {
                drawChar(capsule1X, charStandY, activeChars[0]);
            } else if (phase === "dematerializing") {
                const clipTop = -18 + scanProgress * 23;
                drawChar(capsule1X, charStandY, activeChars[0], clipTop, 6);
                drawEnergyBeam(capsule1X, scanProgress, "up");
                drawGlitchEffect(capsule1X, charStandY, activeChars[0], scanProgress, false);
            }
        }

        // Particles
        for (let i = particles.length - 1; i >= 0; i--) {
            const p = particles[i];
            p.x += p.vx; p.y += p.vy; p.life -= 0.016;
            ctx.fillStyle = `hsla(${p.hue}, 80%, 70%, ${Math.max(0, p.life)})`;
            ctx.fillRect(p.x, p.y, p.size, p.size);
            if (p.life <= 0) particles.splice(i, 1);
        }
        if (particles.length > 200) particles.splice(0, 50);

        // --- Ambient lighting shift ---
        if (cycleFeatures.ambientShift) {
            let overlay = null;
            if (phase === "materializing" || phase === "transferring") {
                overlay = `rgba(40,60,140,${0.04 + scanProgress * 0.03})`;
            } else if (phase === "dematerializing") {
                overlay = `rgba(140,40,40,${0.04 + scanProgress * 0.03})`;
            } else if (phase === "idle") {
                overlay = "rgba(120,100,60,0.03)";
            }
            if (overlay) {
                ctx.fillStyle = overlay;
                ctx.fillRect(0, 0, W, H);
            }
        }

        _sceneAnimId = requestAnimationFrame(draw);
    }
    draw();
});
