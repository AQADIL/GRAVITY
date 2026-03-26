import React, { useEffect } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { X } from "lucide-react";

function cx(...xs) {
  return xs.filter(Boolean).join(" ");
}

function Slide({ title, children }) {
  return (
    <div className="rounded-3xl border border-white/10 bg-gradient-to-br from-white/8 to-white/3 p-6 shadow-glow backdrop-blur-md">
      <div className="text-xs font-medium text-slate-200/70">Slide</div>
      <div className="mt-1 text-xl font-semibold tracking-tight text-slate-50">{title}</div>
      <div className="mt-4 text-sm leading-relaxed text-slate-100/90">{children}</div>
    </div>
  );
}

export default function PitchDeckModal({ open, onClose, data }) {
  useEffect(() => {
    function onKey(e) {
      if (e.key === "Escape") onClose?.();
    }
    if (open) window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  async function onDownloadPdf() {
    if (!data) return;
    const res = await fetch("/api/pitchdeck/pdf", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data)
    });
    if (!res.ok) {
      let detail = "";
      try {
        const j = await res.json();
        detail = j?.detail ? String(j.detail) : "";
      } catch {
        // ignore
      }
      const msg = `PDF export failed: ${res.status}${detail ? ` — ${detail}` : ""}`;
      console.error(msg);
      alert(msg);
      throw new Error(msg);
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${data.startup_name || "gravity"}_pitchdeck.pdf`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  }

  async function onDownloadPptx() {
    if (!data) return;
    const res = await fetch("/api/pitchdeck/pptx", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data)
    });
    if (!res.ok) {
      let detail = "";
      try {
        const j = await res.json();
        detail = j?.detail ? String(j.detail) : "";
      } catch {
        // ignore
      }
      const msg = `PPTX export failed: ${res.status}${detail ? ` — ${detail}` : ""}`;
      console.error(msg);
      alert(msg);
      throw new Error(msg);
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${data.startup_name || "nexusai"}_pitchdeck.pptx`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  }

  return (
    <AnimatePresence>
      {open ? (
        <motion.div
          className="fixed inset-0 z-50 flex items-center justify-center p-4 md:p-8"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          aria-modal="true"
          role="dialog"
        >
          <div className="absolute inset-0 bg-slate-950/70 backdrop-blur-sm" onClick={onClose} />

          <motion.div
            className="relative w-full max-w-6xl overflow-hidden rounded-3xl border border-white/10 bg-slate-900/60 shadow-glowStrong backdrop-blur-md"
            initial={{ opacity: 0, y: 16, scale: 0.98 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 10, scale: 0.99 }}
            transition={{ duration: 0.25 }}
          >
            <div className="flex items-center justify-between gap-3 border-b border-white/10 px-5 py-4">
              <div className="min-w-0">
                <div className="text-sm font-medium text-slate-100">Pitch Deck</div>
                <div className="mt-1 text-xs text-slate-200/70">
                  {data?.startup_name ? `${data.startup_name} — ${data.tagline}` : "No data loaded"}
                </div>
              </div>

              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => onDownloadPdf()}
                  disabled={!data}
                  className={cx(
                    "inline-flex items-center justify-center rounded-xl border border-white/10 bg-white/5 px-3 py-2 text-xs text-slate-100 transition",
                    !data ? "opacity-50" : "hover:bg-white/10"
                  )}
                >
                  Download PDF
                </button>

                <button
                  type="button"
                  onClick={() => onDownloadPptx()}
                  disabled={!data}
                  className={cx(
                    "inline-flex items-center justify-center rounded-xl border border-white/10 bg-white/5 px-3 py-2 text-xs text-slate-100 transition",
                    !data ? "opacity-50" : "hover:bg-white/10"
                  )}
                >
                  Download PPTX
                </button>

              <button
                type="button"
                onClick={onClose}
                className={cx(
                  "inline-flex items-center justify-center rounded-xl border border-white/10 bg-white/5 p-2 text-slate-100 transition",
                  "hover:bg-white/10"
                )}
                aria-label="Close"
              >
                <X className="h-5 w-5" />
              </button>
              </div>
            </div>

            <div className="max-h-[78vh] overflow-auto p-5">
              {!data ? (
                <div className="rounded-2xl border border-white/10 bg-white/5 p-4 text-sm text-slate-200/75">
                  Generate an idea first, then open the pitch deck.
                </div>
              ) : (
                <div className="grid gap-4 md:grid-cols-2">
                  <Slide title="1) The Big Idea">
                    <div className="text-slate-50">
                      <div className="text-lg font-semibold">{data.startup_name}</div>
                      <div className="mt-1 text-sm text-slate-200/80">{data.tagline}</div>
                    </div>
                    <div className="mt-4 rounded-2xl border border-white/10 bg-slate-950/30 p-4">
                      <div className="text-xs font-medium text-slate-200/70">One-liner</div>
                      <div className="mt-2">{data.solution}</div>
                    </div>
                  </Slide>

                  <Slide title="2) Problem">
                    <div className="rounded-2xl border border-white/10 bg-slate-950/30 p-4">{data.problem_statement}</div>
                    <div className="mt-4 text-xs text-slate-200/70">
                      Focus: pain intensity + frequency + current workaround costs.
                    </div>
                  </Slide>

                  <Slide title="3) Solution & Audience">
                    <div className="rounded-2xl border border-white/10 bg-slate-950/30 p-4">
                      <div className="text-xs font-medium text-slate-200/70">Solution</div>
                      <div className="mt-2">{data.solution}</div>
                      <div className="mt-4 text-xs font-medium text-slate-200/70">Target Audience</div>
                      <div className="mt-2">{data.target_audience}</div>
                    </div>
                  </Slide>

                  <Slide title="4) Business Model & Moat">
                    <div className="rounded-2xl border border-white/10 bg-slate-950/30 p-4">
                      <div className="text-xs font-medium text-slate-200/70">Monetization</div>
                      <div className="mt-2">{data.monetization_model}</div>
                      <div className="mt-4 text-xs font-medium text-slate-200/70">Unique Advantage</div>
                      <div className="mt-2">{data.unique_advantage}</div>
                    </div>
                  </Slide>

                  <Slide title="5) Market Anchors & Brand">
                    <div className="rounded-2xl border border-white/10 bg-slate-950/30 p-4">
                      <div className="text-xs font-medium text-slate-200/70">Competitors</div>
                      <div className="mt-2 grid gap-2">
                        {data.competitors.map((c) => (
                          <div key={c} className="rounded-xl border border-white/10 bg-white/5 px-3 py-2">
                            {c}
                          </div>
                        ))}
                      </div>

                      <div className="mt-4 text-xs font-medium text-slate-200/70">Domains</div>
                      <div className="mt-2 grid gap-2">
                        {data.domain_suggestions.map((d) => (
                          <div key={d} className="rounded-xl border border-white/10 bg-white/5 px-3 py-2">
                            {d}
                          </div>
                        ))}
                      </div>

                      <div className="mt-4 flex items-center gap-3">
                        <img
                          src={data.logo_url}
                          alt="Logo"
                          className="h-14 w-14 rounded-2xl border border-white/10 bg-white/5 object-cover"
                        />
                        <div className="min-w-0">
                          <div className="text-xs font-medium text-slate-200/70">Logo</div>
                          <div className="mt-1 text-xs text-slate-200/60 break-all">{data.logo_url}</div>
                        </div>
                      </div>
                    </div>
                  </Slide>
                </div>
              )}
            </div>
          </motion.div>
        </motion.div>
      ) : null}
    </AnimatePresence>
  );
}
