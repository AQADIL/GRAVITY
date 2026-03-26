import React, { useEffect, useMemo, useState } from "react";
import { motion } from "framer-motion";
import { Cpu, Search, Shapes, Target, Wand2 } from "lucide-react";

function cx(...xs) {
  return xs.filter(Boolean).join(" ");
}

export default function GenerationLoader() {
  const steps = useMemo(
    () => [
      { icon: Cpu, text: "Synthesizing business model primitives..." },
      { icon: Target, text: "Calibrating target audience & positioning..." },
      { icon: Search, text: "Analyzing competitors & differentiation..." },
      { icon: Shapes, text: "Drafting brand system & domain ideas..." },
      { icon: Wand2, text: "Generating logo concept..." }
    ],
    []
  );

  const [idx, setIdx] = useState(0);

  useEffect(() => {
    const t = setInterval(() => setIdx((v) => (v + 1) % steps.length), 950);
    return () => clearInterval(t);
  }, [steps.length]);

  return (
    <div className="rounded-3xl border border-white/10 bg-white/5 p-6 shadow-glow backdrop-blur-md">
      <div className="flex items-center justify-between gap-4">
        <div>
          <div className="text-sm font-medium text-slate-100">NexusAI is thinking</div>
          <div className="mt-1 text-xs text-slate-300/70">Multi-step generation simulation (premium SaaS feel)</div>
        </div>

        <motion.div
          className="h-10 w-10 rounded-2xl bg-gradient-to-br from-indigo-500/40 to-violet-500/35"
          animate={{ rotate: 360 }}
          transition={{ repeat: Infinity, ease: "linear", duration: 1.4 }}
        />
      </div>

      <div className="mt-5 grid gap-2">
        {steps.map((s, i) => {
          const Icon = s.icon;
          const active = i === idx;
          return (
            <div
              key={s.text}
              className={cx(
                "flex items-center gap-3 rounded-2xl border px-3 py-3 transition",
                active
                  ? "border-indigo-400/35 bg-gradient-to-r from-indigo-500/15 to-violet-500/10"
                  : "border-white/10 bg-white/5"
              )}
            >
              <div
                className={cx(
                  "flex h-9 w-9 items-center justify-center rounded-xl border",
                  active ? "border-indigo-400/30 bg-indigo-500/10" : "border-white/10 bg-slate-950/30"
                )}
              >
                <Icon className={cx("h-4 w-4", active ? "text-indigo-200" : "text-slate-300/70")} />
              </div>

              <div className="flex-1">
                <div className={cx("text-sm", active ? "text-slate-100" : "text-slate-200/75")}>{s.text}</div>
                <div className="mt-1 h-1.5 w-full overflow-hidden rounded-full bg-white/5">
                  <motion.div
                    className={cx("h-full rounded-full", active ? "bg-indigo-400/60" : "bg-white/10")}
                    initial={{ width: "12%" }}
                    animate={{ width: active ? "100%" : "35%" }}
                    transition={{ duration: 0.85, ease: "easeInOut" }}
                  />
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
