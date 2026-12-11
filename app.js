/* ==========================================================================
   Hanzi(Bruce) LIAO — Academic Website Script
   - Top-navigation router (#home, #research, #cv, #about) + lazy CV PDF iframe
   - Studio Yamaha C5 Grand Piano Suite (About Me ONLY):
       1. audio/wake-me-up-piano.m4a
       2. audio/the-nights-piano.m4a
       3. audio/friend-of-mine-piano.m4a
       4. audio/sos-piano.m4a
     3-second delayed smooth fade-in on About Me + immediate fade-out on leaving
     + minimalist bottom-right floating note toggle (no track title on hover)
   - Easter Egg #1: Discreet italic Biology Olympiad note & Retina colony canvas
   - Easter Egg #2: Typing "avicii" reveals hidden Tim Bergling quote
   - Visitor counter ending easter egg (CounterAPI on live site + local fallback)
   - Native <dialog> lightbox with light-dismiss for Some Moments
   ========================================================================== */

(function () {
  'use strict';

  var TARGET_VOLUME = 0.24;   // Warm, understated reading volume
  var AUTO_DELAY_MS = 3000;   // 3-second delay before fading in on About Me
  var FADE_IN_MS = 2600;      // Smooth 2.6-second fade-in
  var FADE_OUT_MS = 360;      // Gentle 0.36-second fade-out

  var PIANO_TRACKS = [
    'audio/wake-me-up-piano.m4a',
    'audio/the-nights-piano.m4a',
    'audio/friend-of-mine-piano.m4a',
    'audio/sos-piano.m4a'
  ];

  /* ------------------------------------------------------------------------
     1. Studio Grand Piano Audio Player (About Me ONLY, No Hover Track Title)
     ------------------------------------------------------------------------ */
  var musicFabWrap = document.getElementById('music-fab-wrap');
  var musicFab = document.getElementById('music-fab');

  var audioEl = null;
  var trackIndex = 0;
  var isPlaying = false;
  var userMuted = false;
  var autoTimer = null;
  var nextTrackTimer = null;
  var fadeRaf = null;
  var currentRoute = 'home';

  function ensureAudioElement() {
    if (!audioEl) {
      audioEl = new Audio();
      audioEl.preload = 'none';
      audioEl.volume = 0;
      audioEl.src = PIANO_TRACKS[trackIndex];

      audioEl.addEventListener('ended', function () {
        if (!isPlaying || currentRoute !== 'about') return;
        if (nextTrackTimer) clearTimeout(nextTrackTimer);
        nextTrackTimer = setTimeout(function () {
          if (!isPlaying || currentRoute !== 'about') return;
          trackIndex = (trackIndex + 1) % PIANO_TRACKS.length;
          audioEl.src = PIANO_TRACKS[trackIndex];
          audioEl.volume = 0;
          var p = audioEl.play();
          if (p && typeof p.then === 'function') {
            p.then(function () {
              fadeVolume(0, TARGET_VOLUME, 1400);
            }).catch(function () {
              isPlaying = false;
              updateFabUI();
            });
          } else {
            fadeVolume(0, TARGET_VOLUME, 1400);
          }
        }, 1600);
      });
    }
    return audioEl;
  }

  function cancelFade() {
    if (fadeRaf) {
      window.cancelAnimationFrame(fadeRaf);
      fadeRaf = null;
    }
  }

  function fadeVolume(fromVol, toVol, durationMs, onDone) {
    cancelFade();
    if (!audioEl) {
      if (onDone) onDone();
      return;
    }
    var startTs = null;
    var dur = Math.max(40, durationMs || 400);
    audioEl.volume = Math.max(0, Math.min(1, fromVol));

    function step(ts) {
      if (startTs === null) startTs = ts;
      var progress = Math.min(1, (ts - startTs) / dur);
      // Smooth ease-out curve for natural musical swell
      var eased = 1 - Math.pow(1 - progress, 2);
      var val = fromVol + (toVol - fromVol) * eased;
      if (audioEl) {
        audioEl.volume = Math.max(0, Math.min(1, val));
      }
      if (progress < 1) {
        fadeRaf = window.requestAnimationFrame(step);
      } else {
        fadeRaf = null;
        if (onDone) onDone();
      }
    }
    fadeRaf = window.requestAnimationFrame(step);
  }

  function updateFabUI() {
    if (!musicFabWrap || !musicFab) return;
    if (currentRoute === 'about') {
      musicFabWrap.removeAttribute('hidden');
    } else {
      musicFabWrap.setAttribute('hidden', '');
    }
    musicFab.classList.toggle('is-playing', isPlaying);
    musicFab.classList.toggle('is-muted', !isPlaying);
    musicFab.setAttribute('aria-pressed', isPlaying ? 'true' : 'false');
  }

  function clearMusicTimers() {
    if (autoTimer) {
      clearTimeout(autoTimer);
      autoTimer = null;
    }
    if (nextTrackTimer) {
      clearTimeout(nextTrackTimer);
      nextTrackTimer = null;
    }
  }

  function startMusic(fadeMs) {
    if (isPlaying || currentRoute !== 'about') return;
    var dur = typeof fadeMs === 'number' ? fadeMs : FADE_IN_MS;
    var player = ensureAudioElement();
    if (!player.src) {
      player.src = PIANO_TRACKS[trackIndex];
    }

    cancelFade();
    player.volume = 0;

    var playPromise = player.play();
    if (playPromise && typeof playPromise.then === 'function') {
      playPromise.then(function () {
        if (currentRoute !== 'about' || userMuted) {
          player.pause();
          return;
        }
        isPlaying = true;
        updateFabUI();
        fadeVolume(0, TARGET_VOLUME, dur);
      }).catch(function () {
        // Autoplay policy blocked before user gesture; remain muted until click/gesture
        isPlaying = false;
        updateFabUI();
      });
    } else {
      isPlaying = true;
      updateFabUI();
      fadeVolume(0, TARGET_VOLUME, dur);
    }
  }

  function stopMusic() {
    clearMusicTimers();
    if (!isPlaying) {
      cancelFade();
      if (audioEl && !audioEl.paused) {
        audioEl.pause();
      }
      updateFabUI();
      return;
    }
    isPlaying = false;
    updateFabUI();
    if (audioEl) {
      var startVol = audioEl.volume;
      fadeVolume(startVol, 0, FADE_OUT_MS, function () {
        if (!isPlaying && audioEl) {
          audioEl.pause();
        }
      });
    }
  }

  function scheduleAboutAutoPlay() {
    if (autoTimer) {
      clearTimeout(autoTimer);
      autoTimer = null;
    }
    if (currentRoute !== 'about' || userMuted || isPlaying) return;
    autoTimer = setTimeout(function () {
      autoTimer = null;
      if (currentRoute === 'about' && !userMuted && !isPlaying) {
        startMusic(FADE_IN_MS);
      }
    }, AUTO_DELAY_MS);
  }

  if (musicFab) {
    musicFab.addEventListener('click', function () {
      if (isPlaying) {
        userMuted = true;
        stopMusic();
      } else {
        userMuted = false;
        clearMusicTimers();
        startMusic(600);
      }
    });
  }

  document.addEventListener('pointerdown', function () {
    if (currentRoute === 'about' && !userMuted && !isPlaying && !autoTimer) {
      scheduleAboutAutoPlay();
    }
  }, { once: true });

  /* ------------------------------------------------------------------------
     2. Top-Navigation Router & Lazy CV PDF Mounting
     ------------------------------------------------------------------------ */
  var header = document.getElementById('site-header');
  var navLinks = Array.prototype.slice.call(document.querySelectorAll('.nav-link[data-route]'));
  var views = Array.prototype.slice.call(document.querySelectorAll('.view[data-view]'));
  var cvPdfFrame = document.getElementById('cv-pdf-frame');
  var validRoutes = { home: true, research: true, cv: true, about: true };

  function setRoute(route, pushHash) {
    var target = validRoutes[route] ? route : 'home';
    var leavingAbout = currentRoute === 'about' && target !== 'about';
    currentRoute = target;

    views.forEach(function (v) {
      v.classList.toggle('is-active', v.getAttribute('data-view') === target);
    });
    if (cvPdfFrame) {
      if (target === 'cv') {
        var pdfSrc = cvPdfFrame.getAttribute('data-pdf-src');
        if (pdfSrc && cvPdfFrame.getAttribute('src') !== pdfSrc) {
          cvPdfFrame.setAttribute('src', pdfSrc);
        }
      } else if (cvPdfFrame.hasAttribute('src')) {
        cvPdfFrame.removeAttribute('src');
      }
    }

    navLinks.forEach(function (a) {
      if (a.getAttribute('data-route') === target) {
        a.setAttribute('aria-current', 'page');
      } else {
        a.removeAttribute('aria-current');
      }
    });

    if (pushHash && window.location.hash !== '#' + target) {
      if (window.history && typeof window.history.pushState === 'function') {
        window.history.pushState(null, '', '#' + target);
      } else {
        window.location.hash = target;
      }
    }

    // Music strictly confined to About Me
    if (target === 'about') {
      ensureAudioElement();
      scheduleAboutAutoPlay();
    } else if (leavingAbout || isPlaying || autoTimer) {
      stopMusic();
    }
    updateFabUI();

    window.scrollTo(0, 0);
    window.requestAnimationFrame(function () {
      window.scrollTo(0, 0);
    });
  }

  document.addEventListener('click', function (e) {
    var trigger = e.target.closest('[data-route]');
    if (!trigger) return;
    var route = trigger.getAttribute('data-route');
    if (validRoutes[route]) {
      e.preventDefault();
      setRoute(route, true);
    }
  });

  function syncRouteFromHash() {
    var hash = window.location.hash.replace('#', '').toLowerCase();
    setRoute(hash || 'home', false);
  }

  window.addEventListener('hashchange', syncRouteFromHash);
  window.addEventListener('popstate', syncRouteFromHash);

  window.addEventListener('scroll', function () {
    if (!header) return;
    header.classList.toggle('is-scrolled', window.scrollY > 8);
  }, { passive: true });

  syncRouteFromHash();

  /* ------------------------------------------------------------------------
     3. Easter Egg #1: Ecology to Equilibrium (Retina Bug-Free Colony Simulator)
     ------------------------------------------------------------------------ */
  var bioTrigger = document.getElementById('bio-egg-trigger');
  var bioPanel = document.getElementById('bio-easter-egg');
  var canvas = document.getElementById('colony-canvas');
  var colonyStatusEl = document.getElementById('colony-status');
  var colonyPauseBtn = document.getElementById('colony-pause');
  var colonySeedBtn = document.getElementById('colony-seed');

  var prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var LOGICAL_W = 280;
  var LOGICAL_H = 176;
  var CELL_SIZE = 8;
  var COLS = Math.floor(LOGICAL_W / CELL_SIZE);
  var ROWS = Math.floor(LOGICAL_H / CELL_SIZE);

  var grid = [];
  var generation = 0;
  var liveCount = 0;
  var prevSig = '';
  var prevSig2 = '';
  var settled = false;
  var colonyTimer = null;
  var colonyRunning = !prefersReducedMotion;
  var canvasInitialized = false;

  function posMod(n, m) {
    return ((n % m) + m) % m;
  }

  function setupRetinaCanvas() {
    if (!canvas || canvasInitialized) return;
    var dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = LOGICAL_W * dpr;
    canvas.height = LOGICAL_H * dpr;
    var ctx = canvas.getContext('2d');
    if (ctx) {
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }
    canvasInitialized = true;
  }

  function stampPattern(centerR, centerC, coords) {
    coords.forEach(function (pair) {
      var rr = posMod(centerR + pair[0], ROWS);
      var cc = posMod(centerC + pair[1], COLS);
      grid[rr][cc] = 1;
    });
  }

  function computeSignature() {
    var alive = 0;
    var parts = [];
    for (var r = 0; r < ROWS; r++) {
      for (var c = 0; c < COLS; c++) {
        if (grid[r][c] > 0) {
          alive += 1;
          parts.push(r * COLS + c);
        }
      }
    }
    liveCount = alive;
    return parts.join(',');
  }

  function seedColony() {
    setupRetinaCanvas();
    grid = [];
    for (var r = 0; r < ROWS; r++) {
      var row = [];
      for (var c = 0; c < COLS; c++) row.push(0);
      grid.push(row);
    }

    var rPentomino = [[0, 0], [-1, 0], [-1, 1], [0, -1], [1, 0]];
    var gliderA = [[0, 1], [1, 2], [2, 0], [2, 1], [2, 2]];
    var gliderB = [[0, 0], [0, 1], [0, 2], [1, 0], [2, 1]];

    stampPattern(Math.floor(ROWS / 2), Math.floor(COLS / 2), rPentomino);
    stampPattern(3, 5, gliderA);
    stampPattern(ROWS - 6, COLS - 8, gliderB);

    for (var i = 0; i < 18; i++) {
      grid[Math.floor(Math.random() * ROWS)][Math.floor(Math.random() * COLS)] = 1;
    }

    generation = 0;
    settled = false;
    prevSig = computeSignature();
    prevSig2 = '';
    renderColony();
  }

  function stepColony() {
    var next = [];
    for (var r = 0; r < ROWS; r++) {
      var row = [];
      for (var c = 0; c < COLS; c++) {
        var neighbors = 0;
        for (var dr = -1; dr <= 1; dr++) {
          for (var dc = -1; dc <= 1; dc++) {
            if (dr === 0 && dc === 0) continue;
            if (grid[posMod(r + dr, ROWS)][posMod(c + dc, COLS)] > 0) neighbors += 1;
          }
        }
        var current = grid[r][c];
        if (current > 0) {
          row.push(neighbors === 2 || neighbors === 3 ? Math.min(current + 1, 5) : 0);
        } else {
          row.push(neighbors === 3 ? 1 : 0);
        }
      }
      next.push(row);
    }

    grid = next;
    generation += 1;
    var sig = computeSignature();

    if (liveCount === 0 || sig === prevSig || sig === prevSig2) {
      settled = true;
      stopColonyLoop();
    }
    prevSig2 = prevSig;
    prevSig = sig;
    renderColony();
  }

  function renderColony() {
    if (!canvas) return;
    var ctx = canvas.getContext('2d');
    if (!ctx) return;

    ctx.fillStyle = '#FFFFFF';
    ctx.fillRect(0, 0, LOGICAL_W, LOGICAL_H);

    ctx.strokeStyle = '#EEF3F8';
    ctx.lineWidth = 1;
    for (var x = CELL_SIZE; x < LOGICAL_W; x += CELL_SIZE) {
      ctx.beginPath(); ctx.moveTo(x + 0.5, 0); ctx.lineTo(x + 0.5, LOGICAL_H); ctx.stroke();
    }
    for (var y = CELL_SIZE; y < LOGICAL_H; y += CELL_SIZE) {
      ctx.beginPath(); ctx.moveTo(0, y + 0.5); ctx.lineTo(LOGICAL_W, y + 0.5); ctx.stroke();
    }

    for (var r = 0; r < ROWS; r++) {
      for (var c = 0; c < COLS; c++) {
        var age = grid[r][c];
        if (age > 0) {
          ctx.fillStyle = age === 1 ? '#5B9BD5' : '#1D4E89';
          ctx.fillRect(c * CELL_SIZE + 1, r * CELL_SIZE + 1, CELL_SIZE - 2, CELL_SIZE - 2);
        }
      }
    }

    if (colonyStatusEl) {
      colonyStatusEl.textContent = settled
        ? 'Gen ' + generation + ' \u00b7 Equilibrium'
        : 'Gen ' + generation + ' \u00b7 ' + liveCount + ' cells';
    }
  }

  function stopColonyLoop() {
    if (colonyTimer) {
      clearInterval(colonyTimer);
      colonyTimer = null;
    }
  }

  function startColonyLoop() {
    stopColonyLoop();
    if (!colonyRunning || settled) return;
    colonyTimer = setInterval(stepColony, 220);
  }

  function toggleBioEgg() {
    if (!bioTrigger || !bioPanel) return;
    var isHidden = bioPanel.hasAttribute('hidden');
    if (isHidden) {
      bioPanel.removeAttribute('hidden');
      bioTrigger.setAttribute('aria-expanded', 'true');
      if (!grid.length) seedColony();
      startColonyLoop();
    } else {
      bioPanel.setAttribute('hidden', '');
      bioTrigger.setAttribute('aria-expanded', 'false');
      stopColonyLoop();
    }
  }

  if (bioTrigger && bioPanel) {
    bioTrigger.addEventListener('click', toggleBioEgg);
    bioTrigger.addEventListener('keydown', function (e) {
      if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        toggleBioEgg();
      }
    });
  }

  if (canvas) {
    canvas.addEventListener('click', function (e) {
      if (!grid.length) seedColony();
      var rect = canvas.getBoundingClientRect();
      var xRatio = Math.max(0, Math.min(0.9999, (e.clientX - rect.left) / rect.width));
      var yRatio = Math.max(0, Math.min(0.9999, (e.clientY - rect.top) / rect.height));
      var cc = Math.floor(xRatio * COLS);
      var rr = Math.floor(yRatio * ROWS);

      stampPattern(rr, cc, [[0, 0], [-1, 0], [-1, 1], [0, -1], [1, 0]]);
      settled = false;
      prevSig = computeSignature();
      prevSig2 = '';
      renderColony();
      if (colonyRunning) startColonyLoop();
    });
  }

  if (colonyPauseBtn) {
    if (!colonyRunning) colonyPauseBtn.textContent = 'Resume';
    colonyPauseBtn.addEventListener('click', function () {
      colonyRunning = !colonyRunning;
      colonyPauseBtn.textContent = colonyRunning ? 'Pause' : 'Resume';
      if (colonyRunning) {
        if (settled) seedColony();
        startColonyLoop();
      } else {
        stopColonyLoop();
      }
    });
  }

  if (colonySeedBtn) {
    colonySeedBtn.addEventListener('click', function () {
      seedColony();
      if (colonyRunning) startColonyLoop();
    });
  }

  /* ------------------------------------------------------------------------
     4. Easter Egg #2: Secret Avicii Tribute (type "avicii" anywhere)
     ------------------------------------------------------------------------ */
  var secretBlock = document.getElementById('avicii-secret');
  var keyBuffer = '';

  function revealAviciiSecret() {
    if (currentRoute !== 'about') {
      setRoute('about', true);
    }
    if (secretBlock) {
      secretBlock.removeAttribute('hidden');
      secretBlock.scrollIntoView({ behavior: prefersReducedMotion ? 'auto' : 'smooth', block: 'center' });
    }
    if (!isPlaying && !userMuted) {
      clearMusicTimers();
      startMusic(1200);
    }
  }

  document.addEventListener('keydown', function (e) {
    if (e.target && (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA')) return;
    if (e.key && e.key.length === 1) {
      keyBuffer = (keyBuffer + e.key.toLowerCase()).slice(-6);
      if (keyBuffer === 'avicii') {
        keyBuffer = '';
        revealAviciiSecret();
      }
    }
  });

  /* ------------------------------------------------------------------------
     5. Visitor Counter Easter Egg (CounterAPI on live site + local fallback)
     ------------------------------------------------------------------------ */
  var visitorCountEl = document.getElementById('visitor-count');

  function formatOrdinal(n) {
    var num = Math.max(1, Math.floor(Number(n) || 1));
    var mod100 = num % 100;
    var suffix = 'th';
    if (mod100 < 11 || mod100 > 13) {
      var mod10 = num % 10;
      if (mod10 === 1) suffix = 'st';
      else if (mod10 === 2) suffix = 'nd';
      else if (mod10 === 3) suffix = 'rd';
    }
    return num.toLocaleString('en-US') + suffix;
  }

  function initVisitorCounter() {
    if (!visitorCountEl) return;
    var host = window.location.hostname;
    var isLocal = !host || host === 'localhost' || host === '127.0.0.1';
    var sessionKey = 'hl_visit_counted_v1';
    var localKey = 'hl_local_visits_v1';

    function renderFallback() {
      var stored = 1;
      try {
        stored = parseInt(window.localStorage.getItem(localKey) || '0', 10) || 0;
        if (!window.sessionStorage.getItem(sessionKey)) {
          stored += 1;
          window.localStorage.setItem(localKey, String(stored));
          window.sessionStorage.setItem(sessionKey, String(stored));
        }
      } catch (err) {
        stored = 1;
      }
      visitorCountEl.textContent = formatOrdinal(stored);
    }

    if (isLocal) {
      renderFallback();
      return;
    }

    var cached = null;
    try { cached = window.sessionStorage.getItem(sessionKey); } catch (err) {}
    if (cached) {
      visitorCountEl.textContent = formatOrdinal(cached);
      return;
    }

    fetch('https://api.counterapi.dev/v1/hanzi-bruce-liao-um/about-visits/up')
      .then(function (res) {
        if (!res.ok) throw new Error('Counter unavailable');
        return res.json();
      })
      .then(function (data) {
        var count = data && typeof data.count === 'number' ? data.count : 1;
        visitorCountEl.textContent = formatOrdinal(count);
        try { window.sessionStorage.setItem(sessionKey, String(count)); } catch (err) {}
      })
      .catch(renderFallback);
  }

  initVisitorCounter();

  /* ------------------------------------------------------------------------
     6. Lightbox Native <dialog> for Some Moments (with Light Dismiss)
     ------------------------------------------------------------------------ */
  var lightbox = document.getElementById('photo-lightbox');
  var lightboxImg = document.getElementById('lightbox-img');
  var lightboxClose = document.getElementById('lightbox-close');

  document.addEventListener('click', function (e) {
    var btn = e.target.closest('[data-lightbox-src]');
    if (!btn || !lightbox || !lightboxImg) return;
    lightboxImg.src = btn.getAttribute('data-lightbox-src');
    var imgInside = btn.querySelector('img');
    lightboxImg.alt = imgInside ? imgInside.alt : '';
    if (typeof lightbox.showModal === 'function') {
      lightbox.showModal();
    }
  });

  if (lightboxClose && lightbox) {
    lightboxClose.addEventListener('click', function () {
      lightbox.close();
    });
  }

  if (lightbox) {
    lightbox.addEventListener('click', function (e) {
      if (e.target === lightbox) {
        lightbox.close();
      }
    });
  }
})();
