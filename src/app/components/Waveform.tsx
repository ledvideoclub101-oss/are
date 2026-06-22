import { motion } from "motion/react";

interface WaveformProps {
  active: boolean;
  color?: string;
}

const BAR_COUNT = 32;

export function Waveform({ active, color = "#5e8eff" }: WaveformProps) {
  return (
    <div className="flex items-center justify-center gap-[2.5px] w-full" style={{ height: 40 }}>
      {Array.from({ length: BAR_COUNT }).map((_, i) => {
        const center = (BAR_COUNT - 1) / 2;
        const dist   = Math.abs(i - center) / center;
        const baseH  = 3 + (1 - dist) * 12;
        const delay  = (i / BAR_COUNT) * 0.55;

        return (
          <motion.div
            key={i}
            className="rounded-full flex-shrink-0"
            style={{ width: "2px", background: color, originY: 0.5 }}
            animate={
              active
                ? {
                    height: [
                      baseH,
                      baseH + (Math.sin(i * 0.7) * 0.5 + 0.5) * 20 + 4,
                      baseH + (Math.cos(i * 0.5) * 0.5 + 0.5) * 14 + 2,
                      baseH + (Math.sin(i * 1.1) * 0.5 + 0.5) * 22 + 6,
                      baseH,
                    ],
                    opacity: [0.45, 1, 0.75, 1, 0.45],
                  }
                : { height: baseH, opacity: 0.2 }
            }
            transition={
              active
                ? { duration: 0.85 + (i % 4) * 0.12, repeat: Infinity, delay, ease: "easeInOut" }
                : { duration: 0.35 }
            }
          />
        );
      })}
    </div>
  );
}
