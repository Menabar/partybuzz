// audio.js — TV Audio Manager
// Three channels: narrator, music, sfx
// Web Audio API for mixing/volume, fetch + decodeAudioData for loading

const AudioManager = (function () {
    const BASE_URL = "http://localhost:8001/audio";

    let ctx = null;
    let masterGain = null;

    const channels = {
        narrator: { gain: null, volume: 1.0, current: null },
        music: { gain: null, volume: 0.5, current: null },
        sfx: { gain: null, volume: 0.8 },
    };

    // AudioBuffer cache: url -> AudioBuffer
    const cache = {};

    function init() {
        if (ctx) return;
        ctx = new AudioContext();
        masterGain = ctx.createGain();
        masterGain.connect(ctx.destination);

        for (const name of Object.keys(channels)) {
            const node = ctx.createGain();
            node.gain.value = channels[name].volume;
            node.connect(masterGain);
            channels[name].gain = node;
        }
        console.log("[audio] Initialized");
    }

    function _url(category, filename) {
        return `${BASE_URL}/${category}/${filename}`;
    }

    async function _loadBuffer(url) {
        if (cache[url]) return cache[url];
        try {
            const resp = await fetch(url);
            if (!resp.ok) {
                console.warn(`[audio] Failed to fetch ${url}: ${resp.status}`);
                return null;
            }
            const arrayBuf = await resp.arrayBuffer();
            const audioBuf = await ctx.decodeAudioData(arrayBuf);
            cache[url] = audioBuf;
            return audioBuf;
        } catch (err) {
            console.warn(`[audio] Error loading ${url}:`, err);
            return null;
        }
    }

    function _playBuffer(buffer, channelName, loop) {
        const source = ctx.createBufferSource();
        source.buffer = buffer;
        source.loop = !!loop;
        source.connect(channels[channelName].gain);
        source.start(0);
        return source;
    }

    // --- Public API ---

    async function preload(category, filename) {
        init();
        const url = _url(category, filename);
        await _loadBuffer(url);
    }

    async function preloadList(files) {
        init();
        await Promise.all(
            (files || []).map((f) => preload(f.category, f.filename))
        );
    }

    async function playNarrator(voicePack, filename) {
        init();
        stopNarrator();
        const url = _url("narrators/" + voicePack, filename);
        const buffer = await _loadBuffer(url);
        if (!buffer) return;
        channels.narrator.current = _playBuffer(buffer, "narrator", false);
        return new Promise((resolve) => {
            channels.narrator.current.onended = resolve;
        });
    }

    function stopNarrator() {
        if (channels.narrator.current) {
            try {
                channels.narrator.current.stop();
            } catch (e) {}
            channels.narrator.current = null;
        }
    }

    async function playMusic(category, filename, fadeDuration) {
        init();
        fadeDuration = fadeDuration != null ? fadeDuration : 2.0;
        const url = _url(category || "music", filename);
        const buffer = await _loadBuffer(url);
        if (!buffer) return;

        const gainNode = channels.music.gain;
        const targetVol = channels.music.volume;
        const oldSource = channels.music.current;

        if (oldSource) {
            // Fade out old track
            gainNode.gain.setValueAtTime(
                gainNode.gain.value,
                ctx.currentTime
            );
            gainNode.gain.linearRampToValueAtTime(
                0,
                ctx.currentTime + fadeDuration / 2
            );
            const toStop = oldSource;
            setTimeout(() => {
                try {
                    toStop.stop();
                } catch (e) {}
            }, (fadeDuration / 2) * 1000);
        }

        // Start new track
        const newSource = _playBuffer(buffer, "music", true);
        channels.music.current = newSource;

        // Fade in
        const startTime = oldSource
            ? ctx.currentTime + fadeDuration / 2
            : ctx.currentTime;
        gainNode.gain.setValueAtTime(0, startTime);
        gainNode.gain.linearRampToValueAtTime(
            targetVol,
            startTime + fadeDuration / 2
        );
    }

    function stopMusic(fadeDuration) {
        if (!channels.music.current || !ctx) return;
        fadeDuration = fadeDuration != null ? fadeDuration : 1.0;
        const gainNode = channels.music.gain;
        gainNode.gain.setValueAtTime(gainNode.gain.value, ctx.currentTime);
        gainNode.gain.linearRampToValueAtTime(
            0,
            ctx.currentTime + fadeDuration
        );
        const source = channels.music.current;
        channels.music.current = null;
        setTimeout(() => {
            try {
                source.stop();
            } catch (e) {}
        }, fadeDuration * 1000);
    }

    async function playSfx(category, filename) {
        init();
        const url = _url(category || "sfx", filename);
        const buffer = await _loadBuffer(url);
        if (!buffer) return;
        _playBuffer(buffer, "sfx", false);
    }

    function setVolume(channel, value) {
        if (!ctx) return;
        if (channel === "master") {
            masterGain.gain.value = value;
        } else if (channels[channel]) {
            channels[channel].volume = value;
            channels[channel].gain.gain.value = value;
        }
    }

    function stopAll() {
        stopNarrator();
        stopMusic(0);
        // Clear cache
        for (const key of Object.keys(cache)) {
            delete cache[key];
        }
    }

    return {
        init,
        preload,
        preloadList,
        playNarrator,
        stopNarrator,
        playMusic,
        stopMusic,
        playSfx,
        setVolume,
        stopAll,
    };
})();

window.audio = AudioManager;
