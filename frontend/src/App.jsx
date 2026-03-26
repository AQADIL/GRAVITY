import React, { useMemo, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { Sparkles, ShieldCheck, Zap } from "lucide-react";
import HeroSection from "./components/HeroSection.jsx";
import GenerationLoader from "./components/GenerationLoader.jsx";
import ResultDashboard from "./components/ResultDashboard.jsx";
import PitchDeckModal from "./components/PitchDeckModal.jsx";
import GravityBackground from "./components/GravityBackground.jsx";

const API_BASE = "";

function cx(...xs) {
  return xs.filter(Boolean).join(" ");
}

export default function App() {
  const [category, setCategory] = useState("Developer Tools");
  const [prompt, setPrompt] = useState("");
  const [useAi, setUseAi] = useState(true);

  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [pitchOpen, setPitchOpen] = useState(false);

  const statusBadges = useMemo(() => {
    const engine = result?.meta?.engine;
    const aiAttempted = result?.meta?.ai_attempted;
    const aiError = result?.meta?.ai_error;

    const items = [];
    if (!result) return items;

    if (engine === "gemini_text_generation") {
      items.push({
        icon: Sparkles,
        label: "AI Mode",
        sub: "Gemini текст",
        tone: "from-indigo-500/35 to-violet-500/25"
      });
    } else {
      items.push({
        icon: ShieldCheck,
        label: "Offline Mode",
        sub: "Fallback DB",
        tone: "from-emerald-500/25 to-sky-500/15"
      });
    }

    if (aiAttempted && aiError) {
      items.push({
        icon: Zap,
        label: "AI Fallback",
        sub: "ключ не задан/ошибка",
        tone: "from-amber-500/20 to-rose-500/15"
      });
    }

    return items;
  }, [result]);

  async function onGenerate() {
    setError("");
    setLoading(true);
    setResult(null);

    try {
      const res = await fetch(`${API_BASE}/api/generate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ category, prompt: prompt.trim() || null, use_ai: useAi })
      });

      if (!res.ok) {
        const detail = await res.json().catch(() => ({}));
        throw new Error(detail?.detail || `Request failed: ${res.status}`);
      }

      const data = await res.json();
      setResult(data);
    } catch (e) {
      setError(e?.message || "Unknown error");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="relative min-h-screen">
      <GravityBackground />
      <div className="mx-auto w-full max-w-6xl px-4 pb-10 pt-8 md:px-6">
        <header className="flex items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="relative">
              <div className="h-10 w-10 rounded-xl bg-gradient-to-br from-indigo-500 to-violet-500 shadow-glowStrong" />
              <div className="absolute inset-0 rounded-xl bg-white/10 blur-[10px]" />
            </div>
            <div>
              <div className="text-lg font-semibold tracking-tight">GRAVITY</div>
              <div className="text-xs text-slate-300/80">Startup concepts, pitch-ready</div>
            </div>
          </div>

          <div className="hidden items-center gap-2 md:flex">
            {statusBadges.map((b, idx) => {
              const Icon = b.icon;
              return (
                <div
                  key={idx}
                  className={cx(
                    "flex items-center gap-2 rounded-xl border border-white/10 bg-white/5 px-3 py-2 backdrop-blur-md shadow-glow",
                    "bg-gradient-to-r",
                    b.tone
                  )}
                >
                  <Icon className="h-4 w-4 text-slate-100" />
                  <div className="leading-tight">
                    <div className="text-xs font-medium">{b.label}</div>
                    <div className="text-[11px] text-slate-200/75">{b.sub}</div>
                  </div>
                </div>
              );
            })}
          </div>
        </header>

        <main className="mt-8">
          <HeroSection
            category={category}
            setCategory={setCategory}
            prompt={prompt}
            setPrompt={setPrompt}
            useAi={useAi}
            setUseAi={setUseAi}
            onGenerate={onGenerate}
            loading={loading}
          />

          <AnimatePresence mode="wait">
            {loading ? (
              <motion.div
                key="loader"
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -8 }}
                className="mt-8"
              >
                <GenerationLoader />
              </motion.div>
            ) : null}
          </AnimatePresence>

          {error ? (
            <div className="mt-6 rounded-2xl border border-rose-500/25 bg-rose-500/10 p-4 text-sm text-rose-100 backdrop-blur-md">
              {error}
            </div>
          ) : null}

          {result ? (
            <div className="mt-8">
              <ResultDashboard data={result} onOpenPitch={() => setPitchOpen(true)} />
            </div>
          ) : null}
        </main>

        <footer className="mt-12 border-t border-white/10 pt-6 text-center text-xs text-slate-300/75">
          Made with ❤️ by Arman Kaldanuly
        </footer>
      </div>

      <PitchDeckModal open={pitchOpen} onClose={() => setPitchOpen(false)} data={result} />
    </div>
  );
}
