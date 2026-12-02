import React, { useState } from "react";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from "recharts";
import { Play, Download } from "lucide-react";
import { apiFetch } from "../api/client";

interface Props {
  evalData: any;
  onRefresh: () => void;
}

export const EvaluationCenterPage: React.FC<Props> = ({ evalData, onRefresh }) => {
  const [running, setRunning] = useState(false);

  const baselineC = evalData?.latest?.baselines?.["Baseline C (Rule-Based System)"];
  const t1 = baselineC?.task1_indian_100;
  const t2Bn = baselineC?.task2_bengali;
  const t2Hi = baselineC?.task2_hindi;

  const categoryChartData = t1?.per_category_accuracy
    ? Object.entries(t1.per_category_accuracy).map(([cat, acc]) => ({
        category: cat.replace(/_/g, " "),
        accuracy: Math.round(Number(acc) * 100),
      }))
    : [];

  const handleRunBaseline = async () => {
    setRunning(true);
    try {
      await apiFetch("/api/evaluation/run-baseline", { method: "POST" });
      onRefresh();
    } finally {
      setRunning(false);
    }
  };

  const handleDownloadJson = () => {
    const blob = new Blob([JSON.stringify(evalData?.latest || {}, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "clinical_assist_evaluation.json";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-white">Evaluation Center</h1>
          <p className="text-sm text-slate-400 mt-1">
            Automated metrics &amp; baseline comparisons. Unrun models/datasets strictly display "Not evaluated".
          </p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={handleRunBaseline}
            disabled={running}
            className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3.5 py-2 text-xs font-medium text-white hover:bg-emerald-500 disabled:opacity-50"
          >
            <Play className="h-3.5 w-3.5" /> {running ? "Evaluating..." : "Run Baseline C Eval"}
          </button>
          <button
            onClick={handleDownloadJson}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-navy-800 px-3.5 py-2 text-xs font-medium text-slate-200 hover:bg-navy-700"
          >
            <Download className="h-3.5 w-3.5" /> Export JSON
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        <div className="rounded-xl border border-slate-800 bg-navy-900/90 p-5">
          <div className="text-xs text-slate-400 uppercase">Task 1 Accuracy (Indian 100)</div>
          <div className="mt-2 text-2xl font-semibold text-emerald-300">
            {t1 ? `${(t1.exact_match_accuracy * 100).toFixed(1)}%` : "Not evaluated"}
          </div>
          <div className="mt-1 text-xs text-slate-400">
            {t1 ? `${t1.exact_matches} / ${t1.total_items} exact matches` : "Click Run Baseline C Eval"}
          </div>
        </div>

        <div className="rounded-xl border border-slate-800 bg-navy-900/90 p-5">
          <div className="text-xs text-slate-400 uppercase">Task 2 Bengali Preservation</div>
          <div className="mt-2 text-2xl font-semibold text-emerald-300">
            {t2Bn ? `${(t2Bn.numerical_preservation_rate * 100).toFixed(0)}% Num` : "Not evaluated"}
          </div>
          <div className="mt-1 text-xs text-slate-400">
            {t2Bn ? `FKGL: ${t2Bn.avg_flesch_kincaid_grade} | Hallucination: ${(t2Bn.hallucination_rate * 100).toFixed(1)}%` : "Pending"}
          </div>
        </div>

        <div className="rounded-xl border border-slate-800 bg-navy-900/90 p-5">
          <div className="text-xs text-slate-400 uppercase">Task 2 Hindi Preservation</div>
          <div className="mt-2 text-2xl font-semibold text-emerald-300">
            {t2Hi ? `${(t2Hi.numerical_preservation_rate * 100).toFixed(0)}% Num` : "Not evaluated"}
          </div>
          <div className="mt-1 text-xs text-slate-400">
            {t2Hi ? `FKGL: ${t2Hi.avg_flesch_kincaid_grade} | Omission: ${(t2Hi.omission_rate * 100).toFixed(1)}%` : "Pending"}
          </div>
        </div>
      </div>

      {categoryChartData.length > 0 && (
        <div className="rounded-xl border border-slate-800 bg-navy-900/90 p-5">
          <h2 className="text-sm font-semibold text-white mb-4">Baseline C: Per-Category Accuracy on Indian Clinical 100 (%)</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={categoryChartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="category" stroke="#94a3b8" fontSize={10} interval={0} angle={-15} textAnchor="end" height={55} />
                <YAxis stroke="#94a3b8" fontSize={11} domain={[0, 100]} />
                <Tooltip contentStyle={{ backgroundColor: "#0b1528", borderColor: "#1e293b" }} />
                <Bar dataKey="accuracy" fill="#10b981" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {t2Bn?.readability_limitations && (
        <div className="rounded-xl border border-slate-800 bg-navy-900/90 p-4 text-xs text-slate-400">
          <span className="font-semibold text-slate-200">Readability Metric Note: </span>
          {t2Bn.readability_limitations}
        </div>
      )}
    </div>
  );
};
