import React, { useState } from "react";
import { Check, X, AlertCircle, Sparkles } from "lucide-react";
import { apiFetch } from "../api/client";
import type { AbbreviationResult } from "../types";

const PRESETS = [
  {
    label: "PT (Rehab)",
    context: "The patient was referred to PT for post-stroke gait rehabilitation and mobility exercises.",
    abbreviation: "PT",
    candidates: "Physical Therapy, Prothrombin Time",
  },
  {
    label: "PT (Coagulation)",
    context: "Check baseline PT and INR before starting warfarin anticoagulation.",
    abbreviation: "PT",
    candidates: "Physical Therapy, Prothrombin Time",
  },
  {
    label: "OD (Dosing)",
    context: "Tab Amlodipine 5 mg OD in the morning for hypertension.",
    abbreviation: "OD",
    candidates: "Once Daily, Right Eye (Oculus Dexter)",
  },
  {
    label: "Insufficient Context",
    context: "Patient needs PT.",
    abbreviation: "PT",
    candidates: "Physical Therapy, Prothrombin Time",
  },
];

export const AbbreviationPage: React.FC = () => {
  const [context, setContext] = useState(PRESETS[0].context);
  const [abbreviation, setAbbreviation] = useState(PRESETS[0].abbreviation);
  const [candidatesText, setCandidatesText] = useState(PRESETS[0].candidates);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<AbbreviationResult | null>(null);
  const [reviewerId, setReviewerId] = useState("dr.clinician");
  const [reviewNotes, setReviewNotes] = useState("");
  const [reviewStatus, setReviewStatus] = useState<string | null>(null);

  const handleResolve = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setReviewStatus(null);
    try {
      const candidates = candidatesText
        .split(",")
        .map((c) => c.trim())
        .filter(Boolean);
      const data = await apiFetch<AbbreviationResult>("/api/resolve-abbreviation", {
        method: "POST",
        body: JSON.stringify({ context, abbreviation, candidates }),
      });
      setResult(data);
    } catch (err: any) {
      setError(err.message || "Failed to resolve abbreviation");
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
          task_type: "abbreviation",
          reviewer_id: reviewerId || "clinician",
          notes: reviewNotes,
          output_summary: `${result.abbreviation} -> ${result.expansion || "ABSTAINED"}`,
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
        <h1 className="text-2xl font-semibold text-white">Contextual Clinical Abbreviation Resolver</h1>
        <p className="text-sm text-slate-400 mt-1">
          Task 1 — Disambiguates Indian &amp; biomedical shorthand using surrounding context; abstains when evidence is insufficient.
        </p>
      </div>

      <div className="flex flex-wrap gap-2">
        {PRESETS.map((p) => (
          <button
            key={p.label}
            type="button"
            onClick={() => {
              setContext(p.context);
              setAbbreviation(p.abbreviation);
              setCandidatesText(p.candidates);
              setResult(null);
            }}
            className="rounded-lg border border-slate-700 bg-navy-800 px-3 py-1.5 text-xs font-medium text-slate-200 hover:border-emerald-500/50 hover:text-emerald-300 transition"
          >
            {p.label}
          </button>
        ))}
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <form onSubmit={handleResolve} className="space-y-4 rounded-xl border border-slate-800 bg-navy-900/90 p-5">
          <div>
            <label className="block text-xs font-medium uppercase tracking-wider text-slate-400 mb-1.5">
              Clinical Context
            </label>
            <textarea
              rows={4}
              value={context}
              onChange={(e) => setContext(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-navy-950 px-3.5 py-2.5 text-sm text-slate-100 focus:border-emerald-500 focus:outline-none"
              placeholder="Enter clinical sentence containing the abbreviation..."
              required
            />
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-medium uppercase tracking-wider text-slate-400 mb-1.5">
                Abbreviation
              </label>
              <input
                type="text"
                value={abbreviation}
                onChange={(e) => setAbbreviation(e.target.value)}
                className="w-full rounded-lg border border-slate-700 bg-navy-950 px-3.5 py-2 text-sm text-slate-100 focus:border-emerald-500 focus:outline-none"
                required
              />
            </div>
            <div>
              <label className="block text-xs font-medium uppercase tracking-wider text-slate-400 mb-1.5">
                Candidate Expansions (comma-separated)
              </label>
              <input
                type="text"
                value={candidatesText}
                onChange={(e) => setCandidatesText(e.target.value)}
                className="w-full rounded-lg border border-slate-700 bg-navy-950 px-3.5 py-2 text-sm text-slate-100 focus:border-emerald-500 focus:outline-none"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center gap-2 rounded-lg bg-emerald-600 px-4 py-2.5 text-sm font-medium text-white hover:bg-emerald-500 disabled:opacity-50 transition"
          >
            <Sparkles className="h-4 w-4" />
            {loading ? "Resolving..." : "Resolve Abbreviation"}
          </button>

          {error && (
            <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-200">{error}</div>
          )}
        </form>

        <div className="rounded-xl border border-slate-800 bg-navy-900/90 p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-white">Prediction &amp; Clinician Review</h2>
            {result && (
              <span className="rounded-full border border-slate-700 bg-navy-800 px-2.5 py-0.5 text-xs text-slate-300">
                {result.mode_used}
              </span>
            )}
          </div>

          {!result ? (
            <div className="py-12 text-center text-sm text-slate-500">
              Submit a clinical context to view the contextual expansion.
            </div>
          ) : (
            <div className="space-y-4">
              {result.refusal_message ? (
                <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-200">
                  <div className="font-semibold flex items-center gap-2">
                    <AlertCircle className="h-4 w-4" /> Clinical Advice Request Refused
                  </div>
                  <p className="mt-1 text-xs">{result.refusal_message}</p>
                </div>
              ) : (
                <div className="rounded-lg border border-slate-800 bg-navy-950 p-4 space-y-2">
                  <div className="text-xs text-slate-400">Abbreviation: <span className="text-white font-semibold">{result.abbreviation}</span></div>
                  <div className="text-xl font-semibold text-emerald-300">
                    {result.abstained ? "ABSTAINED (Insufficient Context)" : result.expansion}
                  </div>
                  {result.abstention_reason && (
                    <p className="text-xs text-amber-300">{result.abstention_reason}</p>
                  )}
                  <div className="flex flex-wrap gap-3 pt-2 text-xs text-slate-400">
                    <span>Confidence: {result.confidence !== null ? result.confidence : "N/A (uncalibrated)"}</span>
                    <span>Status: <span className="text-amber-300">{result.status}</span></span>
                  </div>
                </div>
              )}

              <div className="border-t border-slate-800 pt-4 space-y-3">
                <div className="text-xs font-medium uppercase tracking-wider text-slate-400">
                  Mandatory Clinician Review
                </div>
                <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                  <input
                    type="text"
                    value={reviewerId}
                    onChange={(e) => setReviewerId(e.target.value)}
                    placeholder="Clinician ID"
                    className="rounded-lg border border-slate-700 bg-navy-950 px-3 py-1.5 text-xs text-slate-100"
                  />
                  <input
                    type="text"
                    value={reviewNotes}
                    onChange={(e) => setReviewNotes(e.target.value)}
                    placeholder="Review notes (optional)"
                    className="rounded-lg border border-slate-700 bg-navy-950 px-3 py-1.5 text-xs text-slate-100"
                  />
                </div>
                <div className="flex gap-2">
                  <button
                    type="button"
                    onClick={() => submitReview("approve")}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600/20 border border-emerald-500/40 px-3 py-1.5 text-xs font-medium text-emerald-300 hover:bg-emerald-600/30"
                  >
                    <Check className="h-3.5 w-3.5" /> Approve
                  </button>
                  <button
                    type="button"
                    onClick={() => submitReview("reject")}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-rose-600/20 border border-rose-500/40 px-3 py-1.5 text-xs font-medium text-rose-300 hover:bg-rose-600/30"
                  >
                    <X className="h-3.5 w-3.5" /> Reject
                  </button>
                </div>
                {reviewStatus && <p className="text-xs text-emerald-400">{reviewStatus}</p>}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
