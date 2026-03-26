import React from "react";
import { motion } from "framer-motion";
import { ArrowRight, Sparkles, Wand2 } from "lucide-react";

function cx(...xs) {
  return xs.filter(Boolean).join(" ");
}

export default function HeroSection({
  category,
  setCategory,
  prompt,
  setPrompt,
  useAi,
  setUseAi,
  onGenerate,
  loading
}) {
  const categories = ["EdTech", "Developer Tools", "FinTech", "MedTech"];

  return (
    <section className="relative overflow-hidden rounded-3xl border border-white/10 bg-white/5 p-6 shadow-glowStrong backdrop-blur-md md:p-10">
      <div className="pointer-events-none absolute -left-24 -top-24 h-64 w-64 rounded-full bg-indigo-500/20 blur-3xl" />
      <div className="pointer-events-none absolute -right-24 -top-24 h-64 w-64 rounded-full bg-violet-500/20 blur-3xl" />
      <div className="pointer-events-none absolute -bottom-24 left-1/3 h-72 w-72 rounded-full bg-sky-500/10 blur-3xl" />

      <div className="relative grid gap-8 md:grid-cols-2 md:items-center">
        <div>
          <motion.h1
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6 }}
            className="text-balance text-3xl font-semibold tracking-tight md:text-4xl"
          >
            Architect premium startup concepts with a{" "}
            <span className="bg-gradient-to-r from-indigo-300 via-violet-300 to-sky-300 bg-clip-text text-transparent">
              Hybrid AI Engine
            </span>
            .
          </motion.h1>

          <motion.p
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, delay: 0.08 }}
            className="mt-3 text-sm leading-relaxed text-slate-200/80 md:text-base"
          >
            Generate a full startup blueprint: positioning, problem, solution, audience, monetization, differentiation,
            competitors, domains, and a logo—online or fully offline.
          </motion.p>

          <div className="mt-6 flex flex-wrap items-center gap-3">
            <div className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/5 px-3 py-2 text-xs text-slate-200/80 backdrop-blur-md">
              <Sparkles className="h-4 w-4" />
              SaaS-grade UX
            </div>
            <div className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/5 px-3 py-2 text-xs text-slate-200/80 backdrop-blur-md">
              <Wand2 className="h-4 w-4" />
              AI + Offline fallback
            </div>
          </div>
        </div>

        <div className="rounded-2xl border border-white/10 bg-white/5 p-4 backdrop-blur-md md:p-5">
          <div className="grid gap-3">
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-200/80">Category</label>
              <div className="grid grid-cols-2 gap-2">
                {categories.map((c) => (
                  <button
                    key={c}
                    type="button"
                    onClick={() => setCategory(c)}
                    className={cx(
                      "rounded-xl border px-3 py-2 text-left text-sm transition",
                      category === c
                        ? "border-indigo-400/40 bg-gradient-to-r from-indigo-500/20 to-violet-500/15 shadow-glow"
                        : "border-white/10 bg-white/5 hover:bg-white/10"
                    )}
                  >
                    <div className="font-medium">{c}</div>
                    <div className="text-xs text-slate-200/65">Focus your startup domain</div>
                  </button>
                ))}
              </div>
            </div>

            <div>
              <label className="mb-1 block text-xs font-medium text-slate-200/80">Extra prompt (optional)</label>
              <textarea
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                rows={3}
                placeholder='Example: "B2B SaaS for EU market, privacy-first, under $10k MVP budget"'
                className="w-full resize-none rounded-xl border border-white/10 bg-slate-950/40 px-3 py-2 text-sm text-slate-100 outline-none ring-0 placeholder:text-slate-400/60 focus:border-indigo-400/40"
              />
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3">
              <button
                type="button"
                onClick={() => setUseAi((v) => !v)}
                className={cx(
                  "inline-flex items-center gap-2 rounded-xl border px-3 py-2 text-xs transition",
                  useAi
                    ? "border-indigo-400/40 bg-indigo-500/10 text-slate-100"
                    : "border-white/10 bg-white/5 text-slate-200/75 hover:bg-white/10"
                )}
                aria-pressed={useAi}
              >
                <span
                  className={cx(
                    "h-2 w-2 rounded-full",
                    useAi ? "bg-indigo-300 shadow-[0_0_0_4px_rgba(99,102,241,0.18)]" : "bg-slate-400/70"
                  )}
                />
                {useAi ? "AI enabled (Gemini if key set)" : "Offline-only (Fallback DB)"}
              </button>

              <button
                type="button"
                onClick={onGenerate}
                disabled={loading}
                className={cx(
                  "inline-flex items-center justify-center gap-2 rounded-xl px-4 py-2 text-sm font-medium transition",
                  loading
                    ? "cursor-not-allowed bg-white/10 text-slate-200/60"
                    : "bg-gradient-to-r from-indigo-500 to-violet-500 text-white shadow-glowStrong hover:brightness-110"
                )}
              >
                Generate Blueprint
                <ArrowRight className="h-4 w-4" />
              </button>
            </div>

            <div className="text-xs text-slate-300/60">
              Backend endpoint: <span className="text-slate-200/80">POST http://localhost:8000/api/generate</span>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
