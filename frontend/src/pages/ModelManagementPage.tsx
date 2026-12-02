import React, { useState } from "react";
import { Cpu, Power, PowerOff } from "lucide-react";
import { apiFetch } from "../api/client";
import type { ModelStatus } from "../types";

interface Props {
  modelStatus: ModelStatus | null;
  onRefresh: () => void;
}

export const ModelManagementPage: React.FC<Props> = ({ modelStatus, onRefresh }) => {
  const [adapter, setAdapter] = useState<"none" | "task1" | "task2">("none");
  const [quantization, setQuantization] = useState<"none" | "4bit" | "8bit">("none");
  const [device, setDevice] = useState<"auto" | "cuda" | "mps" | "cpu">("auto");
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const handleLoad = async () => {
    setBusy(true);
    setMsg(null);
    setErr(null);
    try {
      await apiFetch("/api/model/load", {
        method: "POST",
        body: JSON.stringify({ adapter, quantization, device, mode: "local_llm" }),
      });
      setMsg("Local model loaded successfully.");
      onRefresh();
    } catch (e: any) {
      setErr(e.message || "Failed to load local model.");
    } finally {
      setBusy(false);
    }
  };

  const handleUnload = async () => {
    setBusy(true);
    setMsg(null);
    setErr(null);
    try {
      await apiFetch("/api/model/unload", { method: "POST" });
      setMsg("Model unloaded; reverted to Demo Rule-Based mode.");
      onRefresh();
    } catch (e: any) {
      setErr(e.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-white">Model &amp; Adapter Management</h1>
        <p className="text-sm text-slate-400 mt-1">
          Configure local Qwen2.5-1.5B-Instruct base weights, Task 1 / Task 2 LoRA adapters, and 4-bit / 8-bit quantization.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-800 bg-navy-900/90 p-5 space-y-3 text-sm">
          <div className="flex items-center gap-2 text-base font-semibold text-white">
            <Cpu className="h-5 w-5 text-emerald-400" /> Current Model State
          </div>
          <div className="grid grid-cols-2 gap-2 text-xs">
            <span className="text-slate-400">Base Model:</span>
            <span className="text-slate-100">{modelStatus?.base_model_name}</span>
            <span className="text-slate-400">Local Weights Found:</span>
            <span className={modelStatus?.base_model_available_locally ? "text-emerald-400" : "text-amber-300"}>
              {modelStatus?.base_model_available_locally ? "Yes" : "No (Run download_base_model.py)"}
            </span>
            <span className="text-slate-400">Task 1 LoRA Adapter:</span>
            <span className={modelStatus?.task1_adapter_available ? "text-emerald-400" : "text-slate-400"}>
              {modelStatus?.task1_adapter_available ? "Available" : "Not imported"}
            </span>
            <span className="text-slate-400">Task 2 LoRA Adapter:</span>
            <span className={modelStatus?.task2_adapter_available ? "text-emerald-400" : "text-slate-400"}>
              {modelStatus?.task2_adapter_available ? "Available" : "Not imported"}
            </span>
            <span className="text-slate-400">Loaded in Memory:</span>
            <span className={modelStatus?.loaded ? "text-emerald-400" : "text-slate-300"}>
              {modelStatus?.loaded ? `Yes (${modelStatus.device})` : "No"}
            </span>
          </div>
        </div>

        <div className="rounded-xl border border-slate-800 bg-navy-900/90 p-5 space-y-4">
          <h2 className="text-base font-semibold text-white">Load / Unload Controls</h2>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <div>
              <label className="block text-xs text-slate-400 mb-1">Adapter</label>
              <select
                value={adapter}
                onChange={(e) => setAdapter(e.target.value as any)}
                className="w-full rounded-lg border border-slate-700 bg-navy-950 px-2.5 py-2 text-xs text-slate-100"
              >
                <option value="none">Base Model Only</option>
                <option value="task1">Task 1 LoRA</option>
                <option value="task2">Task 2 LoRA</option>
              </select>
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Quantization</label>
              <select
                value={quantization}
                onChange={(e) => setQuantization(e.target.value as any)}
                className="w-full rounded-lg border border-slate-700 bg-navy-950 px-2.5 py-2 text-xs text-slate-100"
              >
                <option value="none">None (FP16/FP32)</option>
                <option value="4bit">4-bit NF4 (CUDA)</option>
                <option value="8bit">8-bit (CUDA)</option>
              </select>
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Device</label>
              <select
                value={device}
                onChange={(e) => setDevice(e.target.value as any)}
                className="w-full rounded-lg border border-slate-700 bg-navy-950 px-2.5 py-2 text-xs text-slate-100"
              >
                <option value="auto">Auto</option>
                <option value="cuda">CUDA GPU</option>
                <option value="mps">Apple MPS</option>
                <option value="cpu">CPU</option>
              </select>
            </div>
          </div>

          <div className="flex gap-3">
            <button
              onClick={handleLoad}
              disabled={busy}
              className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-4 py-2 text-xs font-medium text-white hover:bg-emerald-500 disabled:opacity-50"
            >
              <Power className="h-3.5 w-3.5" /> Load Local Model
            </button>
            <button
              onClick={handleUnload}
              disabled={busy}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-navy-800 px-4 py-2 text-xs font-medium text-slate-200 hover:bg-navy-700"
            >
              <PowerOff className="h-3.5 w-3.5" /> Unload
            </button>
          </div>
          {msg && <p className="text-xs text-emerald-400">{msg}</p>}
          {err && <p className="text-xs text-rose-300">{err}</p>}
        </div>
      </div>
    </div>
  );
};
