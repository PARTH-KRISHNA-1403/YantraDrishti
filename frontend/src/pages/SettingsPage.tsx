import { Check, Monitor, Moon, Palette, Sun } from "lucide-react";
type ThemeMode = "light" | "dark" | "black" | "system";
type Accent = "teal" | "blue" | "purple" | "orange" | "red" | "emerald" | "pink" | "amber";
const accents: { id: Accent; label: string; color: string }[] = [
  { id: "teal", label: "Teal", color: "#14b8a6" }, { id: "blue", label: "Blue", color: "#3b82f6" },
  { id: "purple", label: "Purple", color: "#8b5cf6" }, { id: "orange", label: "Orange", color: "#f97316" },
  { id: "red", label: "Red", color: "#ef4444" }, { id: "emerald", label: "Emerald", color: "#10b981" },
  { id: "pink", label: "Pink", color: "#ec4899" }, { id: "amber", label: "Amber", color: "#f59e0b" },
];
const modes: { id: ThemeMode; label: string; detail: string; icon: React.ReactNode }[] = [
  { id: "light", label: "Light", detail: "Bright workspace for well-lit environments", icon: <Sun/> },
  { id: "dark", label: "Dark", detail: "Balanced dark interface for everyday use", icon: <Moon/> },
  { id: "black", label: "True black", detail: "OLED-style black surfaces and high contrast", icon: <Palette/> },
  { id: "system", label: "System", detail: "Follow your operating system preference", icon: <Monitor/> },
];
export function SettingsPage({ theme, accent, onThemeChange, onAccentChange }: { theme: ThemeMode; accent: Accent; onThemeChange: (v: ThemeMode) => void; onAccentChange: (v: Accent) => void }) {
  const selected = accents.find((a) => a.id === accent) ?? accents[0];
  return <div className="settings-page">
    <div className="page-heading"><div><div className="eyebrow">PREFERENCES</div><h1>Appearance & personalization</h1><p>Make the operations workspace feel right for your environment.</p></div></div>
    <section className="settings-section"><div className="section-heading"><div><h2>Appearance mode</h2><p>Choose the surface style used across the entire application.</p></div></div>
      <div className="theme-mode-grid">{modes.map((mode) => <button key={mode.id} onClick={() => onThemeChange(mode.id)} className={`theme-mode-card ${theme === mode.id ? "selected" : ""}`}><div className="mode-icon">{mode.icon}</div><div className="mode-copy"><strong>{mode.label}</strong><span>{mode.detail}</span></div><span className="radio-indicator">{theme === mode.id && <Check size={12}/>}</span></button>)}</div>
    </section>
    <section className="settings-section"><div className="section-heading"><div><h2>Accent color</h2><p>Choose the highlight color for navigation, buttons, charts and active states.</p></div><span className="selected-accent"><i style={{ background: selected.color }}/>{selected.label}</span></div>
      <div className="accent-grid">{accents.map((item) => <button key={item.id} onClick={() => onAccentChange(item.id)} className={`accent-option ${accent === item.id ? "selected" : ""}`}><span className="accent-swatch" style={{ background: item.color }}>{accent === item.id && <Check size={17}/>}</span><span>{item.label}</span></button>)}</div>
    </section>
    <section className="settings-section preview-section"><div className="section-heading"><div><h2>Live preview</h2><p>Your selections are applied immediately and saved on this device.</p></div><span className="saved-label"><Check size={13}/> Auto-saved</span></div>
      <div className="theme-preview"><div className="preview-sidebar"><div className="preview-brand"><span style={{ background: selected.color }}/> FACTORY OS</div><div className="preview-nav active" style={{ background: `${selected.color}20`, color: selected.color }}>◈ &nbsp; Command center</div><div className="preview-nav">▦ &nbsp; Machines</div><div className="preview-nav">◉ &nbsp; Alerts</div></div><div className="preview-main"><div className="preview-top"><span>Factory overview</span><span className="preview-live"><i/> LIVE</span></div><div className="preview-kpis"><div><small>ACTIVE MACHINES</small><strong>05</strong><span>Fleet online</span></div><div><small>FACTORY HEALTH</small><strong>96.8%</strong><span style={{ color: selected.color }}>+2.4% this shift</span></div><div><small>OPEN ALERTS</small><strong>02</strong><span>Requires attention</span></div></div><div className="preview-chart"><div className="chart-lines"><i/><i/><i/><i/></div><svg viewBox="0 0 500 75" preserveAspectRatio="none" aria-hidden="true"><path d="M0 56 C35 52 44 20 82 30 S132 60 165 38 S220 44 252 24 S310 42 345 20 S405 34 440 13 S475 22 500 8" fill="none" stroke={selected.color} strokeWidth="3"/></svg></div></div></div>
    </section>
    <div className="settings-note"><Monitor size={16}/><span>Theme and accent preferences are stored locally in your browser. They do not change factory data, ML predictions or backend behavior.</span></div>
  </div>;
}
