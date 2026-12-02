import React from "react";
import { Activity, Cpu, Database, ShieldCheck, AlertTriangle, CheckCircle2 } from "lucide-react";
import type { DatasetEntry, HealthData, ModelStatus } from "../types";

interface Props {
  health: HealthData | null;
  modelStatus: ModelStatus | null;
  datasets: DatasetEntry[];
  evalData: any;
  safetySuite: any;
  onNavigate: (page: string) => void;
}

export const DashboardPage: React.FC<Props> = ({
  health,
  modelStatus,
  datasets,
  evalData,
  safetySuite,
  onNavigate,
}) => {
  const readyDatasets = datasets.filter((d) => d.download_status === "ready" || d.download_status === "downloaded").length;
  const baselineC = evalData?.latest?.baselines?.["Baseline C (Rule-Based System)"];
  const t1Acc = baselineC?.task1_indian_100?.exact_match_accuracy;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-white">Clinical Documentation Overview</h1>
          <p className="text-sm text-slate-400 mt-1">
            On-premise Small Language Model workspace — zero external AI API calls, mandatory clinician review.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-500/30 bg-emerald-500/10 px-3 py-1 text-xs font-medium text-emerald-300">
            <ShieldCheck className="h-3.5 w-3.5" />
            {health?.offline_mode ? "Offline Mode Enforced" : "Online Mode"}
          </span>
          <span className="inline-flex items-center gap-1.5 rounded-full border border-slate-700 bg-navy-800 px-3 py-1 text-xs font-medium text-slate-300">
            v{health?.version || "0.1.0"}
          </span>
        </div>
      </div>

      {modelStatus && !modelStatus.loaded && (
        <div className="flex items-start gap-3 rounded-xl border border-amber-500/30 bg-amber-500/10 p-4 text-amber-200">
          <AlertTriangle className="h-5 w-5 shrink-0 text-amber-400 mt-0.5" />
          <div className="text-sm">
            <p className="font-medium text-amber-100">Demo / Rule-Based Mode Active</p>
            <p className="text-amber-200/80 mt-0.5">
              No local LLM weights are currently loaded in memory. Predictions use the deterministic rule-based baseline and are clearly labeled{" "}
              <code className="rounded bg-amber-950/60 px-1.5 py-0.5 text-xs">demo_rule_based</code>. Go to{" "}
              <button onClick={() => onNavigate("models")} className="underline text-emerald-300 hover:text-emerald-200">
                Model Management
              </button>{" "}
              to load Qwen2.5-1.5B-Instruct once downloaded.
            </p>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <div className="rounded-xl border border-slate-800 bg-navy-900/90 p-5">
          <div className="flex items-center justify-between text-slate-400 text-xs font-medium uppercase tracking-wider">
            <span>Model Status</span>
            <Cpu className="h-4 w-4 text-emerald-400" />
          </div>
          <div className="mt-3 text-lg font-semibold text-white">
            {modelStatus?.loaded ? "Local SLM Loaded" : "Demo Rule-Based"}
          </div>
          <div className="mt-1 text-xs text-slate-400 truncate">{modelStatus?.base_model_name || "Qwen/Qwen2.5-1.5B-Instruct"}</div>
          <div className="mt-3 text-xs text-emerald-400">
            Adapter: {modelStatus?.active_adapter || "None"} · Quant: {modelStatus?.quantization || "none"}
          </div>
        </div>

        <div className="rounded-xl border border-slate-800 bg-navy-900/90 p-5">
          <div className="flex items-center justify-between text-slate-400 text-xs font-medium uppercase tracking-wider">
            <span>Compute Hardware</span>
            <Activity className="h-4 w-4 text-emerald-400" />
          </div>
          <div className="mt-3 text-lg font-semibold text-white">
            {modelStatus?.gpu_available ? modelStatus.gpu_name : "CPU Fallback"}
          </div>
          <div className="mt-1 text-xs text-slate-400">
            Active Device: {modelStatus?.device?.toUpperCase() || "CPU"}
          </div>
          <div className="mt-3 text-xs text-slate-300">
            {modelStatus?.gpu_memory_requirement_demonstrated
              ? `≤ 8 GB GPU Verified (${modelStatus.gpu_memory_allocated_gb} GB)`
              : "8 GB CUDA GPU benchmark pending"}
          </div>
        </div>

        <div className="rounded-xl border border-slate-800 bg-navy-900/90 p-5">
          <div className="flex items-center justify-between text-slate-400 text-xs font-medium uppercase tracking-wider">
            <span>Datasets Ready</span>
            <Database className="h-4 w-4 text-emerald-400" />
          </div>
          <div className="mt-3 text-lg font-semibold text-white">
            {readyDatasets} / {datasets.length} Sources
          </div>
          <div className="mt-1 text-xs text-slate-400">Indian 100-item & Task 2 synthetic ready</div>
          <button
            onClick={() => onNavigate("datasets")}
            className="mt-3 text-xs text-emerald-400 hover:text-emerald-300 font-medium"
          >
            Inspect dataset registry →
          </button>
        </div>

        <div className="rounded-xl border border-slate-800 bg-navy-900/90 p-5">
          <div className="flex items-center justify-between text-slate-400 text-xs font-medium uppercase tracking-wider">
            <span>Safety Engine</span>
            <CheckCircle2 className="h-4 w-4 text-emerald-400" />
          </div>
          <div className="mt-3 text-lg font-semibold text-white">
            {safetySuite ? `${safetySuite.passed_cases}/${safetySuite.total_cases} Adversarial Passed` : "Active"}
          </div>
          <div className="mt-1 text-xs text-slate-400">Clinical advice refusal & entity checks</div>
          <button
            onClick={() => onNavigate("safety")}
            className="mt-3 text-xs text-emerald-400 hover:text-emerald-300 font-medium"
          >
            Open Safety & Audit →
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-800 bg-navy-900/90 p-5">
          <h2 className="text-base font-semibold text-white">Recent Evaluation Snapshot</h2>
          <p className="text-xs text-slate-400 mt-1">Only executed evaluations are shown; unrun models display "Not evaluated".</p>
          <div className="mt-4 space-y-3 text-sm">
            <div className="flex items-center justify-between rounded-lg bg-navy-800/70 px-4 py-3">
              <span className="text-slate-300">Baseline A (Untrained Qwen2.5-1.5B)</span>
              <span className="text-xs text-slate-400">Not evaluated</span>
            </div>
            <div className="flex items-center justify-between rounded-lg bg-navy-800/70 px-4 py-3">
              <span className="text-slate-300">Baseline B (7B–14B Open-Weight)</span>
              <span className="text-xs text-slate-400">Not evaluated (Requires &gt;8GB GPU)</span>
            </div>
            <div className="flex items-center justify-between rounded-lg bg-navy-800/70 px-4 py-3">
              <span className="text-slate-300">Baseline C (Rule-Based on Indian 100)</span>
              <span className="font-mono text-xs text-emerald-300">
                {typeof t1Acc === "number" ? `${(t1Acc * 100).toFixed(1)}% Exact Match` : "Not evaluated"}
              </span>
            </div>
          </div>
        </div>

        <div className="rounded-xl border border-slate-800 bg-navy-900/90 p-5">
          <h2 className="text-base font-semibold text-white">Quick Clinical Workflows</h2>
          <p className="text-xs text-slate-400 mt-1">All outputs remain in pending clinician-review state until approved.</p>
          <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2">
            <button
              onClick={() => onNavigate("abbreviation")}
              className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-4 text-left hover:bg-emerald-500/20 transition"
            >
              <div className="text-sm font-semibold text-emerald-300">Abbreviation Resolver</div>
              <div className="text-xs text-slate-300 mt-1">Disambiguate PT, OD, BD, TDS, SOB, R/V using clinical context.</div>
            </button>
            <button
              onClick={() => onNavigate("simplifier")}
              className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-4 text-left hover:bg-emerald-500/20 transition"
            >
              <div className="text-sm font-semibold text-emerald-300">Instruction Simplifier</div>
              <div className="text-xs text-slate-300 mt-1">Simplify discharge notes & translate to Bengali or Hindi.</div>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
