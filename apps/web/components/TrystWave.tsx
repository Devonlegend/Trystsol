"use client";

import { useEffect, useRef } from "react";

const TAU = Math.PI * 2;

type WavePalette = {
  proof: string;
  claim: string;
  lineBase: number;
  lineStep: number;
  dotBase: number;
  dotStep: number;
  sparkBase: number;
  sparkStep: number;
  haloAlpha: number;
  useWhiteCore: boolean;
};

const DARK_PALETTE: WavePalette = {
  proof: "63,227,234",
  claim: "242,182,97",
  lineBase: 0.07,
  lineStep: 0.06,
  dotBase: 0.25,
  dotStep: 0.2,
  sparkBase: 0.35,
  sparkStep: 0.5,
  haloAlpha: 0.22,
  useWhiteCore: true,
};

const LIGHT_PALETTE: WavePalette = {
  proof: "8,145,178",
  claim: "180,83,9",
  lineBase: 0.12,
  lineStep: 0.07,
  dotBase: 0.3,
  dotStep: 0.22,
  sparkBase: 0.45,
  sparkStep: 0.45,
  haloAlpha: 0.18,
  useWhiteCore: false,
};

function clamp(value: number, min: number, max: number) {
  return Math.min(max, Math.max(min, value));
}

function smooth(a: number, b: number, value: number) {
  const n = clamp((value - a) / (b - a), 0, 1);
  return n * n * (3 - 2 * n);
}

/**
 * Decorative hero wave: a claim-to-proof surface with drifting sparks and a
 * verification gate, drawn on canvas. Designed to sit on #050c15.
 */
