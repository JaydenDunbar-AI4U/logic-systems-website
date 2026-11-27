/* ============================================================
   Logic Systems : motion layer
   ============================================================ */
(() => {
  "use strict";

  const prefersReduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const finePointer = window.matchMedia("(hover: hover) and (pointer: fine)").matches;

  /* ---------- intro loader ---------- */
  window.addEventListener("load", () => {
    document.body.classList.add("loaded");
  });
  // safety: never leave the curtain down
  setTimeout(() => document.body.classList.add("loaded"), 2500);

  /* ---------- current year ---------- */
  const yearEl = document.getElementById("year");
  if (yearEl) yearEl.textContent = new Date().getFullYear();

  /* ---------- mobile nav ---------- */
  const navToggle = document.getElementById("navToggle");
  const siteNav = document.getElementById("siteNav");
  if (navToggle && siteNav) {
    navToggle.addEventListener("click", () => {
      const open = siteNav.classList.toggle("open");
      navToggle.setAttribute("aria-expanded", String(open));
    });
    siteNav.querySelectorAll("a").forEach((a) =>
      a.addEventListener("click", () => {
        siteNav.classList.remove("open");
        navToggle.setAttribute("aria-expanded", "false");
      })
    );
  }

  /* ---------- custom cursor + hover label ---------- */
  if (finePointer) {
    const dot = document.getElementById("cursorDot");
    const ring = document.getElementById("cursorRing");
    const label = document.getElementById("cursorLabel");
    let mx = innerWidth / 2, my = innerHeight / 2;
    let rx = mx, ry = my;

    addEventListener("mousemove", (e) => {
      mx = e.clientX; my = e.clientY;
      dot.style.left = mx + "px";
      dot.style.top = my + "px";
      label.style.left = mx + "px";
      label.style.top = my + "px";
    });

    (function followRing() {
      rx += (mx - rx) * 0.16;
      ry += (my - ry) * 0.16;
      ring.style.left = rx + "px";
      ring.style.top = ry + "px";
      requestAnimationFrame(followRing);
    })();

    document.querySelectorAll("a, button, .card__media, .media-slot__frame").forEach((el) => {
      el.addEventListener("mouseenter", () => ring.classList.add("is-hover"));
      el.addEventListener("mouseleave", () => ring.classList.remove("is-hover"));
    });

    // a little pill that names the action under the cursor
    document.querySelectorAll("[data-cursor]").forEach((el) => {
      el.addEventListener("mouseenter", () => {
        label.textContent = el.dataset.cursor;
        label.classList.add("show");
      });
      el.addEventListener("mouseleave", () => label.classList.remove("show"));
    });
  }

  /* ---------- spotlight follows the mouse across panels ---------- */
  if (finePointer) {
    document.querySelectorAll(".card__media, .media-slot__frame").forEach((el) => {
      el.addEventListener("mousemove", (e) => {
        const r = el.getBoundingClientRect();
        el.style.setProperty("--mx", ((e.clientX - r.left) / r.width) * 100 + "%");
        el.style.setProperty("--my", ((e.clientY - r.top) / r.height) * 100 + "%");
      });
    });
  }

  /* ---------- magnetic hover ---------- */
  if (finePointer && !prefersReduced) {
    document.querySelectorAll("[data-magnet]").forEach((el) => {
      const strength = 14;
      el.addEventListener("mousemove", (e) => {
        const r = el.getBoundingClientRect();
        const dx = (e.clientX - (r.left + r.width / 2)) / (r.width / 2);
        const dy = (e.clientY - (r.top + r.height / 2)) / (r.height / 2);
        el.style.transform = `translate(${dx * strength}px, ${dy * strength}px)`;
      });
      el.addEventListener("mouseleave", () => {
        el.style.transition = "transform 0.5s cubic-bezier(0.22,1,0.36,1)";
        el.style.transform = "translate(0,0)";
        setTimeout(() => (el.style.transition = ""), 500);
      });
    });
  }

  /* ---------- header tuck, active nav, scroll progress ---------- */
  const header = document.querySelector(".site-header");
  const progress = document.getElementById("scrollProgress");
  let lastY = scrollY;
  addEventListener("scroll", () => {
    const y = scrollY;
    const dy = y - lastY;
    lastY = y;

    // tuck the header away while reading down, bring it back on the way up
    if (header && !(siteNav && siteNav.classList.contains("open"))) {
      if (y > 160 && dy > 3) header.classList.add("is-tucked");
      else if (dy < -3 || y < 160) header.classList.remove("is-tucked");
    }

    if (progress) {
      const max = document.documentElement.scrollHeight - innerHeight;
      progress.style.transform = `scaleX(${max > 0 ? y / max : 0})`;
    }
  }, { passive: true });

  // light up the nav link for the section in view
  const navLinks = [...document.querySelectorAll(".site-nav a")];
  const sectionFor = new Map();
  navLinks.forEach((a) => {
    if (!a.hash || a.pathname !== location.pathname) return; // page links, not sections
    const sec = document.querySelector(a.hash);
    if (sec) sectionFor.set(sec, a);
  });
  const navIO = new IntersectionObserver((entries) => {
    entries.forEach((en) => {
      if (!en.isIntersecting) return;
      navLinks.forEach((a) => a.classList.remove("active"));
      const link = sectionFor.get(en.target);
      if (link) link.classList.add("active");
    });
  }, { rootMargin: "-38% 0px -52% 0px" });
  sectionFor.forEach((_, sec) => navIO.observe(sec));

  /* ---------- scroll reveals ---------- */
  // gentle stagger: siblings that arrive together cascade in
  {
    const seen = new Map();
    document.querySelectorAll(".reveal").forEach((el) => {
      const i = seen.get(el.parentElement) || 0;
      el.style.transitionDelay = Math.min(i * 90, 450) + "ms";
      seen.set(el.parentElement, i + 1);
    });
  }
  const io = new IntersectionObserver(
    (entries) => {
      entries.forEach((en) => {
        if (en.isIntersecting) {
          en.target.classList.add("is-visible");
          io.unobserve(en.target);
        }
      });
    },
    { threshold: 0.18, rootMargin: "0px 0px -6% 0px" }
  );
  document.querySelectorAll(".reveal, .process__step, .card").forEach((el) => io.observe(el));

  /* ---------- stat counters ---------- */
  const counterIO = new IntersectionObserver(
    (entries) => {
      entries.forEach((en) => {
        if (!en.isIntersecting) return;
        counterIO.unobserve(en.target);
        const el = en.target;
        const target = parseInt(el.dataset.count, 10);
        const dur = 1600;
        const t0 = performance.now();
        (function tick(t) {
          const p = Math.min((t - t0) / dur, 1);
          const eased = 1 - Math.pow(1 - p, 3);
          el.textContent = Math.round(target * eased);
          if (p < 1) requestAnimationFrame(tick);
        })(t0);
      });
    },
    { threshold: 0.6 }
  );
  document.querySelectorAll("[data-count]").forEach((el) => counterIO.observe(el));

  /* ---------- manifesto word reveal ---------- */
  const manifesto = document.getElementById("manifestoText");
  if (manifesto) {
    const words = manifesto.textContent.trim().split(/\s+/);
    manifesto.innerHTML = words.map((w) => `<span class="w">${w}</span>`).join(" ");
    const spans = manifesto.querySelectorAll(".w");

    const onScroll = () => {
      const r = manifesto.getBoundingClientRect();
      const vh = innerHeight;
      // progress: 0 when top of text hits 85% viewport, 1 when bottom hits 35%
      const start = vh * 0.85;
      const end = vh * 0.35;
      const p = Math.min(Math.max((start - r.top) / (start - end + r.height), 0), 1);
      const lit = Math.floor(p * spans.length * 1.15);
      spans.forEach((s, i) => s.classList.toggle("lit", i < lit));
    };
    addEventListener("scroll", onScroll, { passive: true });
    onScroll();
  }

  /* ---------- media slots (video placeholders) ----------
     Fill data-video="media/demo.mp4" or data-youtube="VIDEO_ID"
     on a .media-slot and the play button loads it in place. */
  document.querySelectorAll(".media-slot").forEach((slot) => {
    const frame = slot.querySelector(".media-slot__frame");
    if (!frame) return;
    const original = frame.innerHTML;
    const activate = () => {
      const src = (slot.dataset.video || "").trim();
      const yt = (slot.dataset.youtube || "").trim();
      if (src) {
        const v = document.createElement("video");
        v.controls = true; v.autoplay = true; v.playsInline = true; v.preload = "metadata";
        if (slot.hasAttribute("data-loop")) { v.loop = true; v.muted = true; }
        v.src = src;
        v.addEventListener("error", () => {
          /* file not filmed yet: restore the placeholder honestly */
          frame.innerHTML = original;
          frame.classList.add("media-slot__frame--missing", "media-slot__frame--nudge");
          const hint = frame.querySelector(".media-slot__hint");
          if (hint) hint.textContent = "Not filmed yet";
        }, { once: true });
        frame.innerHTML = "";
        frame.appendChild(v);
      } else if (yt) {
        frame.innerHTML = `<iframe src="https://www.youtube-nocookie.com/embed/${yt}?autoplay=1" title="Demo video" allow="autoplay; fullscreen" allowfullscreen></iframe>`;
      } else {
        frame.classList.remove("media-slot__frame--nudge");
        void frame.offsetWidth; // restart the pulse
        frame.classList.add("media-slot__frame--nudge");
      }
    };
    frame.addEventListener("click", activate);
    frame.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); activate(); }
    });
  });

  /* ---------- card parallax ---------- */
  if (!prefersReduced) {
    const pxCards = [...document.querySelectorAll("[data-parallax]")];
    let ticking = false;
    const parallax = () => {
      pxCards.forEach((el) => {
        const f = parseFloat(el.dataset.parallax);
        const r = el.getBoundingClientRect();
        const mid = r.top + r.height / 2 - innerHeight / 2;
        const base = el.classList.contains("card--push") && innerWidth > 860 ? 144 : 0;
        el.style.transform = `translateY(${base + mid * -f}px)`;
      });
      ticking = false;
    };
    addEventListener("scroll", () => {
      if (!ticking) { requestAnimationFrame(parallax); ticking = true; }
    }, { passive: true });
    parallax();
  }

  /* ---------- ambient motion: marquee lean + hero parallax ---------- */
  if (!prefersReduced) {
    const marquee = document.querySelector(".marquee");
    const heroContent = document.querySelector(".hero__content");
    let vel = 0, skew = 0;
    let tx = 0, ty = 0, px = 0, py = 0;
    let lastScroll = scrollY;

    addEventListener("scroll", () => {
      vel = scrollY - lastScroll;
      lastScroll = scrollY;
    }, { passive: true });

    if (finePointer) {
      addEventListener("mousemove", (e) => {
        tx = (e.clientX / innerWidth - 0.5);
        ty = (e.clientY / innerHeight - 0.5);
      });
    }

    (function ambient() {
      requestAnimationFrame(ambient);
      // marquee leans with your scrolling, then settles
      skew += (Math.max(-10, Math.min(10, vel * 0.45)) - skew) * 0.1;
      vel *= 0.9;
      if (marquee) marquee.style.transform = `skewX(${skew.toFixed(2)}deg)`;
      // hero drifts gently against the mouse
      px += (tx - px) * 0.05;
      py += (ty - py) * 0.05;
      if (heroContent) heroContent.style.transform =
        `translate3d(${(-px * 22).toFixed(1)}px, ${(-py * 14).toFixed(1)}px, 0)`;
    })();
  }

  /* ============================================================
     HERO : flowing organic gradient (small canvas, upscaled)
     ============================================================ */
  const blobCanvas = document.getElementById("blobCanvas");
  if (blobCanvas) {
    const ctx = blobCanvas.getContext("2d");
    const W = 220, H = 138; // tiny buffer; CSS upscales → soft, blurry, organic
    blobCanvas.width = W;
    blobCanvas.height = H;

    // earthy palette: deep green, moss, gold, umber
    const blobs = [
      { c: [58, 74, 38],   r: 95, sx: 0.32, sy: 0.22, px: 0.0, py: 1.4, a: 0.9 },
      { c: [125, 143, 86], r: 70, sx: 0.24, sy: 0.30, px: 2.1, py: 3.6, a: 0.75 },
      { c: [200, 162, 74], r: 62, sx: 0.28, sy: 0.20, px: 4.2, py: 0.7, a: 0.7 },
      { c: [212, 180, 131],r: 48, sx: 0.36, sy: 0.26, px: 1.2, py: 5.1, a: 0.55 },
      { c: [26, 32, 16],   r: 90, sx: 0.20, sy: 0.34, px: 3.3, py: 2.2, a: 0.95 },
      { c: [155, 132, 60], r: 55, sx: 0.30, sy: 0.24, px: 5.4, py: 4.4, a: 0.6 },
    ];

    let mouseX = 0.5, mouseY = 0.5;
    addEventListener("mousemove", (e) => {
      mouseX = e.clientX / innerWidth;
      mouseY = e.clientY / innerHeight;
    });

    let heroVisible = true;
    new IntersectionObserver((en) => (heroVisible = en[0].isIntersecting))
      .observe(blobCanvas);

    const renderBlobs = (t) => {
      const time = prefersReduced ? 0 : t * 0.00016;

      ctx.fillStyle = "#0b0d08";
      ctx.fillRect(0, 0, W, H);

      blobs.forEach((b, i) => {
        const wob = Math.sin(time * 2.3 + b.px * 2) * 0.08;
        const x = W * (0.5 + Math.sin(time * (1 + b.sx) + b.px) * (0.34 + wob) + (mouseX - 0.5) * 0.06 * (i % 3));
        const y = H * (0.5 + Math.cos(time * (1 + b.sy) + b.py) * (0.30 - wob) + (mouseY - 0.5) * 0.05 * (i % 2 ? 1 : -1));
        const r = b.r * (1 + Math.sin(time * 1.7 + b.py) * 0.18);
        const g = ctx.createRadialGradient(x, y, 0, x, y, r);
        g.addColorStop(0, `rgba(${b.c[0]},${b.c[1]},${b.c[2]},${b.a})`);
        g.addColorStop(1, `rgba(${b.c[0]},${b.c[1]},${b.c[2]},0)`);
        ctx.fillStyle = g;
        ctx.beginPath();
        ctx.arc(x, y, r, 0, Math.PI * 2);
        ctx.fill();
      });
    };

    const blobLoop = (t) => {
      requestAnimationFrame(blobLoop);
      if (heroVisible) renderBlobs(t);
    };
    renderBlobs(4000); // static first frame, even before rAF fires
    requestAnimationFrame(blobLoop);
  }

  /* ============================================================
     GRASS : procedural swaying blades (hero + footer)
     ============================================================ */
  function plantGrass(canvasId, opts = {}) {
    const canvas = document.getElementById(canvasId);
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    const dpr = Math.min(devicePixelRatio || 1, 2);
    let W = 0, H = 0;
    let blades = [];

    const GREENS = [
      [46, 58, 30], [58, 74, 38], [74, 92, 46], [92, 110, 58],
      [104, 122, 66], [125, 143, 86],
    ];
    const GOLD = [200, 162, 74];

    function seed() {
      W = canvas.offsetWidth;
      H = canvas.offsetHeight;
      canvas.width = W * dpr;
      canvas.height = H * dpr;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

      const density = opts.density || 0.24; // blades per px
      const n = Math.floor(W * density);
      blades = Array.from({ length: n }, () => {
        const golden = Math.random() < 0.06;
        const c = golden ? GOLD : GREENS[(Math.random() * GREENS.length) | 0];
        return {
          x: Math.random() * W,
          h: H * (0.35 + Math.random() * 0.58),
          w: 1 + Math.random() * 1.8,
          phase: Math.random() * Math.PI * 2,
          speed: 0.6 + Math.random() * 0.9,
          lean: (Math.random() - 0.5) * 0.5,
          color: `rgb(${c[0]},${c[1]},${c[2]})`,
        };
      });
      // draw tallest last (in front)
      blades.sort((a, b) => a.h - b.h);
    }

    let mx = -9999;
    addEventListener("mousemove", (e) => {
      const r = canvas.getBoundingClientRect();
      if (e.clientY > r.top - 80 && e.clientY < r.bottom + 40) mx = e.clientX - r.left;
      else mx = -9999;
    });

    // click near the grass and a gust ripples out
    let gusts = [];
    addEventListener("pointerdown", (e) => {
      const r = canvas.getBoundingClientRect();
      if (e.clientY > r.top - 120 && e.clientY < r.bottom + 60) {
        gusts.push({ x: e.clientX - r.left, t: performance.now() });
        if (gusts.length > 6) gusts.shift();
      }
    });

    let visible = false;
    new IntersectionObserver((en) => (visible = en[0].isIntersecting)).observe(canvas);

    function render(t) {
      const time = prefersReduced ? 0 : t * 0.001;
      ctx.clearRect(0, 0, W, H);

      const now = performance.now();
      gusts = gusts.filter((g) => now - g.t < 1600);

      for (const b of blades) {
        // ambient wind + a traveling gust wave + mouse gust
        let bend =
          Math.sin(time * b.speed + b.phase + b.x * 0.012) * 6 +
          Math.sin(time * 0.4 + b.x * 0.004) * 9 +
          b.lean * 12;
        const d = Math.abs(b.x - mx);
        if (d < 130) bend += (1 - d / 130) * 26 * (b.x > mx ? 1 : -1);

        // click gusts ripple outward and fade
        for (const g of gusts) {
          const age = (now - g.t) / 1000;
          const dist = Math.abs(b.x - g.x);
          const falloff = Math.exp(-(dist * dist) / (2 * 150 * 150));
          bend += 44 * Math.exp(-age * 2.6) * falloff * (b.x > g.x ? 1 : -1);
        }

        const baseY = H + 2;
        const tipX = b.x + bend;
        const tipY = baseY - b.h;
        const ctrlX = b.x + bend * 0.35;
        const ctrlY = baseY - b.h * 0.55;

        ctx.strokeStyle = b.color;
        ctx.lineWidth = b.w;
        ctx.lineCap = "round";
        ctx.beginPath();
        ctx.moveTo(b.x, baseY);
        ctx.quadraticCurveTo(ctrlX, ctrlY, tipX, tipY);
        ctx.stroke();
      }
    }

    function loop(t) {
      requestAnimationFrame(loop);
      if (visible) render(t);
    }

    seed();
    render(2000); // static first frame, even before rAF fires
    addEventListener("resize", () => { seed(); render(2000); });
    requestAnimationFrame(loop);
  }

  plantGrass("grassHero", { density: 0.22 });
  plantGrass("grassFooter", { density: 0.3 });
})();
