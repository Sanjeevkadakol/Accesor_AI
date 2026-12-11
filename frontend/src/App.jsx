import React, { useEffect, useState } from "react";
import axios from "axios";
import { DiffEditor } from "@monaco-editor/react";
import App1 from "@/components/ui/app-1";
import {
  CheckCircle2,
  Download,
  ExternalLink,
  Eye,
  FileText,
  Globe,
  Loader2,
  ShieldAlert,
  Sparkles,
  XCircle,
} from "lucide-react";

const API_BASE =
  import.meta.env.VITE_API_URL ||
  (typeof window !== "undefined" && window.location.hostname !== "localhost"
    ? "https://accesor-ai-o6de.onrender.com"
    : "");

const IMPACT_STYLES = {
  critical: "bg-red-50 text-[#b91c1c] border-red-200 font-semibold",
  serious: "bg-amber-50 text-amber-800 border-amber-200",
  moderate: "bg-[#f4f4f5] text-[#52525b] border-[#e5e7eb]",
  minor: "bg-white text-[#71717a] border-[#e5e7eb]",
};

export default function App() {
  const [url, setUrl] = useState("https://example.com");
  const [maxPages, setMaxPages] = useState(3);
  const [runLighthouse, setRunLighthouse] = useState(true);
  const [scans, setScans] = useState([]);
  const [activeScan, setActiveScan] = useState(null);
  const [activePageIdx, setActivePageIdx] = useState(0);
  const [selectedViolation, setSelectedViolation] = useState(null);
  const [previewMode, setPreviewMode] = useState("iframe"); // iframe | screenshot
  const [highlightFixes, setHighlightFixes] = useState(false);
  const [violationFilter, setViolationFilter] = useState("all");
  const [editedCode, setEditedCode] = useState("");
  const [retesting, setRetesting] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [activeTab, setActiveTab] = useState("overview");

  const fetchScans = async () => {
    try {
      const res = await axios.get(`${API_BASE}/api/scans`);
      setScans(res.data);
    } catch (err) {
      console.error("Failed to fetch scans", err);
    }
  };

  const fetchScanDetail = async (scanId) => {
    try {
      const res = await axios.get(`${API_BASE}/api/scans/${scanId}`);
      setActiveScan(res.data);
      if (res.data.pages?.length > 0 && !selectedViolation) {
        const firstV = res.data.pages[0]?.violations?.[0] || null;
        setSelectedViolation(firstV);
      }
    } catch (err) {
      console.error("Failed to fetch scan detail", err);
    }
  };

  useEffect(() => {
    fetchScans();
  }, []);

  useEffect(() => {
    if (!activeScan) return;
    if (["completed", "failed"].includes(activeScan.status)) return;
    const timer = setInterval(() => {
      fetchScanDetail(activeScan.id);
      fetchScans();
    }, 3000);
    return () => clearInterval(timer);
  }, [activeScan]);

  const handleStartScan = async (e) => {
    e.preventDefault();
    if (!url.trim()) return;
    setSubmitting(true);
    try {
      const res = await axios.post(`${API_BASE}/api/scans`, {
        url: url.trim(),
        max_pages: Number(maxPages),
        run_lighthouse: runLighthouse,
      });
      setSelectedViolation(null);
      setActivePageIdx(0);
      await fetchScanDetail(res.data.id);
      await fetchScans();
    } catch (err) {
      const msg = err.response?.data?.detail || `${err.message} (API: ${API_BASE || "same-origin"})`;
      alert(`Failed to start scan: ${msg}`);
    } finally {
      setSubmitting(false);
    }
  };

  const handlePatchDecision = async (patchId, status) => {
    try {
      await axios.patch(`${API_BASE}/api/patches/${patchId}`, {
        approval_status: status,
      });
      if (activeScan) {
        await fetchScanDetail(activeScan.id);
      }
    } catch (err) {
      console.error("Failed to update patch", err);
    }
  };

  const currentPage = activeScan?.pages?.[activePageIdx] || null;
  const activePatch = selectedViolation?.patches?.[0] || null;

  useEffect(() => {
    setEditedCode(activePatch?.suggested_code || "");
  }, [activePatch?.id]);

  const handleSaveAndRetest = async () => {
    if (!activePatch || !currentPage) return;
    setRetesting(true);
    try {
      await axios.patch(`${API_BASE}/api/patches/${activePatch.id}`, {
        approval_status: "approved",
        suggested_code: editedCode,
      });
      await axios.post(`${API_BASE}/api/pages/${currentPage.id}/revalidate`);
      if (activeScan) {
        await fetchScanDetail(activeScan.id);
      }
    } catch (err) {
      console.error("Failed to revalidate", err);
    } finally {
      setRetesting(false);
    }
  };

  const filteredViolations = (currentPage?.violations || []).filter((v) => {
    if (violationFilter === "all") return true;
    if (violationFilter === "critical" || violationFilter === "serious") {
      return v.impact === violationFilter;
    }
    return v.status === violationFilter;
  });

  const toDataUrl = (path) => {
    if (!path) return null;
    const normalized = path.replace(/\\/g, "/");
    const idx = normalized.indexOf("data/");
    if (idx !== -1) {
      return `${API_BASE}/${normalized.slice(idx)}`;
    }
    return `${API_BASE}/data/${normalized.split("/").pop()}`;
  };

  const scanContent = (
    <div className="flex-1 grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Sidebar: URL Form + Scan History */}
        <aside className="lg:col-span-3 border-r border-[#e5e7eb] p-4 space-y-6 bg-white">
          <form onSubmit={handleStartScan} className="space-y-3">
            <label className="block text-xs font-medium text-[#18181b]">Target Website URL</label>
            <div className="flex items-center gap-2 bg-white border border-[#e5e7eb] focus-within:border-[#059669] rounded-xl px-3 py-2">
              <Globe className="w-4 h-4 text-[#71717a] shrink-0" />
              <input
                type="url"
                required
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                placeholder="https://example.com"
                className="bg-transparent text-sm w-full focus:outline-none text-[#18181b] placeholder:text-[#a1a1aa]"
              />
            </div>

            <div className="flex items-center justify-between gap-2 text-xs text-[#52525b]">
              <label className="flex items-center gap-2">
                Max pages:
                <input
                  type="number"
                  min={1}
                  max={10}
                  value={maxPages}
                  onChange={(e) => setMaxPages(e.target.value)}
                  className="w-14 bg-white border border-[#e5e7eb] rounded-lg px-2 py-1 text-[#18181b]"
                />
              </label>
              <label className="flex items-center gap-1.5 cursor-pointer">
                <input
                  type="checkbox"
                  checked={runLighthouse}
                  onChange={(e) => setRunLighthouse(e.target.checked)}
                  className="accent-[#059669]"
                />
                Lighthouse
              </label>
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="w-full py-2.5 px-5 rounded-lg bg-[#059669] hover:bg-[#047857] text-white disabled:opacity-50 text-sm font-semibold flex items-center justify-center gap-2 transition"
            >
              {submitting ? <Loader2 className="w-4 h-4 animate-spin" /> : null}
              Scan &amp; Auto-Fix
            </button>
          </form>

          {activeScan?.status === "completed" && (
            <div className="space-y-2 pt-2 border-t border-[#e5e7eb]">
              <a
                href={`${API_BASE}/api/scans/${activeScan.id}/report.pdf`}
                className="w-full inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-lg bg-[#18181b] hover:bg-[#3f3f46] text-white text-xs font-semibold"
              >
                <FileText className="w-3.5 h-3.5" />
                Download PDF Report
              </a>
              {currentPage && (
                <a
                  href={`${API_BASE}/api/pages/${currentPage.id}/download`}
                  className="w-full inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-lg bg-white hover:bg-[#f4f4f5] text-xs font-semibold border border-[#e5e7eb] text-[#18181b]"
                >
                  <Download className="w-3.5 h-3.5" />
                  Download Patched HTML
                </a>
              )}
              <a
                href={activeScan.url}
                target="_blank"
                rel="noreferrer"
                className="w-full inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-lg bg-white hover:bg-[#f4f4f5] text-xs font-semibold border border-[#e5e7eb] text-[#059669]"
              >
                <ExternalLink className="w-3.5 h-3.5" />
                Head to URL
              </a>
            </div>
          )}
        </aside>

        {/* Main Workspace */}
        <main className="lg:col-span-9 p-6 space-y-6 overflow-y-auto">
          {!activeScan ? (
            <div className="h-full flex flex-col items-center justify-center text-center text-slate-400 py-24">
              <ShieldAlert className="w-12 h-12 mb-3 text-slate-600" />
              <p className="text-base font-medium text-slate-300">
                Submit a website URL to start an accessibility audit
              </p>
              <p className="text-xs mt-1 max-w-md">
                Playwright + axe-core will crawl pages, retrieve WCAG 2.2 guidelines via FAISS RAG,
                generate fixes with Grok, and re-test automatically.
              </p>
            </div>
          ) : (
            <>
              {/* Status & Metrics */}
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <div className="p-4 rounded-xl bg-white border border-[#e5e7eb]">
                  <div className="text-xs text-[#71717a]">Status</div>
                  <div className="text-lg font-semibold capitalize mt-1 flex items-center gap-2 text-[#18181b]">
                    {!["completed", "failed"].includes(activeScan.status) && (
                      <Loader2 className="w-4 h-4 animate-spin text-[#059669]" />
                    )}
                    {activeScan.status}
                  </div>
                </div>
                <div className="p-4 rounded-xl bg-white border border-[#e5e7eb]">
                  <div className="text-xs text-[#71717a]">Pages Scanned</div>
                  <div className="text-lg font-semibold mt-1 text-[#18181b]">{activeScan.total_pages}</div>
                </div>
                <div className="p-4 rounded-xl bg-white border border-[#e5e7eb]">
                  <div className="text-xs text-[#71717a]">Violations Fixed</div>
                  <div className="text-lg font-semibold mt-1 text-[#18181b]">
                    {activeScan.fixed_violations} / {activeScan.total_violations}
                  </div>
                </div>
                <div className="p-4 rounded-xl bg-white border border-[#e5e7eb]">
                  <div className="text-xs text-[#71717a]">Score (Before → After)</div>
                  <div className="text-lg font-semibold mt-1 text-[#059669]">
                    {activeScan.accessibility_score_before ?? "--"}% →{" "}
                    {activeScan.accessibility_score_after ?? "--"}%
                  </div>
                </div>
              </div>

              {/* Page Tabs */}
              {activeScan.pages?.length > 0 && (
                <div className="flex items-center gap-2 overflow-x-auto pb-1">
                  {activeScan.pages.map((p, idx) => (
                    <button
                      key={p.id}
                      onClick={() => {
                        setActivePageIdx(idx);
                        setSelectedViolation(p.violations?.[0] || null);
                      }}
                      className={`px-3 py-1.5 rounded-md text-xs font-medium whitespace-nowrap border ${
                        activePageIdx === idx
                          ? "bg-white border-white text-black"
                          : "bg-zinc-950 border-zinc-800 text-zinc-300 hover:bg-zinc-900"
                      }`}
                    >
                      Page {idx + 1}: {p.title || p.url} ({p.violations?.length || 0})
                    </button>
                  ))}
                </div>
              )}

              {/* Violations + Monaco Diff */}
              {currentPage && currentPage.violations?.length === 0 ? (
                <div className="p-4 rounded-lg bg-zinc-950 border border-zinc-700 text-white text-sm flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4 shrink-0" />
                  <span>This URL is accessible — no WCAG 2.2 violations found.</span>
                </div>
              ) : currentPage ? (
                <div className="space-y-3">
                  <div className="flex flex-wrap items-center gap-1.5">
                    {["all", "critical", "serious", "verified", "failed"].map((f) => (
                      <button
                        key={f}
                        onClick={() => setViolationFilter(f)}
                        className={`px-2.5 py-1 rounded-md text-xs capitalize border ${
                          violationFilter === f
                            ? "bg-white text-black border-white font-medium"
                            : "bg-zinc-950 text-zinc-400 border-zinc-800 hover:border-zinc-600"
                        }`}
                      >
                        {f}
                      </button>
                    ))}
                  </div>
                  <div className="grid grid-cols-1 xl:grid-cols-12 gap-4">
                  <div className="xl:col-span-5 space-y-2 max-h-[420px] overflow-y-auto pr-1">
                    {filteredViolations.length === 0 ? (
                      <div className="p-4 rounded-lg bg-zinc-900 border border-zinc-700 text-zinc-300 text-sm">
                        No violations match this filter.
                      </div>
                    ) : (
                      filteredViolations.map((v) => (
                        <button
                          key={v.id}
                          onClick={() => setSelectedViolation(v)}
                          className={`w-full text-left p-3 rounded-lg border transition ${
                            selectedViolation?.id === v.id
                              ? "bg-zinc-900 border-white"
                              : "bg-zinc-950 border-zinc-800 hover:border-zinc-600"
                          }`}
                        >
                          <div className="flex items-center justify-between gap-2">
                            <span className="font-mono text-xs font-semibold">{v.rule_id}</span>
                            <span
                              className={`text-[10px] px-2 py-0.5 rounded-full border uppercase ${
                                IMPACT_STYLES[v.impact] || IMPACT_STYLES.moderate
                              }`}
                            >
                              {v.impact}
                            </span>
                          </div>
                          <p className="text-xs text-slate-300 mt-1 line-clamp-2">{v.description}</p>
                          <div className="flex items-center justify-between mt-2 text-[11px] text-slate-400">
                            <span className="truncate max-w-[180px] font-mono">
                              {v.target_selector}
                            </span>
                            <span
                              className={`capitalize ${
                                v.status === "verified"
                                  ? "text-emerald-400"
                                  : v.status === "failed"
                                  ? "text-red-400"
                                  : "text-amber-400"
                              }`}
                            >
                              {v.status}
                            </span>
                          </div>
                        </button>
                      ))
                    )}
                  </div>

                  <div className="xl:col-span-7 rounded-lg bg-zinc-950 border border-zinc-800 p-4 space-y-3">
                    {selectedViolation && activePatch ? (
                      <>
                        <div className="flex items-center justify-between">
                          <div>
                            <h3 className="text-sm font-semibold">
                              AI Repair ({activePatch.patch_type.toUpperCase()})
                            </h3>
                            <p className="text-xs text-zinc-400 mt-0.5">
                              {activePatch.explanation}
                            </p>
                          </div>
                          <div className="flex items-center gap-2">
                            <button
                              onClick={() => handlePatchDecision(activePatch.id, "approved")}
                              className={`inline-flex items-center gap-1 px-2.5 py-1 rounded text-xs font-medium border ${
                                activePatch.approval_status === "approved"
                                  ? "bg-white border-white text-black"
                                  : "bg-zinc-900 border-zinc-700 text-zinc-300 hover:bg-zinc-800"
                              }`}
                            >
                              <CheckCircle2 className="w-3.5 h-3.5" />
                              Approve
                            </button>
                            <button
                              onClick={handleSaveAndRetest}
                              disabled={retesting}
                              className="inline-flex items-center gap-1 px-2.5 py-1 rounded text-xs font-medium border bg-zinc-900 border-zinc-700 text-white hover:bg-zinc-800 disabled:opacity-50"
                            >
                              {retesting ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : null}
                              Save &amp; Re-Test
                            </button>
                            <button
                              onClick={() => handlePatchDecision(activePatch.id, "rejected")}
                              className={`inline-flex items-center gap-1 px-2.5 py-1 rounded text-xs font-medium border ${
                                activePatch.approval_status === "rejected"
                                  ? "bg-zinc-700 border-white text-white"
                                  : "bg-zinc-900 border-zinc-700 text-zinc-300 hover:bg-zinc-800"
                              }`}
                            >
                              <XCircle className="w-3.5 h-3.5" />
                              Reject
                            </button>
                          </div>
                        </div>

                        <div className="h-56 rounded overflow-hidden border border-slate-800">
                          <DiffEditor
                            height="100%"
                            theme="vs-dark"
                            language={activePatch.patch_type === "css" ? "css" : "html"}
                            original={activePatch.original_code || ""}
                            modified={editedCode}
                            onMount={(editor) => {
                              const modifiedEditor = editor.getModifiedEditor();
                              modifiedEditor.onDidChangeModelContent(() => {
                                setEditedCode(modifiedEditor.getValue());
                              });
                            }}
                            options={{ readOnly: false, minimap: { enabled: false }, fontSize: 12 }}
                          />
                        </div>

                        {selectedViolation.help_url && (
                          <a
                            href={selectedViolation.help_url}
                            target="_blank"
                            rel="noreferrer"
                            className="inline-flex items-center gap-1 text-xs text-indigo-400 hover:underline"
                          >
                            WCAG / Deque Reference <ExternalLink className="w-3 h-3" />
                          </a>
                        )}
                      </>
                    ) : (
                      <div className="h-64 flex items-center justify-center text-xs text-slate-500">
                        Select a violation to inspect the AI-generated code diff.
                      </div>
                    )}
                  </div>
                  </div>
                </div>
              ) : null}

              {/* Hybrid Preview: Original vs Improved */}
              {currentPage && (
                <div className="rounded-lg bg-zinc-950 border border-zinc-800 p-4 space-y-3">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2 text-sm font-semibold">
                      <Eye className="w-4 h-4 text-white" />
                      Original vs. Improved Preview
                    </div>
                    <div className="flex items-center gap-2">
                      {previewMode === "iframe" && currentPage.violations?.length > 0 && (
                        <button
                          onClick={() => setHighlightFixes((h) => !h)}
                          className={`px-2.5 py-1 rounded text-xs border ${
                            highlightFixes
                              ? "bg-white text-black border-white font-medium"
                              : "bg-black text-zinc-400 border-zinc-800 hover:border-zinc-600"
                          }`}
                        >
                          Highlight Fixes
                        </button>
                      )}
                      <div className="flex items-center gap-1 bg-black p-1 rounded-md border border-zinc-800 text-xs">
                      <button
                        onClick={() => setPreviewMode("iframe")}
                        className={`px-2.5 py-1 rounded ${
                          previewMode === "iframe" ? "bg-white text-black font-medium" : "text-zinc-400"
                        }`}
                      >
                        HTML Snapshot
                      </button>
                      <button
                        onClick={() => setPreviewMode("screenshot")}
                        className={`px-2.5 py-1 rounded ${
                          previewMode === "screenshot"
                            ? "bg-white text-black font-medium"
                            : "text-zinc-400"
                        }`}
                      >
                        Screenshots
                      </button>
                      </div>
                    </div>
                  </div>

                  {previewMode === "iframe" ? (
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                      <div>
                        <div className="text-xs text-slate-400 mb-1">Original</div>
                        <iframe
                          title="Original Preview"
                          src={`${API_BASE}/api/pages/${currentPage.id}/preview/original`}
                          sandbox="allow-same-origin"
                          className="w-full h-80 rounded border border-slate-800 bg-white"
                        />
                      </div>
                      <div>
                        <div className="text-xs text-emerald-400 mb-1">Improved (Patched)</div>
                        <iframe
                          title="Improved Preview"
                          src={`${API_BASE}/api/pages/${currentPage.id}/preview/improved?status=${activeScan.status}&highlight=${highlightFixes}`}
                          sandbox="allow-same-origin"
                          className="w-full h-80 rounded border border-emerald-500/40 bg-white"
                        />
                      </div>
                    </div>
                  ) : (
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                      <div>
                        <div className="text-xs text-slate-400 mb-1">Before Screenshot</div>
                        {currentPage.before_screenshot_path ? (
                          <img
                            src={toDataUrl(currentPage.before_screenshot_path)}
                            alt="Before accessibility fixes"
                            className="w-full rounded border border-slate-800"
                          />
                        ) : (
                          <div className="text-xs text-slate-500">No screenshot available</div>
                        )}
                      </div>
                      <div>
                        <div className="text-xs text-emerald-400 mb-1">After Screenshot</div>
                        {currentPage.after_screenshot_path ? (
                          <img
                            src={toDataUrl(currentPage.after_screenshot_path)}
                            alt="After accessibility fixes"
                            className="w-full rounded border border-emerald-500/40"
                          />
                        ) : (
                          <div className="text-xs text-slate-500">No screenshot available</div>
                        )}
                      </div>
                    </div>
                  )}
                </div>
              )}
            </>
          )}
        </main>
    </div>
  );

  return (
    <App1
      activeTab={activeTab}
      onSelectTab={setActiveTab}
      scanContent={scanContent}
      scans={scans}
      onSelectScan={(id) => {
        setSelectedViolation(null);
        setActivePageIdx(0);
        fetchScanDetail(id);
      }}
    />
  );
}
