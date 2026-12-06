import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Bell, Bot, Cpu, FileText, LayoutDashboard, Settings,
  Sun, Moon, ChevronLeft, ChevronRight, Factory, RefreshCw,
} from "lucide-react";
import { api } from "./services/api";
import type { MachineListResponse } from "./types/api";
import { OverviewPage } from "./pages/OverviewPage";
import { MachinesPage } from "./pages/MachinesPage";
import { AlertsPage } from "./pages/AlertsPage";
import { CopilotPage } from "./pages/CopilotPage";
import { ReportsPage } from "./pages/ReportsPage";
import { SettingsPage } from "./pages/SettingsPage";

type NavKey = "overview" | "machines" | "alerts" | "copilot" | "reports" | "settings";
type ThemeMode = "light" | "dark" | "black" | "system";
type Accent = "teal" | "blue" | "purple" | "orange" | "red" | "emerald" | "pink" | "amber";
const NAV_ITEMS: { key: NavKey; label: string; icon: React.ReactNode; group: "WORKSPACE" | "SYSTEM" }[] = [
  { key: "overview", label: "Command center", icon: <LayoutDashboard />, group: "WORKSPACE" },
  { key: "machines", label: "Machine monitoring", icon: <Cpu />, group: "WORKSPACE" },
  { key: "alerts", label: "Alerts & maintenance", icon: <Bell />, group: "WORKSPACE" },
  { key: "copilot", label: "AI operations copilot", icon: <Bot />, group: "WORKSPACE" },
  { key: "reports", label: "Reports & analytics", icon: <FileText />, group: "WORKSPACE" },
  { key: "settings", label: "Appearance settings", icon: <Settings />, group: "SYSTEM" },
];
const ACCENTS: Record<Accent, string> = { teal: "#14b8a6", blue: "#3b82f6", purple: "#8b5cf6", orange: "#f97316", red: "#ef4444", emerald: "#10b981", pink: "#ec4899", amber: "#f59e0b" };

function readPref<T extends string>(key: string, fallback: T, allowed: readonly T[]): T {
  try { const v = localStorage.getItem(key) as T | null; return v && allowed.includes(v) ? v : fallback; } catch { return fallback; }
}

