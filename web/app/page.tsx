"use client";

import { useState } from "react";

type Finding = {
  entity: "aadhaar" | "pan" | "upi" | "phone";
  start: number;
  end: number;
  confidence: number;
  action: "redacted" | "blocked" | "allowed";
};

type ShieldResult = {
  request_id: string;
  decision: "allow" | "redact" | "block";
  findings: Finding[];
  safe_text: string;
  detector_version: string;
  latency_ms: number;
};

const EXAMPLES = [
  "mera PAN ABCDE1234F hai",
  "aadhaar 2341 5678 9012 aur phone +91 98765 43210",
  "payment nishita@okaxis par bhej do",
];

export default function Home() {
  const [text, setText] = useState(EXAMPLES[0]);
  const [policy, setPolicy] = useState<"allow" | "redact" | "block">("redact");
  const [result, setResult] = useState<ShieldResult | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function runShield() {
    setLoading(true);
    setError("");
    setResult(null);

    try {
      const response = await fetch("/api/shield", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text, policy, downstream_action: "none" }),
      });
      const body = await response.json();
      if (!response.ok) {
        throw new Error(body.detail?.[0]?.msg ?? body.message ?? "Request failed");
      }
      setResult(body);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Request failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="min-h-screen bg-slate-950 px-5 py-10 text-slate-100">
      <div className="mx-auto max-w-5xl">
        <header className="mb-8">
          <p className="mb-2 text-sm font-semibold uppercase tracking-[0.25em] text-cyan-400">
            Privacy Guard API
          </p>
          <h1 className="text-4xl font-bold">DPDP Shield</h1>
          <p className="mt-3 max-w-2xl text-slate-400">
            Detect and redact Aadhaar-like, PAN, UPI, and Indian phone identifiers
            in synthetic Hinglish text.
          </p>
          <p className="mt-2 max-w-2xl text-sm text-amber-300">
            Demo only: use synthetic examples. Do not enter real personal data.
          </p>
        </header>

        <section className="grid gap-6 md:grid-cols-2">
          <div className="rounded-2xl border border-slate-800 bg-slate-900 p-5">
            <label className="mb-2 block text-sm font-medium" htmlFor="text">
              Input text
            </label>
            <textarea
              id="text"
              value={text}
              onChange={(event) => setText(event.target.value)}
              maxLength={20000}
              className="min-h-44 w-full resize-y rounded-xl border border-slate-700 bg-slate-950 p-4 outline-none focus:border-cyan-400"
            />

            <div className="mt-4 flex flex-wrap items-center gap-3">
              <label className="text-sm text-slate-400" htmlFor="policy">
                Policy
              </label>
              <select
                id="policy"
                value={policy}
                onChange={(event) =>
                  setPolicy(event.target.value as "allow" | "redact" | "block")
                }
                className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2"
              >
                <option value="allow">Allow</option>
                <option value="redact">Redact</option>
                <option value="block">Block</option>
              </select>
              <button
                type="button"
                onClick={runShield}
                disabled={loading || !text.trim()}
                className="ml-auto rounded-lg bg-cyan-400 px-5 py-2 font-semibold text-slate-950 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {loading ? "Scanning..." : "Run shield"}
              </button>
            </div>

            <div className="mt-5 flex flex-wrap gap-2">
              {EXAMPLES.map((example) => (
                <button
                  type="button"
                  key={example}
                  onClick={() => setText(example)}
                  className="rounded-full border border-slate-700 px-3 py-1 text-xs text-slate-300 hover:border-cyan-400"
                >
                  Example
                </button>
              ))}
            </div>
          </div>

          <div className="rounded-2xl border border-slate-800 bg-slate-900 p-5">
            <h2 className="text-lg font-semibold">Shield result</h2>
            {error && (
              <p className="mt-4 rounded-lg border border-red-900 bg-red-950 p-3 text-sm text-red-200">
                {error}
              </p>
            )}
            {!result && !error && (
              <p className="mt-4 text-sm text-slate-500">
                Run the shield to see findings and safe output.
              </p>
            )}
            {result && (
              <div className="mt-4 space-y-4">
                <div className="flex items-center justify-between">
                  <span
                    className={`rounded-full px-3 py-1 text-sm font-semibold ${
                      result.decision === "allow"
                        ? "bg-emerald-950 text-emerald-300"
                        : result.decision === "redact"
                          ? "bg-amber-950 text-amber-300"
                          : "bg-red-950 text-red-300"
                    }`}
                  >
                    {result.decision.toUpperCase()}
                  </span>
                  <span className="text-sm text-slate-400">
                    {result.latency_ms} ms
                  </span>
                </div>
                <div>
                  <p className="mb-2 text-sm text-slate-400">Safe text</p>
                  <pre className="whitespace-pre-wrap rounded-xl bg-slate-950 p-4 text-sm">
                    {result.safe_text}
                  </pre>
                </div>
                <div>
                  <p className="mb-2 text-sm text-slate-400">Findings</p>
                  {result.findings.length === 0 ? (
                    <p className="text-sm text-slate-500">No supported identifiers found.</p>
                  ) : (
                    <div className="space-y-2">
                      {result.findings.map((finding, index) => (
                        <div
                          key={`${finding.entity}-${finding.start}-${index}`}
                          className="flex items-center justify-between rounded-lg border border-slate-800 px-3 py-2"
                        >
                          <span className="font-mono text-sm uppercase text-cyan-300">
                            {finding.entity}
                          </span>
                          <span className="text-sm text-slate-400">
                            {(finding.confidence * 100).toFixed(0)}% ·{" "}
                            {finding.start}-{finding.end}
                          </span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
                <p className="text-xs text-slate-600">
                  Detector {result.detector_version} · Request {result.request_id.slice(0, 8)}
                </p>
              </div>
            )}
          </div>
        </section>
      </div>
    </main>
  );
}