export function TrystWave() {
  const containerRef = useRef<HTMLDivElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const container = containerRef.current;
    const canvas = canvasRef.current;
    if (!container || !canvas) return;

    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const reduceQuery = window.matchMedia("(prefers-reduced-motion: reduce)");

    let W = 0;
    let H = 0;
    let cols = 0;
    let rows = 0;
    let mid = 0;
    let amp = 0;
    let strokeGrad: CanvasGradient;
    let t = 4;
    let last = 0;
    let frame = 0;
    let paused = reduceQuery.matches;
    let visible = true;
    let palette: WavePalette = DARK_PALETTE;
    let glowClaim = document.createElement("canvas");
    let glowProof = document.createElement("canvas");

    const surface = (u: number, v: number): [number, number, number] => {
      const gate = Math.exp(-((u - 0.5) ** 2) / 0.014);
      const noise = 1 - smooth(0.3, 0.62, u);
      const persp = 0.55 + v * 0.75;
      const x = W / 2 + (u - 0.5) * W * (1.02 + v * 0.5);
      const baseY = mid + (v - 0.5) * amp * 3.1 * (1 - gate * 0.82);

      let h =
        Math.sin(u * 8.5 - t * 0.9 + v * 2.2) * 0.55 +
        Math.sin(u * 4 + v * 6 - t * 0.55) * 0.35;
      h +=
        noise *
        (Math.sin(u * 47 + v * 23 - t * 1.7) * 0.22 +
          Math.sin(u * 83 - v * 41 + t * 1.2) * 0.13);

      const y = baseY + h * amp * persp * (1 - gate * 0.6);
      return [x, y, persp];
    };

    const drawSurface = () => {
      const bands = 4;
      for (let b = 0; b < bands; b++) {
        const lines = new Path2D();
        const dots = new Path2D();

        for (
          let r = Math.floor((rows * b) / bands);
          r < Math.floor((rows * (b + 1)) / bands);
          r++
        ) {
          const v = r / (rows - 1);
          for (let c = 0; c < cols; c++) {
            const [x, y, p] = surface(c / (cols - 1), v);
            if (c) lines.lineTo(x, y);
            else lines.moveTo(x, y);
            const s = p * 1.5;
            dots.rect(x - s / 2, y - s / 2, s, s);
          }
        }

        ctx.globalAlpha = palette.lineBase + b * palette.lineStep;
        ctx.strokeStyle = strokeGrad;
        ctx.lineWidth = 0.8;
        ctx.stroke(lines);

        ctx.globalAlpha = palette.dotBase + b * palette.dotStep;
        ctx.fillStyle = strokeGrad;
        ctx.fill(dots);
      }
      ctx.globalAlpha = 1;
    };

    const sprite = (rgb: string) => {
      const spriteCanvas = document.createElement("canvas");
      spriteCanvas.width = spriteCanvas.height = 32;
      const sctx = spriteCanvas.getContext("2d");
      if (!sctx) return spriteCanvas;

      const grad = sctx.createRadialGradient(16, 16, 0, 16, 16, 16);
      grad.addColorStop(
        0,
        palette.useWhiteCore
          ? "rgba(255,255,255,.95)"
          : `rgba(${rgb},.95)`,
      );
      grad.addColorStop(
        0.18,
        `rgba(${rgb},${palette.useWhiteCore ? ".9" : ".72"})`,
      );
      grad.addColorStop(1, `rgba(${rgb},0)`);
      sctx.fillStyle = grad;
      sctx.fillRect(0, 0, 32, 32);
      return spriteCanvas;
    };

    const sparks = Array.from({ length: 260 }, () => ({
      u: Math.random(),
      v: Math.random(),
      speed: 0.018 + Math.random() * 0.035,
      size: 5 + Math.random() * 9,
    }));

    const drawSparks = (dt: number) => {
      const n = W < 700 ? 110 : sparks.length;
      for (let i = 0; i < n; i++) {
        const s = sparks[i];
        s.u += s.speed * dt;
        if (s.u > 1) {
          s.u -= 1;
          s.v = Math.random();
        }
        const [x, y, p] = surface(s.u, s.v);
        const size = s.size * p;
        ctx.globalAlpha = palette.sparkBase + palette.sparkStep * s.v;
        ctx.drawImage(
          s.u < 0.5 ? glowClaim : glowProof,
          x - size / 2,
          y - size / 2,
          size,
          size,
        );
      }
      ctx.globalAlpha = 1;
    };

    const drawGate = () => {
      const x = W / 2;
      const y = mid;
      const R = clamp(W * 0.045, 26, 46);

      const halo = ctx.createRadialGradient(x, y, 0, x, y, R * 3.4);
      halo.addColorStop(0, `rgba(${palette.proof},${palette.haloAlpha})`);
      halo.addColorStop(1, `rgba(${palette.proof},0)`);
      ctx.fillStyle = halo;
      ctx.fillRect(x - R * 4, y - R * 4, R * 8, R * 8);

      // TrystSol logo mark, drawn in the same geometry as <LogoMark />.
      const size = R * 1.9;
      const s = size / 64;
      const lx = x - size / 2;
      const ly = y - size / 2;

      const bg = ctx.createLinearGradient(lx, ly, lx + 64 * s, ly + 64 * s);
      bg.addColorStop(0, "#0c1a2b");
      bg.addColorStop(1, "#060b13");

      const mark = ctx.createLinearGradient(
        lx + 16 * s,
        ly + 12 * s,
        lx + 50 * s,
        ly + 52 * s,
      );
      mark.addColorStop(0, "#a5f3fc");
      mark.addColorStop(0.45, "#22d3ee");
      mark.addColorStop(1, "#3b82f6");

      const glow = ctx.createRadialGradient(
        x,
        y - 2 * s,
        0,
        x,
        y - 2 * s,
        22 * s,
      );
      glow.addColorStop(0, "rgba(34,211,238,.32)");
      glow.addColorStop(1, "rgba(34,211,238,0)");

      ctx.beginPath();
      ctx.roundRect(lx + 2 * s, ly + 2 * s, 60 * s, 60 * s, 15 * s);
      ctx.fillStyle = bg;
      ctx.fill();
      ctx.strokeStyle = mark;
      ctx.globalAlpha = 0.55;
      ctx.lineWidth = 1.5 * s;
      ctx.stroke();

      ctx.globalAlpha = 1;
      ctx.beginPath();
      ctx.arc(x, y - 2 * s, 22 * s, 0, TAU);
      ctx.fillStyle = glow;
      ctx.fill();

      ctx.save();
      ctx.translate(x, y);
      ctx.rotate((-32 * Math.PI) / 180);
      ctx.beginPath();
      ctx.ellipse(0, 0, 23 * s, 11 * s, 0, 0, TAU);
      ctx.strokeStyle = mark;
      ctx.globalAlpha = 0.55;
      ctx.lineWidth = 1.8 * s;
      ctx.stroke();
      ctx.restore();

      ctx.globalAlpha = 1;
      ctx.beginPath();
      ctx.arc(x + 19.5 * s, y - 12.2 * s, 2.2 * s, 0, TAU);
      ctx.fillStyle = "#67e8f9";
      ctx.fill();

      ctx.beginPath();
      ctx.moveTo(x - 11.5 * s, y + 1 * s);
      ctx.lineTo(x - 3.5 * s, y + 9 * s);
      ctx.lineTo(x + 12.5 * s, y - 9 * s);
      ctx.lineWidth = 5.2 * s;
      ctx.lineCap = "round";
      ctx.lineJoin = "round";
      ctx.strokeStyle = mark;
      ctx.stroke();
    };

    const draw = (dt = 0) => {
      ctx.clearRect(0, 0, W, H);
      drawSurface();
      drawSparks(dt);
      drawGate();
    };

    const buildStrokeGrad = () => {
      strokeGrad = ctx.createLinearGradient(0, 0, W, 0);
      strokeGrad.addColorStop(0, `rgb(${palette.claim})`);
      strokeGrad.addColorStop(0.3, `rgb(${palette.claim})`);
      strokeGrad.addColorStop(0.52, `rgb(${palette.proof})`);
      strokeGrad.addColorStop(1, `rgb(${palette.proof})`);
    };

    const updatePalette = () => {
      palette = document.documentElement.classList.contains("dark")
        ? DARK_PALETTE
        : LIGHT_PALETTE;
      glowClaim = sprite(palette.claim);
      glowProof = sprite(palette.proof);
      if (W > 0 && H > 0) {
        buildStrokeGrad();
        draw();
      }
    };

    const resize = () => {
      W = container.clientWidth;
      H = container.clientHeight;
      if (!W || !H) return;

      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.round(W * dpr);
      canvas.height = Math.round(H * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

      amp = clamp(H * 0.085, 20, 68);
      mid = H * 0.68;
      cols = Math.ceil(W / (W < 700 ? 9 : 12)) + 1;
      rows = W < 700 ? 18 : 30;

      buildStrokeGrad();
      draw();
    };

    const loop = (now: number) => {
      const dt = last ? Math.min((now - last) / 1000, 0.05) : 0.016;
      last = now;
      t += dt;
      draw(dt);
      frame = requestAnimationFrame(loop);
    };

    const sync = () => {
      const shouldRun = !paused && visible && !document.hidden;
      if (shouldRun && !frame) {
        last = 0;
        frame = requestAnimationFrame(loop);
      }
      if (!shouldRun && frame) {
        cancelAnimationFrame(frame);
        frame = 0;
      }
    };

    const onReduceChange = (event: MediaQueryListEvent) => {
      paused = event.matches;
      if (paused) {
        if (frame) {
          cancelAnimationFrame(frame);
          frame = 0;
        }
        draw();
      }
      sync();
    };

    const observer = new IntersectionObserver(
      ([entry]) => {
        visible = entry?.isIntersecting ?? true;
        sync();
      },
      { threshold: 0.05 },
    );
    observer.observe(container);

    const resizeObserver = new ResizeObserver(resize);
    resizeObserver.observe(container);

    const themeObserver = new MutationObserver(updatePalette);
    themeObserver.observe(document.documentElement, {
      attributes: true,
      attributeFilter: ["class"],
    });

    document.addEventListener("visibilitychange", sync);
    reduceQuery.addEventListener("change", onReduceChange);

    updatePalette();
    resize();
    sync();

    return () => {
      cancelAnimationFrame(frame);
      observer.disconnect();
      resizeObserver.disconnect();
      themeObserver.disconnect();
      document.removeEventListener("visibilitychange", sync);
      reduceQuery.removeEventListener("change", onReduceChange);
    };
  }, []);

  return (
    <div
      ref={containerRef}
      aria-hidden="true"
      className="pointer-events-none fixed inset-0 -z-10 overflow-hidden"
    >
      <canvas ref={canvasRef} className="absolute inset-0 h-full w-full" />
    </div>
  );
}