export function App() {
  const [activeNav, setActiveNav] = useState<NavKey>("overview");
  const [fleet, setFleet] = useState<MachineListResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedMachineId, setSelectedMachineId] = useState("M-104");
  const [theme, setTheme] = useState<ThemeMode>(() => readPref("aifactory-theme", "dark", ["light", "dark", "black", "system"]));
  const [accent, setAccent] = useState<Accent>(() => readPref("aifactory-accent", "teal", ["teal", "blue", "purple", "orange", "red", "emerald", "pink", "amber"]));
  const [collapsed, setCollapsed] = useState(false);

  useEffect(() => {
    const resolved = theme === "system" ? (window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light") : theme;
    document.documentElement.dataset.theme = resolved;
    document.documentElement.style.setProperty("--accent", ACCENTS[accent]);
    document.documentElement.style.setProperty("--accent-soft", `${ACCENTS[accent]}22`);
    try { localStorage.setItem("aifactory-theme", theme); localStorage.setItem("aifactory-accent", accent); } catch { /* private browsing */ }
  }, [theme, accent]);

  const fetchFleet = useCallback(async () => {
    try {
      setError(null);
      const data = await api.getMachines();
      setFleet(data);
      if (data.machines.length) setSelectedMachineId((prev) => data.machines.some((m) => m.machine_id === prev) ? prev : data.machines[0].machine_id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Cannot reach the FastAPI backend. Check that the API server is running.");
    } finally { setLoading(false); }
  }, []);
  useEffect(() => { void fetchFleet(); }, [fetchFleet]);
  useEffect(() => {
    const timer = window.setInterval(() => void fetchFleet(), 1000);
    return () => window.clearInterval(timer);
  }, [fetchFleet]);
  const activeLabel = useMemo(() => NAV_ITEMS.find((item) => item.key === activeNav)?.label ?? "Command center", [activeNav]);
  const chooseMachine = (id: string) => { setSelectedMachineId(id); setActiveNav("machines"); };

  return (
    <div className={`app-shell ${collapsed ? "sidebar-collapsed" : ""}`}>
      <aside className="app-sidebar">
        <div className="brand-lockup">
          <div className="brand-mark"><Factory size={19} /></div>
          {!collapsed && <div className="brand-copy"><strong>YANTRA<span>DRISHTI</span></strong><small>EQUIPMENT MONITOR PANEL</small></div>}
        </div>
        <nav className="side-nav">
          {(["WORKSPACE", "SYSTEM"] as const).map((group) => <div className="nav-group" key={group}>
            {!collapsed && <div className="nav-group-label">{group}</div>}
            {NAV_ITEMS.filter((item) => item.group === group).map((item) => {
              const active = activeNav === item.key;
              return <button key={item.key} title={collapsed ? item.label : undefined} onClick={() => setActiveNav(item.key)} className={`nav-link ${active ? "active" : ""}`}>
                <span className="nav-icon">{item.icon}</span>{!collapsed && <span className="nav-label">{item.label}</span>}
                {!collapsed && item.key === "alerts" && !!fleet?.active_alerts_count && <span className="nav-count">{fleet.active_alerts_count}</span>}
              </button>;
            })}
          </div>)}
        </nav>
        <div className="sidebar-bottom">
          <button className="collapse-button" onClick={() => setCollapsed((v) => !v)} aria-label="Toggle sidebar">{collapsed ? <ChevronRight size={16}/> : <><ChevronLeft size={16}/><span>Collapse sidebar</span></>}</button>
          {!collapsed && <div className="sidebar-version">YANTRADRISHTI <span>v1.0.0 · EQUIPMENT MONITOR</span></div>}
        </div>
      </aside>

      <div className="main-column">
        <header className="topbar">
          <div className="breadcrumb"><span>YantraDrishti</span><span className="crumb-sep">/</span><strong>{activeLabel}</strong></div>
          <div className="topbar-actions">
            <div className={`connection-chip ${error ? "disconnected" : ""}`}><span className="connection-dot"/>{error ? "Backend offline" : "Backend connected"}</div>
            <button className="icon-button" title="Refresh factory data" onClick={() => void fetchFleet()}><RefreshCw size={16}/></button>
            <button className="icon-button theme-quick" title="Toggle light/dark" onClick={() => setTheme((v) => v === "light" ? "dark" : "light")}>{theme === "light" ? <Moon size={16}/> : <Sun size={16}/>}</button>
            <button className="avatar-button" onClick={() => setActiveNav("settings")} title="Appearance settings">W</button>
          </div>
        </header>
        <main className="page-content">
          {activeNav === "overview" && <OverviewPage fleet={fleet} loading={loading} error={error} onRefresh={fetchFleet} onSelectMachine={chooseMachine}/>}
          {activeNav === "machines" && <MachinesPage machines={fleet?.machines ?? []} selectedMachineId={selectedMachineId} lastUpdated={fleet?.last_updated ?? ""} onSelectMachine={setSelectedMachineId}/>}
          {activeNav === "alerts" && <AlertsPage machines={fleet?.machines ?? []} onAlertsChanged={fetchFleet}/>}
          {activeNav === "copilot" && <CopilotPage machines={fleet?.machines ?? []}/>}
          {activeNav === "reports" && <ReportsPage/>}
          {activeNav === "settings" && <SettingsPage theme={theme} accent={accent} onThemeChange={setTheme} onAccentChange={setAccent}/>}
        </main>
        <footer className="app-footer"><span>YANTRADRISTI · AI-POWERED FACTORY EQUIPMENT MONITOR</span><span>Predictive maintenance &amp; telemetry pipeline</span></footer>
      </div>
    </div>
  );
}
export default App;
