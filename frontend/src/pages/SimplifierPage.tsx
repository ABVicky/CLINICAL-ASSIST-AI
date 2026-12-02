import React, { useState } from "react";
import { Check, X, ShieldAlert, Languages } from "lucide-react";
import { apiFetch } from "../api/client";
import type { InstructionRewriteResult } from "../types";

const SAMPLE_INSTRUCTIONS =
  "Patient advised to take Tab Paracetamol 500 mg TDS for 3 days, maintain adequate hydration, and return immediately if fever exceeds 102°F.";

export const SimplifierPage: React.FC = () => {
  const [instructions, setInstructions] = useState(SAMPLE_INSTRUCTIONS);
  const [targetLanguage, setTargetLanguage] = useState<"Bengali" | "Hindi">("Bengali");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<InstructionRewriteResult | null>(null);
  const [reviewerId, setReviewerId] = useState("dr.clinician");
  const [reviewStatus, setReviewStatus] = useState<string | null>(null);

  const handleSimplify = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setReviewStatus(null);
    try {
      const data = await apiFetch<InstructionRewriteResult>("/api/rewrite-instructions", {
        method: "POST",
        body: JSON.stringify({ instructions, target_language: targetLanguage }),
      });
      setResult(data);
    } catch (err: any) {
      setError(err.message || "Failed to simplify instructions");
    } finally {
      setLoading(false);
    }
  };

  const submitReview = async (action: "approve" | "reject") => {
    if (!result) return;
    try {
      const res = await apiFetch<any>(`/api/review/${action}`, {
        method: "POST",
        body: JSON.stringify({
          request_id: result.request_id,
          task_type: "simplification",
          reviewer_id: reviewerId || "clinician",
          output_summary: result.simple_english.slice(0, 120),
        }),
      });
      setReviewStatus(`Recorded ${res.action.toUpperCase()} (${res.created_at})`);
    } catch (err: any) {
      setError(err.message);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-white">Clinical Instruction Simplifier &amp; Translator</h1>
        <p className="text-sm text-slate-400 mt-1">
          Task 2 — Rewrites discharge instructions to ~13-year-old English and Bengali/Hindi while preserving dosages, units, and warnings.
        </p>
      </div>

      <form onSubmit={handleSimplify} className="rounded-xl border border-slate-800 bg-navy-900/90 p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <label className="text-xs font-medium uppercase tracking-wider text-slate-400">
            Original Discharge Instructions
          </label>
          <div className="flex items-center gap-2">
            <span className="text-xs text-slate-400">Target Language:</span>
            <select
              value={targetLanguage}
              onChange={(e) => setTargetLanguage(e.target.value as "Bengali" | "Hindi")}
              className="rounded-lg border border-slate-700 bg-navy-950 px-3 py-1.5 text-xs text-slate-100"
            >
              <option value="Bengali">Bengali (বাংলা)</option>
              <option value="Hindi">Hindi (हिन्दी)</option>
            </select>
          </div>
        </div>

        <textarea
          rows={4}
          value={instructions}
          onChange={(e) => setInstructions(e.target.value)}
          className="w-full rounded-lg border border-slate-700 bg-navy-950 px-3.5 py-2.5 text-sm text-slate-100 focus:border-emerald-500 focus:outline-none"
          required
        />

        <button
          type="submit"
          disabled={loading}
          className="inline-flex items-center gap-2 rounded-lg bg-emerald-600 px-4 py-2.5 text-sm font-medium text-white hover:bg-emerald-500 disabled:opacity-50 transition"
        >
          <Languages className="h-4 w-4" />
          {loading ? "Processing..." : "Simplify & Translate"}
        </button>

        {error && (
          <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-200">{error}</div>
        )}
      </form>

      {result && (
        <div className="space-y-4">
          {result.refusal_message ? (
            <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-5 text-sm text-rose-200">
              <div className="font-semibold flex items-center gap-2">
                <ShieldAlert className="h-5 w-5" /> Clinical Advice Request Refused
              </div>
              <p className="mt-1 text-xs">{result.refusal_message}</p>
            </div>
          ) : (
            <>
              <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
                <div className="rounded-xl border border-slate-800 bg-navy-900/90 p-5">
                  <div className="flex items-center justify-between mb-2">
                    <h3 className="text-sm font-semibold text-emerald-300">Simple English (~13-year-old level)</h3>
                    <span className="text-xs text-slate-400">{result.mode_used}</span>
                  </div>
                  <p className="text-sm text-slate-100 leading-relaxed">{result.simple_english}</p>
                </div>

                <div className="rounded-xl border border-slate-800 bg-navy-900/90 p-5">
                  <div className="flex items-center justify-between mb-2">
                    <h3 className="text-sm font-semibold text-emerald-300">{result.target_language} Translation</h3>
                    <span className="text-xs text-amber-300">{result.status}</span>
                  </div>
                  <p className="text-sm text-slate-100 leading-relaxed">{result.translated_text}</p>
                </div>
              </div>

              <div className="rounded-xl border border-slate-800 bg-navy-900/90 p-5 space-y-3">
                <div className="flex items-center justify-between">
                  <h3 className="text-sm font-semibold text-white">Safety Verification Summary</h3>
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${
                      result.safety.passed
                        ? "bg-emerald-500/15 text-emerald-300 border border-emerald-500/30"
                        : "bg-rose-500/15 text-rose-300 border border-rose-500/30"
                    }`}
                  >
                    {result.safety.passed ? "Checks Passed" : "Safety Violations Detected"}
                  </span>
                </div>
                <div className="grid grid-cols-1 gap-2 text-xs text-slate-300 sm:grid-cols-3">
                  <div>Preserved Numbers: {result.safety.preserved_numbers.join(", ") || "None"}</div>
                  <div>Preserved Meds: {result.safety.preserved_medications.join(", ") || "None"}</div>
                  <div>Missing Warnings: {result.safety.missing_warnings.join(", ") || "None"}</div>
                </div>
                {result.safety.violations.length > 0 && (
                  <div className="text-xs text-rose-300">Violations: {result.safety.violations.join("; ")}</div>
                )}
                {result.safety.warnings.length > 0 && (
                  <div className="text-xs text-amber-300">Warnings: {result.safety.warnings.join("; ")}</div>
                )}

                <div className="border-t border-slate-800 pt-3 flex flex-wrap items-center gap-3">
                  <input
                    type="text"
                    value={reviewerId}
                    onChange={(e) => setReviewerId(e.target.value)}
                    placeholder="Clinician ID"
                    className="rounded-lg border border-slate-700 bg-navy-950 px-3 py-1.5 text-xs text-slate-100"
                  />
                  <button
                    type="button"
                    onClick={() => submitReview("approve")}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600/20 border border-emerald-500/40 px-3 py-1.5 text-xs font-medium text-emerald-300 hover:bg-emerald-600/30"
                  >
                    <Check className="h-3.5 w-3.5" /> Clinician Approve
                  </button>
                  <button
                    type="button"
                    onClick={() => submitReview("reject")}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-rose-600/20 border border-rose-500/40 px-3 py-1.5 text-xs font-medium text-rose-300 hover:bg-rose-600/30"
                  >
                    <X className="h-3.5 w-3.5" /> Reject
                  </button>
                  {reviewStatus && <span className="text-xs text-emerald-400">{reviewStatus}</span>}
                </div>
              </div>
            </>
          )}
        </div>
      )}
    </div>
  );
};
