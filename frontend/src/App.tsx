import React, { useEffect, useState } from "react";
import {
  LayoutDashboard,
  FileSearch,
  Languages,
  Cpu,
  Database,
  Flame,
  BarChart3,
  ShieldAlert,
  Settings,
  Stethoscope,
} from "lucide-react";
import { apiFetch } from "./api/client";
import type { DatasetEntry, HealthData, ModelStatus } from "./types";
import { DashboardPage } from "./pages/DashboardPage";
import { AbbreviationPage } from "./pages/AbbreviationPage";
import { SimplifierPage } from "./pages/SimplifierPage";
import { ModelManagementPage } from "./pages/ModelManagementPage";
import { DatasetManagementPage } from "./pages/DatasetManagementPage";
import { TrainingCenterPage } from "./pages/TrainingCenterPage";
import { EvaluationCenterPage } from "./pages/EvaluationCenterPage";
import { SafetyAuditPage } from "./pages/SafetyAuditPage";
import { SettingsPage } from "./pages/SettingsPage";

const NAV_ITEMS = [
  { id: "dashboard", label: "Dashboard", icon: LayoutDashboard },
  { id: "abbreviation", label: "Abbreviation Resolver", icon: FileSearch },
  { id: "simplifier", label: "Instruction Simplifier", icon: Languages },
  { id: "models", label: "Model Management", icon: Cpu },
  { id: "datasets", label: "Dataset Management", icon: Database },
  { id: "training", label: "Training Center", icon: Flame },
  { id: "evaluation", label: "Evaluation Center", icon: BarChart3 },
  { id: "safety", label: "Safety & Audit", icon: ShieldAlert },
  { id: "settings", label: "Settings", icon: Settings },
];

export default function App() {
  const [page, setPage] = useState("dashboard");
  const [health, setHealth] = useState<HealthData | null>(null);
  const [modelStatus, setModelStatus] = useState<ModelStatus | null>(null);
  const [datasets, setDatasets] = useState<DatasetEntry[]>([]);
  const [evalData, setEvalData] = useState<any>(null);
  const [safetySuite, setSafetySuite] = useState<any>(null);

  const refreshAll = async () => {
    try {
      const [h, m, d, ev, sf] = await Promise.all([
        apiFetch<HealthData>("/api/health"),
        apiFetch<ModelStatus>("/api/model/status"),
        apiFetch<{ datasets: DatasetEntry[] }>("/api/datasets/status"),
        apiFetch<any>("/api/evaluation/results"),
        apiFetch<any>("/api/safety/suite"),
      ]);
      setHealth(h);
      setModelStatus(m);
      setDatasets(d.datasets || []);
      setEvalData(ev);
      setSafetySuite(sf);
    } catch {
      // Backend might be starting up
    }
  };

  useEffect(() => {
    refreshAll();
  }, []);

  return (
    <div className="min-h-screen flex bg-[#060d1b] text-slate-100">
      <aside className="w-64 shrink-0 border-r border-slate-800/80 bg-[#081022] flex flex-col">
        <div className="p-5 border-b border-slate-800/80 flex items-center gap-3">
          <div className="h-9 w-9 rounded-lg bg-emerald-500/15 border border-emerald-500/40 flex items-center justify-center">
            <Stethoscope className="h-5 w-5 text-emerald-400" />
          </div>
          <div>
            <div className="text-sm font-bold tracking-wide text-white">CLINICAL ASSIST AI</div>
            <div className="text-[11px] text-emerald-400">On-Premise Healthcare SLM</div>
          </div>
        </div>

        <nav className="flex-1 p-3 space-y-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = page === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setPage(item.id)}
                className={`w-full flex items-center gap-3 rounded-lg px-3 py-2.5 text-xs font-medium transition ${
                  active
                    ? "bg-emerald-500/15 text-emerald-300 border border-emerald-500/30"
                    : "text-slate-400 hover:bg-navy-800/60 hover:text-slate-100"
                }`}
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>

        <div className="p-4 border-t border-slate-800/80 text-[11px] text-slate-500">
          Documentation assistant only. Not a diagnostic or medical advice system.
        </div>
      </aside>

      <main className="flex-1 overflow-y-auto p-6 lg:p-8">
        {page === "dashboard" && (
          <DashboardPage
            health={health}
            modelStatus={modelStatus}
            datasets={datasets}
            evalData={evalData}
            safetySuite={safetySuite}
            onNavigate={setPage}
          />
        )}
        {page === "abbreviation" && <AbbreviationPage />}
        {page === "simplifier" && <SimplifierPage />}
        {page === "models" && <ModelManagementPage modelStatus={modelStatus} onRefresh={refreshAll} />}
        {page === "datasets" && <DatasetManagementPage datasets={datasets} />}
        {page === "training" && <TrainingCenterPage />}
        {page === "evaluation" && <EvaluationCenterPage evalData={evalData} onRefresh={refreshAll} />}
        {page === "safety" && <SafetyAuditPage />}
        {page === "settings" && <SettingsPage onSaved={refreshAll} />}
      </main>
    </div>
  );
}
