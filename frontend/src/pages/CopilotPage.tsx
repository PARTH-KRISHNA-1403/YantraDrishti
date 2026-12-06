import { useState } from "react";
import { Bot, Loader2, Send, Sparkles, User } from "lucide-react";
import { api } from "../services/api";
import type { CopilotExplainResponse, MachineSummary } from "../types/api";

const SAMPLE_PROMPTS = [
  "Why is machine M-104 showing elevated risk?",
  "Which machines currently need inspection?",
  "Summarize today's machine alerts.",
  "Explain the anomaly score.",
  "Generate a maintenance summary for this machine.",
];

interface ChatEntry {
  id: number;
  question: string;
  response?: CopilotExplainResponse;
  error?: string;
}

export function CopilotPage({ machines }: { machines: MachineSummary[] }) {
  const [machineId, setMachineId] = useState<string>("");
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [history, setHistory] = useState<ChatEntry[]>([]);

  const submitQuestion = async (q: string) => {
    const trimmed = q.trim();
    if (!trimmed || loading) return;

    const entryId = Date.now();
    setHistory((prev) => [...prev, { id: entryId, question: trimmed }]);
    setQuestion("");
    setLoading(true);

    try {
      const res = await api.explainCopilot({
        question: trimmed,
        machine_id: machineId || null,
      });
      setHistory((prev) =>
        prev.map((item) => (item.id === entryId ? { ...item, response: res } : item))
      );
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to reach Copilot API";
      setHistory((prev) =>
        prev.map((item) => (item.id === entryId ? { ...item, error: msg } : item))
      );
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    submitQuestion(question);
  };

  return (
    <div className="mx-auto flex max-w-4xl flex-col gap-5">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-800 bg-slate-900/75 p-4">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-lg border border-[var(--border)] bg-[var(--surface)]">
            <Bot className="h-5 w-5 text-teal-300" />
          </div>
          <div>
            <h1 className="text-lg font-semibold text-slate-100">
              AI Operations Copilot
            </h1>
            <p className="text-xs text-slate-400">
              Grounded in live sensor telemetry, ML outputs, alerts, and maintenance notes.
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2 text-xs">
          <label className="text-slate-400">Context Scope:</label>
          <select
            value={machineId}
            onChange={(e) => setMachineId(e.target.value)}
            className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-slate-100"
          >
            <option value="">All Machines (Fleet)</option>
            {machines.map((m) => (
              <option key={m.machine_id} value={m.machine_id}>
                {m.machine_id} — {m.name}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Quick Prompts */}
      <div className="rounded-xl border border-[var(--border)] bg-[var(--surface-raised)] p-4">
        <div className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-400">
          <Sparkles className="h-3.5 w-3.5 text-teal-400" />
          Quick Operator Prompts
        </div>
        <div className="flex flex-wrap gap-2">
          {SAMPLE_PROMPTS.map((prompt) => (
            <button
              key={prompt}
              type="button"
              disabled={loading}
              onClick={() => submitQuestion(prompt)}
              className="rounded-lg border border-[var(--border)] bg-[var(--surface)] px-3 py-1.5 text-xs text-[var(--text)] transition hover:border-[var(--accent)] hover:text-[var(--accent-ink)] disabled:opacity-50"
            >
              {prompt}
            </button>
          ))}
        </div>
      </div>

      {/* Conversation History */}
      <div className="space-y-4">
        {history.length === 0 ? (
          <div className="rounded-xl border border-dashed border-[var(--border)] bg-[var(--surface-raised)] p-8 text-center text-xs text-slate-400">
            Ask a question below or click a quick prompt above to get a grounded operational
            explanation. If no LLM API key is configured in <code className="font-mono">backend/.env</code>,
            the copilot automatically provides a deterministic non-LLM explanation.
          </div>
        ) : (
          history.map((item) => (
            <div key={item.id} className="space-y-2.5">
              {/* User message */}
              <div className="flex items-start justify-end gap-2">
                <div className="max-w-2xl rounded-xl border border-sky-500/30 bg-sky-950/40 px-4 py-2.5 text-xs text-sky-100">
                  {item.question}
                </div>
                <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-sky-500/20 text-sky-300">
                  <User className="h-3.5 w-3.5" />
                </div>
              </div>

              {/* Assistant message */}
              <div className="flex items-start gap-2">
                <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-teal-500/20 text-teal-300">
                  <Bot className="h-3.5 w-3.5" />
                </div>
                <div className="max-w-3xl flex-1 rounded-xl border border-slate-800 bg-slate-900/80 p-4 text-xs">
                  {!item.response && !item.error && (
                    <div className="flex items-center gap-2 text-slate-400">
                      <Loader2 className="h-4 w-4 animate-spin text-teal-400" />
                      Analyzing supplied machine telemetry and alerts...
                    </div>
                  )}

                  {item.error && (
                    <div className="text-rose-300">
                      <strong>Error:</strong> {item.error}
                    </div>
                  )}

                  {item.response && (
                    <div className="space-y-3">
                      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 pb-2">
                        <span
                          className={`rounded border px-2 py-0.5 text-[10px] font-semibold uppercase ${
                            item.response.used_llm
                              ? "border-teal-500/30 bg-teal-500/15 text-teal-300"
                              : "border-amber-500/30 bg-amber-500/15 text-amber-200"
                          }`}
                        >
                          {item.response.used_llm
                            ? `LLM (${item.response.provider})`
                            : "Non-LLM Fallback"}
                        </span>
                        <span className="font-mono text-[10px] text-slate-400">
                          Grounded: {item.response.grounded_machine_ids.join(", ")}
                        </span>
                      </div>

                      <div className="whitespace-pre-line leading-relaxed text-slate-200">
                        {item.response.answer}
                      </div>

                      <div className="rounded border border-slate-800 bg-slate-950/60 px-2.5 py-1.5 text-[11px] text-slate-400">
                        {item.response.status_message} · {item.response.disclaimer}
                      </div>
                    </div>
                  )}
                </div>
              </div>
            </div>
          ))
        )}
      </div>

      {/* Input Bar */}
      <form
        onSubmit={handleSubmit}
        className="flex items-center gap-2 rounded-xl border border-slate-800 bg-slate-900/90 p-2"
      >
        <input
          type="text"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Ask about machine risk, anomaly scores, or active alerts..."
          className="flex-1 bg-transparent px-3 py-2 text-xs text-slate-100 placeholder:text-slate-500 focus:outline-none"
        />
        <button
          type="submit"
          disabled={loading || !question.trim()}
          className="inline-flex items-center gap-1.5 rounded-lg bg-teal-600 px-4 py-2 text-xs font-semibold text-white hover:bg-teal-500 disabled:opacity-50"
        >
          <Send className="h-3.5 w-3.5" />
          Ask
        </button>
      </form>
    </div>
  );
}
