import React, { useEffect, useState } from "react";
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from "recharts";
import { apiFetch } from "../api/client";

export const TrainingCenterPage: React.FC = () => {
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    apiFetch("/api/training/config").then(setData).catch(() => {});
  }, []);

  const lora = data?.config?.lora;
  const t1Logs = (data?.task1_logs || []).filter((x: any) => x.loss !== undefined);
  const t2Logs = (data?.task2_logs || []).filter((x: any) => x.loss !== undefined);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-white">Training Center (LoRA / QLoRA)</h1>
        <p className="text-sm text-slate-400 mt-1">
          Train Task 1 &amp; Task 2 adapters on Google Colab / Kaggle using notebooks 05 &amp; 06, then import into <code className="text-emerald-300">models/</code>.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-800 bg-navy-900/90 p-5 space-y-3">
          <h2 className="text-base font-semibold text-white">LoRA Hyperparameters (`configs/training_config.yaml`)</h2>
          {lora ? (
            <div className="grid grid-cols-2 gap-2 text-xs">
              <span className="text-slate-400">Rank (r):</span>
              <span className="font-mono text-emerald-300">{lora.r}</span>
              <span className="text-slate-400">Alpha:</span>
              <span className="font-mono text-emerald-300">{lora.lora_alpha}</span>
              <span className="text-slate-400">Dropout:</span>
              <span className="font-mono text-emerald-300">{lora.lora_dropout}</span>
              <span className="text-slate-400">Target Modules:</span>
              <span className="font-mono text-slate-200">{(lora.target_modules || []).join(", ")}</span>
            </div>
          ) : (
            <p className="text-xs text-slate-400">Loading training configuration...</p>
          )}
        </div>

        <div className="rounded-xl border border-slate-800 bg-navy-900/90 p-5 space-y-2 text-xs text-slate-300">
          <h2 className="text-base font-semibold text-white">Colab / Kaggle Workflow</h2>
          <p>1. Open <code className="text-emerald-300">ml/notebooks/05_task1_lora_training.ipynb</code> on Colab/Kaggle T4 GPU.</p>
          <p>2. Open <code className="text-emerald-300">ml/notebooks/06_task2_lora_training.ipynb</code> for Bengali/Hindi simplification.</p>
          <p>3. Export adapters with <code className="text-emerald-300">09_model_export.ipynb</code> and place in <code className="text-emerald-300">models/task1/</code> &amp; <code className="text-emerald-300">models/task2/</code>.</p>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-800 bg-navy-900/90 p-5">
          <h3 className="text-sm font-semibold text-white mb-3">Task 1 Loss Curve</h3>
          {t1Logs.length > 0 ? (
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={t1Logs}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="step" stroke="#94a3b8" fontSize={11} />
                  <YAxis stroke="#94a3b8" fontSize={11} />
                  <Tooltip contentStyle={{ backgroundColor: "#0b1528", borderColor: "#1e293b" }} />
                  <Line type="monotone" dataKey="loss" stroke="#10b981" dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="py-12 text-center text-xs text-slate-500">
              No Task 1 training logs found yet. Run Colab/Kaggle training to populate loss curves.
            </div>
          )}
        </div>

        <div className="rounded-xl border border-slate-800 bg-navy-900/90 p-5">
          <h3 className="text-sm font-semibold text-white mb-3">Task 2 Loss Curve</h3>
          {t2Logs.length > 0 ? (
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={t2Logs}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="step" stroke="#94a3b8" fontSize={11} />
                  <YAxis stroke="#94a3b8" fontSize={11} />
                  <Tooltip contentStyle={{ backgroundColor: "#0b1528", borderColor: "#1e293b" }} />
                  <Line type="monotone" dataKey="loss" stroke="#34d399" dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="py-12 text-center text-xs text-slate-500">
              No Task 2 training logs found yet. Run Colab/Kaggle training to populate loss curves.
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
