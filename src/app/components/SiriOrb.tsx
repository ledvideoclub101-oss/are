import { useEffect, useRef } from "react";
import { motion } from "motion/react";

type OrbState = "idle" | "listening" | "thinking" | "speaking";

interface SiriOrbProps {
  state: OrbState;
  size?: number;
}

const STATE_PALETTES: Record<OrbState, { core: string[]; ring: string; particle: string; arc: string }> = {
  idle:      { core: ["#00ffff", "#005eff", "#7000ff"],     ring: "#00cfff", particle: "#00eeff", arc: "#0044ff" },
  listening: { core: ["#ff2d55", "#ff6a00", "#ffcc00"],     ring: "#ff3a3a", particle: "#ff8800", arc: "#ff2060" },
  thinking:  { core: ["#bf00ff", "#6600ff", "#00bfff"],     ring: "#aa00ff", particle: "#cc44ff", arc: "#5500ff" },
  speaking:  { core: ["#00ffa3", "#00cfff", "#0055ff"],     ring: "#00ffcc", particle: "#00ffaa", arc: "#00aaff" },
};

export function SiriOrb({ state, size = 220 }: SiriOrbProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const animRef   = useRef<number>(0);
  const stateRef  = useRef(state);

  useEffect(() => { stateRef.current = state; }, [state]);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d")!;
    const W = canvas.width;
    const H = canvas.height;
    const cx = W / 2;
    const cy = H / 2;

    // Particle system
    const NUM_PARTICLES = 60;
    const particles = Array.from({ length: NUM_PARTICLES }, (_, i) => ({
      angle: (i / NUM_PARTICLES) * Math.PI * 2,
      radius: W * 0.28 + Math.random() * W * 0.14,
      speed: 0.002 + Math.random() * 0.004,
      size: 1 + Math.random() * 2.5,
      opacity: 0.3 + Math.random() * 0.7,
      drift: (Math.random() - 0.5) * 0.001,
    }));

    // Hex grid points (holographic lattice)
    const hexPoints: { x: number; y: number; phase: number }[] = [];
    for (let row = -3; row <= 3; row++) {
      for (let col = -4; col <= 4; col++) {
        const x = cx + col * W * 0.085 + (row % 2) * W * 0.042;
        const y = cy + row * W * 0.074;
        const dist = Math.hypot(x - cx, y - cy);
        if (dist < W * 0.38)
          hexPoints.push({ x, y, phase: Math.random() * Math.PI * 2 });
      }
    }

    const animate = (t: number) => {
      const time = t * 0.001;
      const st   = stateRef.current;
      const pal  = STATE_PALETTES[st];
      const speed = st === "listening" ? 2.2 : st === "thinking" ? 1.6 : st === "speaking" ? 1.9 : 0.9;

      ctx.clearRect(0, 0, W, H);

      /* ── 1. Deep space background ── */
      const bg = ctx.createRadialGradient(cx, cy, 0, cx, cy, W * 0.5);
      bg.addColorStop(0, "rgba(0,4,20,0.95)");
      bg.addColorStop(1, "rgba(0,0,0,0)");
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, W, H);

      /* ── 2. Holographic hex lattice ── */
      hexPoints.forEach(p => {
        const dist = Math.hypot(p.x - cx, p.y - cy);
        const pulse = 0.3 + 0.7 * Math.abs(Math.sin(time * speed * 0.4 + p.phase));
        const alpha = (1 - dist / (W * 0.42)) * 0.18 * pulse;
        if (alpha <= 0) return;
        ctx.beginPath();
        ctx.arc(p.x, p.y, 1.2, 0, Math.PI * 2);
        ctx.fillStyle = hexColor(pal.ring, alpha);
        ctx.fill();
      });

      /* ── 3. Orbital arcs ── */
      const arcData = [
        { r: W * 0.36, tilt: 0.4,  speed: 0.6,  dash: [W*0.04, W*0.02], width: 0.8, alpha: 0.5 },
        { r: W * 0.31, tilt: -0.7, speed: -0.9, dash: [W*0.02, W*0.03], width: 0.6, alpha: 0.4 },
        { r: W * 0.42, tilt: 1.1,  speed: 0.4,  dash: [W*0.08, W*0.04], width: 0.5, alpha: 0.3 },
        { r: W * 0.25, tilt: -0.2, speed: -1.4, dash: [W*0.01, W*0.015],width: 1.2, alpha: 0.6 },
      ];

      arcData.forEach(arc => {
        ctx.save();
        ctx.translate(cx, cy);
        ctx.rotate(arc.tilt);
        ctx.scale(1, 0.32);
        ctx.rotate(time * arc.speed * speed * 0.5);
        ctx.beginPath();
        ctx.arc(0, 0, arc.r, 0, Math.PI * 2);
        ctx.setLineDash(arc.dash);
        ctx.strokeStyle = hexColor(pal.arc, arc.alpha);
        ctx.lineWidth = arc.width;
        ctx.stroke();
        ctx.setLineDash([]);
        ctx.restore();
      });

      /* ── 4. Rotating energy rings ── */
      [W*0.22, W*0.18, W*0.28].forEach((r, i) => {
        const segments = 8 + i * 4;
        const rot = time * speed * (i % 2 === 0 ? 0.7 : -0.5) + i;
        for (let s = 0; s < segments; s++) {
          const a0 = rot + (s / segments) * Math.PI * 2;
          const a1 = a0 + (Math.PI * 2 / segments) * 0.55;
          const pulse = 0.4 + 0.6 * Math.abs(Math.sin(time * speed * 1.2 + s * 0.8));
          ctx.beginPath();
          ctx.arc(cx, cy, r, a0, a1);
          ctx.strokeStyle = hexColor(pal.ring, 0.55 * pulse);
          ctx.lineWidth = i === 2 ? 1 : 1.5;
          ctx.stroke();
        }
      });

      /* ── 5. Particles ── */
      particles.forEach(p => {
        p.angle += p.speed * speed * (stateRef.current === "listening" ? 2 : 1);
        p.angle += p.drift;
        const x = cx + Math.cos(p.angle) * p.radius;
        const y = cy + Math.sin(p.angle) * p.radius * 0.55;
        const flicker = 0.5 + 0.5 * Math.sin(time * 4 + p.angle * 3);
        ctx.beginPath();
        ctx.arc(x, y, p.size * 0.5, 0, Math.PI * 2);
        ctx.fillStyle = hexColor(pal.particle, p.opacity * flicker * 0.8);
        ctx.fill();
      });

      /* ── 6. Core plasma orb ── */
      ctx.save();
      ctx.beginPath();
      const coreR = W * 0.19;
      const warp  = st === "listening" ? W * 0.02 : st === "speaking" ? W * 0.016 : W * 0.008;
      for (let a = 0; a <= Math.PI * 2; a += 0.015) {
        const r =
          coreR +
          Math.sin(a * 4 + time * speed * 2.1) * warp * 0.6 +
          Math.cos(a * 7 + time * speed * 1.4) * warp * 0.4;
        const x = cx + Math.cos(a) * r;
        const y = cy + Math.sin(a) * r;
        if (a === 0) ctx.moveTo(x, y);
        else         ctx.lineTo(x, y);
      }
      ctx.closePath();
      ctx.clip();

      // Core gradient
      const gx = cx + Math.cos(time * 0.7) * coreR * 0.3;
      const gy = cy + Math.sin(time * 0.9) * coreR * 0.3;
      const coreGrad = ctx.createRadialGradient(gx, gy, 0, cx, cy, coreR * 1.1);
      coreGrad.addColorStop(0,   "#ffffff");
      coreGrad.addColorStop(0.15, pal.core[0]);
      coreGrad.addColorStop(0.5,  pal.core[1]);
      coreGrad.addColorStop(0.85, pal.core[2]);
      coreGrad.addColorStop(1,   "#000010");
      ctx.fillStyle = coreGrad;
      ctx.fillRect(0, 0, W, H);

      // Scanlines
      for (let y = cy - coreR; y < cy + coreR; y += 3) {
        ctx.fillStyle = "rgba(0,0,0,0.07)";
        ctx.fillRect(cx - coreR - 5, y, coreR * 2 + 10, 1);
      }

      // Inner glow
      const innerGlow = ctx.createRadialGradient(cx - coreR * 0.25, cy - coreR * 0.25, 0, cx, cy, coreR);
      innerGlow.addColorStop(0, "rgba(255,255,255,0.55)");
      innerGlow.addColorStop(0.4, "rgba(255,255,255,0.1)");
      innerGlow.addColorStop(1, "rgba(0,0,0,0)");
      ctx.fillStyle = innerGlow;
      ctx.fillRect(0, 0, W, H);
      ctx.restore();

      /* ── 7. Core outer glow ── */
      const outerGlow = ctx.createRadialGradient(cx, cy, coreR * 0.6, cx, cy, coreR * 2.2);
      const glowPulse = 0.5 + 0.5 * Math.sin(time * speed * 0.9);
      outerGlow.addColorStop(0, hexColor(pal.core[0], 0.22 * glowPulse));
      outerGlow.addColorStop(0.5, hexColor(pal.core[1], 0.08 * glowPulse));
      outerGlow.addColorStop(1, "rgba(0,0,0,0)");
      ctx.beginPath();
      ctx.arc(cx, cy, coreR * 2.2, 0, Math.PI * 2);
      ctx.fillStyle = outerGlow;
      ctx.fill();

      /* ── 8. HUD tick marks ── */
      const tickR = W * 0.44;
      for (let i = 0; i < 72; i++) {
        const a = (i / 72) * Math.PI * 2 + time * 0.15;
        const len = i % 6 === 0 ? W * 0.04 : i % 3 === 0 ? W * 0.025 : W * 0.012;
        const alpha = i % 6 === 0 ? 0.55 : 0.2;
        const x1 = cx + Math.cos(a) * tickR;
        const y1 = cy + Math.sin(a) * tickR;
        const x2 = cx + Math.cos(a) * (tickR - len);
        const y2 = cy + Math.sin(a) * (tickR - len);
        ctx.beginPath();
        ctx.moveTo(x1, y1);
        ctx.lineTo(x2, y2);
        ctx.strokeStyle = hexColor(pal.ring, alpha);
        ctx.lineWidth = i % 6 === 0 ? 1.2 : 0.6;
        ctx.stroke();
      }

      /* ── 9. Corner crosshair decorations ── */
      const corners = [
        { x: cx - W * 0.35, y: cy - H * 0.35 },
        { x: cx + W * 0.35, y: cy - H * 0.35 },
        { x: cx - W * 0.35, y: cy + H * 0.35 },
        { x: cx + W * 0.35, y: cy + H * 0.35 },
      ];
      const blink = 0.3 + 0.7 * Math.abs(Math.sin(time * speed * 1.5));
      corners.forEach(({ x, y }) => {
        const len = W * 0.05;
        const flip = x < cx ? 1 : -1;
        const fv   = y < cy ? 1 : -1;
        ctx.strokeStyle = hexColor(pal.ring, 0.4 * blink);
        ctx.lineWidth = 0.8;
        [[x, y, x + flip * len, y], [x, y, x, y + fv * len]].forEach(([x1, y1, x2, y2]) => {
          ctx.beginPath();
          ctx.moveTo(x1, y1);
          ctx.lineTo(x2, y2);
          ctx.stroke();
        });
      });

      animRef.current = requestAnimationFrame(animate);
    };

    animRef.current = requestAnimationFrame(animate);
    return () => cancelAnimationFrame(animRef.current);
  }, []);

  return (
    <motion.div
      className="relative flex items-center justify-center select-none"
      animate={{
        scale: state === "listening" ? [1, 1.04, 1] :
               state === "thinking"  ? [1, 1.02, 1] :
               state === "speaking"  ? [1, 1.03, 0.99, 1] : 1,
      }}
      transition={{ duration: 1.6, repeat: Infinity, ease: "easeInOut" }}
    >
      <canvas
        ref={canvasRef}
        width={size}
        height={size}
        style={{ display: "block" }}
      />
    </motion.div>
  );
}

function hexColor(hex: string, alpha: number): string {
  let h = hex.replace("#", "");
  if (h.length === 3) h = h[0]+h[0]+h[1]+h[1]+h[2]+h[2];
  const r = parseInt(h.slice(0, 2), 16);
  const g = parseInt(h.slice(2, 4), 16);
  const b = parseInt(h.slice(4, 6), 16);
  return `rgba(${r},${g},${b},${Math.max(0, Math.min(1, alpha))})`;
}
