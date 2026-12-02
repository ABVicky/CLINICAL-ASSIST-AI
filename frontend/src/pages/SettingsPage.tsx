import React, { useEffect, useState } from "react";
import { Save } from "lucide-react";
import { apiFetch } from "../api/client";

export const SettingsPage: React.FC<{ onSaved: () => void }> = ({ onSaved }) => {
  const [form, setForm] = useState<any>(null);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);

  useEffect(() => {
    apiFetch("/api/settings").then(setForm).catch(() => {});
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavedMsg(null);
    await apiFetch("/api/settings", {
      method: "POST",
      body: JSON.stringify({
        app_mode: form.app_mode,
        offline_mode: form.offline_mode,
        default_target_language: form.default_target_language,
        quantization: form.quantization,
        device: form.device,
        max_new_tokens: Number(form.max_new_tokens),
        temperature: Number(form.temperature),
      }),
    });
    setSavedMsg("Settings saved.");
    onSaved();
  };

  if (!form) return <div className="text-sm text-slate-400">Loading settings...</div>;

  return (
    <div className="space-y-6 max-w-2xl">
      <div>
        <h1 className="text-2xl font-semibold text-white">System Settings</h1>
        <p className="text-sm text-slate-400 mt-1">Local model paths, offline mode, language, and inference configuration.</p>
      </div>

      <form onSubmit={handleSave} className="rounded-xl border border-slate-800 bg-navy-900/90 p-5 space-y-4 text-xs">
        <div>
          <label className="block text-slate-400 mb-1">Local Base Model Directory</label>
          <input
            type="text"
            value={form.base_model_path}
            disabled
            className="w-full rounded-lg border border-slate-800 bg-navy-950 px-3 py-2 text-slate-400"
          />
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label className="block text-slate-400 mb-1">Inference Mode</label>
            <select
              value={form.app_mode}
              onChange={(e) => setForm({ ...form, app_mode: e.target.value })}
              className="w-full rounded-lg border border-slate-700 bg-navy-950 px-3 py-2 text-slate-100"
            >
              <option value="demo">Demo (Rule-Based)</option>
              <option value="local_llm">Local SLM (Qwen2.5-1.5B)</option>
            </select>
          </div>
          <div>
            <label className="block text-slate-400 mb-1">Default Target Language</label>
            <select
              value={form.default_target_language}
              onChange={(e) => setForm({ ...form, default_target_language: e.target.value })}
              className="w-full rounded-lg border border-slate-700 bg-navy-950 px-3 py-2 text-slate-100"
            >
              <option value="Bengali">Bengali</option>
              <option value="Hindi">Hindi</option>
            </select>
          </div>
          <div>
            <label className="block text-slate-400 mb-1">Max New Tokens</label>
            <input
              type="number"
              value={form.max_new_tokens}
              onChange={(e) => setForm({ ...form, max_new_tokens: e.target.value })}
              className="w-full rounded-lg border border-slate-700 bg-navy-950 px-3 py-2 text-slate-100"
            />
          </div>
          <div>
            <label className="block text-slate-400 mb-1">Temperature</label>
            <input
              type="number"
              step="0.05"
              value={form.temperature}
              onChange={(e) => setForm({ ...form, temperature: e.target.value })}
              className="w-full rounded-lg border border-slate-700 bg-navy-950 px-3 py-2 text-slate-100"
            />
          </div>
        </div>

        <label className="flex items-center gap-2 text-slate-200 pt-1">
          <input
            type="checkbox"
            checked={form.offline_mode}
            onChange={(e) => setForm({ ...form, offline_mode: e.target.checked })}
            className="rounded border-slate-700 bg-navy-950 text-emerald-500"
          />
          Enforce Strict Offline Mode (block outbound Hugging Face Hub calls)
        </label>

        <button
          type="submit"
          className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-4 py-2 text-xs font-medium text-white hover:bg-emerald-500"
        >
          <Save className="h-3.5 w-3.5" /> Save Configuration
        </button>
        {savedMsg && <p className="text-emerald-400">{savedMsg}</p>}
      </form>
    </div>
  );
};
