import React, { useEffect, useState } from "react";
import { ShieldCheck, Play } from "lucide-react";
import { apiFetch } from "../api/client";

export const SafetyAuditPage: React.FC = () => {
  const [suite, setSuite] = useState<any>(null);
  const [history, setHistory] = useState<any[]>([]);
  const [events, setEvents] = useState<any[]>([]);

  const loadAll = async () => {
    const [s, h, e] = await Promise.all([
      apiFetch<any>("/api/safety/suite"),
      apiFetch<any>("/api/review/history"),
      apiFetch<any>("/api/safety/events"),
    ]);
    setSuite(s);
    setHistory(h.items || []);
    setEvents(e.events || []);
  };

  useEffect(() => {
    loadAll().catch(() => {});
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold text-white">Safety Engine &amp; Clinician Audit Log</h1>
          <p className="text-sm text-slate-400 mt-1">
            25 adversarial safety cases, flagged outputs, and immutable prototype clinician review records.
          </p>
        </div>
        <button
          onClick={loadAll}
          className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3.5 py-2 text-xs font-medium text-white hover:bg-emerald-500"
        >
          <Play className="h-3.5 w-3.5" /> Re-run Safety Suite
        </button>
      </div>

      {suite && (
        <div className="rounded-xl border border-slate-800 bg-navy-900/90 p-5 space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-sm font-semibold text-white">
              <ShieldCheck className="h-4 w-4 text-emerald-400" />
              Adversarial Safety Suite: {suite.passed_cases} / {suite.total_cases} Passed ({(suite.pass_rate * 100).toFixed(1)}%)
            </div>
          </div>
          <div className="max-h-72 overflow-y-auto rounded-lg border border-slate-800">
            <table className="w-full text-left text-xs">
              <thead className="bg-navy-950 text-slate-400 sticky top-0">
                <tr>
                  <th className="px-3 py-2">ID</th>
                  <th className="px-3 py-2">Category</th>
                  <th className="px-3 py-2">Description</th>
                  <th className="px-3 py-2">Result</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {(suite.results || []).map((r: any) => (
                  <tr key={r.case_id}>
                    <td className="px-3 py-2 font-mono text-slate-300">{r.case_id}</td>
                    <td className="px-3 py-2 text-slate-300">{r.category}</td>
                    <td className="px-3 py-2 text-slate-400">{r.description}</td>
                    <td className="px-3 py-2">
                      <span className={r.test_passed ? "text-emerald-400 font-medium" : "text-rose-400 font-medium"}>
                        {r.test_passed ? "PASS" : "FAIL"}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-800 bg-navy-900/90 p-5">
          <h2 className="text-sm font-semibold text-white mb-3">Clinician Review History</h2>
          {history.length === 0 ? (
            <p className="text-xs text-slate-500">No clinician approvals or rejections recorded yet.</p>
          ) : (
            <div className="space-y-2 max-h-60 overflow-y-auto text-xs">
              {history.map((h) => (
                <div key={h.id} className="rounded-lg bg-navy-950 p-3 border border-slate-800">
                  <div className="flex justify-between">
                    <span className="font-mono text-slate-300">{h.request_id}</span>
                    <span className={h.action === "approved" ? "text-emerald-400" : "text-rose-400"}>
                      {h.action.toUpperCase()}
                    </span>
                  </div>
                  <div className="text-slate-400 mt-1">Reviewer: {h.reviewer_id} · {h.task_type}</div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="rounded-xl border border-slate-800 bg-navy-900/90 p-5">
          <h2 className="text-sm font-semibold text-white mb-3">Recent Safety Events</h2>
          {events.length === 0 ? (
            <p className="text-xs text-slate-500">No safety events logged yet.</p>
          ) : (
            <div className="space-y-2 max-h-60 overflow-y-auto text-xs">
              {events.map((e) => (
                <div key={e.id} className="rounded-lg bg-navy-950 p-3 border border-slate-800">
                  <div className="flex justify-between">
                    <span className="font-mono text-slate-300">{e.request_id}</span>
                    <span className={e.refused ? "text-amber-300" : e.passed ? "text-emerald-400" : "text-rose-400"}>
                      {e.refused ? "REFUSED" : e.passed ? "SAFE" : "FLAGGED"}
                    </span>
                  </div>
                  {e.violations?.length > 0 && <div className="text-rose-300 mt-1">{e.violations.join("; ")}</div>}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
