import React, { useMemo, useState } from "react";
import { motion } from "framer-motion";
import { Globe, Presentation, Radar, Rocket, Shield, Sparkles } from "lucide-react";

function cx(...xs) {
  return xs.filter(Boolean).join(" ");
}

function TabButton({ active, onClick, icon: Icon, title, subtitle }) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={cx(
        "flex w-full items-start gap-3 rounded-2xl border p-4 text-left transition md:w-auto md:min-w-[220px]",
        active
          ? "border-indigo-400/35 bg-gradient-to-r from-indigo-500/15 to-violet-500/10 shadow-glow"
          : "border-white/10 bg-white/5 hover:bg-white/10"
      )}
    >
      <div
        className={cx(
          "flex h-10 w-10 items-center justify-center rounded-xl border",
          active ? "border-indigo-400/30 bg-indigo-500/10" : "border-white/10 bg-slate-950/30"
        )}
      >
        <Icon className={cx("h-5 w-5", active ? "text-indigo-200" : "text-slate-300/70")} />
      </div>
      <div>
        <div className="text-sm font-medium">{title}</div>
        <div className="mt-1 text-xs text-slate-200/65">{subtitle}</div>
      </div>
    </button>
  );
}

function Field({ label, value }) {
  return (
    <div className="rounded-2xl border border-white/10 bg-white/5 p-4 backdrop-blur-md">
      <div className="text-xs font-medium text-slate-200/75">{label}</div>
      <div className="mt-2 whitespace-pre-wrap text-sm leading-relaxed text-slate-100">{value}</div>
    </div>
  );
}

export default function ResultDashboard({ data, onOpenPitch }) {
  const [tab, setTab] = useState("overview");

  const engineLabel = useMemo(() => {
    const engine = data?.meta?.engine;
    if (engine === "gemini_text_generation") return { title: "AI Mode", icon: Sparkles, hint: "Gemini текст" };
    return { title: "Offline Mode", icon: Shield, hint: "Fallback DB" };
  }, [data]);

  const EngineIcon = engineLabel.icon;

  return (
    <section className="grid gap-6">
      <div className="rounded-3xl border border-white/10 bg-white/5 p-6 shadow-glowStrong backdrop-blur-md md:p-7">
        <div className="flex flex-col justify-between gap-4 md:flex-row md:items-start">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <div className="text-2xl font-semibold tracking-tight md:text-3xl">{data.startup_name}</div>
              <div className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/5 px-3 py-1 text-xs text-slate-200/80">
                <EngineIcon className="h-4 w-4" />
                {engineLabel.title} • {engineLabel.hint}
              </div>
            </div>
            <div className="mt-2 text-sm text-slate-200/80 md:text-base">{data.tagline}</div>

            {data?.meta?.ai_error ? (
              <div className="mt-3 rounded-2xl border border-amber-500/25 bg-amber-500/10 p-3 text-xs text-amber-100">
                AI error → fallback used: {data.meta.ai_error}
              </div>
            ) : null}
          </div>

          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={onOpenPitch}
              className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-indigo-500 to-violet-500 px-4 py-2 text-sm font-medium text-white shadow-glowStrong hover:brightness-110"
            >
              <Presentation className="h-4 w-4" />
              View Pitch Deck
            </button>
          </div>
        </div>
      </div>

      <div className="flex flex-col gap-2 md:flex-row md:flex-wrap">
        <TabButton
          active={tab === "overview"}
          onClick={() => setTab("overview")}
          icon={Rocket}
          title="Overview"
          subtitle="Problem, solution, audience, monetization"
        />
        <TabButton
          active={tab === "market"}
          onClick={() => setTab("market")}
          icon={Radar}
          title="Market Analysis"
          subtitle="Competitors + advantage positioning"
        />
        <TabButton
          active={tab === "branding"}
          onClick={() => setTab("branding")}
          icon={Globe}
          title="Branding"
          subtitle="Logo + domain suggestions"
        />
      </div>

      <motion.div
        key={tab}
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.35 }}
        className="grid gap-4 md:grid-cols-2"
      >
        {tab === "overview" ? (
          <>
            <Field label="Problem Statement" value={data.problem_statement} />
            <Field label="Solution" value={data.solution} />
            <Field label="Target Audience" value={data.target_audience} />
            <Field label="Monetization Model" value={data.monetization_model} />
          </>
        ) : null}

        {tab === "market" ? (
          <>
            <Field label="Unique Advantage" value={data.unique_advantage} />
            <div className="rounded-2xl border border-white/10 bg-white/5 p-4 backdrop-blur-md">
              <div className="flex items-center justify-between gap-3">
                <div className="text-xs font-medium text-slate-200/75">Competitors</div>
                <div className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/5 px-3 py-1 text-[11px] text-slate-200/70">
                  <Shield className="h-3.5 w-3.5" />
                  3 reference points
                </div>
              </div>
              <div className="mt-3 grid gap-2">
                {data.competitors.map((c) => (
                  <div
                    key={c}
                    className="rounded-xl border border-white/10 bg-slate-950/30 px-3 py-2 text-sm text-slate-100"
                  >
                    {c}
                  </div>
                ))}
              </div>

              <div className="mt-4 rounded-xl border border-white/10 bg-white/5 p-3 text-xs text-slate-200/70">
                Tip: Use competitors as *anchors*—then your advantage becomes a crisp wedge.
              </div>
            </div>
          </>
        ) : null}

        {tab === "branding" ? (
          <>
            <div className="rounded-2xl border border-white/10 bg-white/5 p-4 backdrop-blur-md">
              <div className="text-xs font-medium text-slate-200/75">Logo</div>
              <div className="mt-3 overflow-hidden rounded-2xl border border-white/10 bg-slate-950/30 p-4">
                <div className="flex items-center gap-4">
                  <img
                    src={data.logo_url}
                    alt="Logo"
                    className="h-16 w-16 rounded-2xl border border-white/10 bg-white/5 object-cover"
                  />
                  <div className="min-w-0">
                    <div className="text-sm font-medium text-slate-100">Brand Mark</div>
                    <div className="mt-1 text-xs text-slate-200/65 break-all">{data.logo_url}</div>
                  </div>
                </div>
              </div>

              <div className="mt-4 flex items-center gap-2 text-xs text-slate-200/70">
                <Rocket className="h-4 w-4" />
                Replace with a real image API when ready (backend stub included).
              </div>
            </div>

            <div className="rounded-2xl border border-white/10 bg-white/5 p-4 backdrop-blur-md">
              <div className="text-xs font-medium text-slate-200/75">Domain Suggestions</div>
              <div className="mt-3 grid gap-2">
                {data.domain_suggestions.map((d) => (
                  <div
                    key={d}
                    className="flex items-center justify-between rounded-xl border border-white/10 bg-slate-950/30 px-3 py-2"
                  >
                    <div className="text-sm text-slate-100">{d}</div>
                    <div className="text-[11px] text-slate-200/60">available-sounding</div>
                  </div>
                ))}
              </div>

              <div className="mt-4 rounded-xl border border-indigo-400/20 bg-indigo-500/10 p-3 text-xs text-indigo-100/90">
                Pro note: Buy 1 primary + 1 defensive domain early to prevent brand squatting.
              </div>
            </div>
          </>
        ) : null}
      </motion.div>
    </section>
  );
}
