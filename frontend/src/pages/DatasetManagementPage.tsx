import React from "react";
import type { DatasetEntry } from "../types";

export const DatasetManagementPage: React.FC<{ datasets: DatasetEntry[] }> = ({ datasets }) => {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-white">Dataset Registry &amp; Provenance</h1>
        <p className="text-sm text-slate-400 mt-1">
          Publicly usable datasets only — zero real patient data, full licence &amp; deduplication metadata.
        </p>
      </div>

      <div className="overflow-x-auto rounded-xl border border-slate-800 bg-navy-900/90">
        <table className="w-full text-left text-xs">
          <thead className="border-b border-slate-800 bg-navy-950/60 text-slate-400 uppercase tracking-wider">
            <tr>
              <th className="px-4 py-3">Dataset</th>
              <th className="px-4 py-3">Task</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3">Records (Clean / Orig)</th>
              <th className="px-4 py-3">Licence</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/70">
            {datasets.map((d) => (
              <tr key={d.id} className="hover:bg-navy-800/40">
                <td className="px-4 py-3">
                  <div className="font-medium text-white">{d.name}</div>
                  <div className="text-slate-400 text-[11px] mt-0.5">{d.notes}</div>
                </td>
                <td className="px-4 py-3 text-slate-300">{d.task}</td>
                <td className="px-4 py-3">
                  <span
                    className={`rounded-full px-2 py-0.5 text-[11px] font-medium ${
                      d.download_status === "ready" || d.download_status === "downloaded"
                        ? "bg-emerald-500/15 text-emerald-300"
                        : "bg-slate-700/60 text-slate-300"
                    }`}
                  >
                    {d.download_status}
                  </span>
                </td>
                <td className="px-4 py-3 font-mono text-slate-200">
                  {d.cleaned_records} / {d.original_records}
                </td>
                <td className="px-4 py-3 text-slate-300">{d.licence}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
