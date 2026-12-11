"use client";

import { Area, AreaChart, CartesianGrid, XAxis, YAxis } from "recharts";
import { BarChart3, CheckCircle2, FileText, Globe, ShieldAlert } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { ChartContainer, ChartLegend, ChartLegendContent, ChartTooltip, ChartTooltipContent } from "@/components/ui/chart";
import { SidebarInset, SidebarProvider, SidebarTrigger } from "@/components/ui/app-1-utils/sidebar";
import { App1Sidebar } from "@/components/ui/app-1-utils/app-1-sidebar";

const API_BASE =
  import.meta.env.VITE_API_URL ||
  (typeof window !== "undefined" && window.location.hostname !== "localhost"
    ? "https://accesor-ai-o6de.onrender.com"
    : "");

const CHART_CONFIG = {
  total: { label: "Violations Found", color: "#71717a" },
  fixed: { label: "Violations Fixed", color: "#059669" },
};

export function App1({
  activeTab = "scan",
  onSelectTab,
  scanContent,
  scans = [],
  onSelectScan,
}: {
  activeTab?: string;
  onSelectTab?: (tab: string) => void;
  scanContent?: React.ReactNode;
  scans?: any[];
  onSelectScan?: (scanId: number) => void;
}) {
  const totalScans = scans.length;
  const totalPages = scans.reduce((acc, s) => acc + (s.total_pages || 0), 0);
  const totalViolations = scans.reduce((acc, s) => acc + (s.total_violations || 0), 0);
  const fixedViolations = scans.reduce((acc, s) => acc + (s.fixed_violations || 0), 0);
  const completedWithScore = scans.filter((s) => s.accessibility_score_after != null);
  const avgScore = completedWithScore.length
    ? (
        completedWithScore.reduce((acc, s) => acc + s.accessibility_score_after, 0) /
        completedWithScore.length
      ).toFixed(1)
    : "--";

  const chartData = scans
    .slice(0, 8)
    .reverse()
    .map((s, idx) => ({
      name: `#${s.id || idx + 1}`,
      total: s.total_violations || 0,
      fixed: s.fixed_violations || 0,
    }));

  const stats = [
    { label: "Total Scans", value: String(totalScans), hint: "Recorded audits", icon: Globe },
    { label: "Pages Scanned", value: String(totalPages), hint: "Crawled via Playwright", icon: FileText },
    { label: "Violations Fixed", value: `${fixedViolations} / ${totalViolations}`, hint: "Verified by axe-core", icon: CheckCircle2 },
    { label: "Avg Score (After)", value: `${avgScore}%`, hint: "Across completed scans", icon: BarChart3 },
  ];

  return (
    <SidebarProvider>
      <App1Sidebar activeTab={activeTab} onSelectTab={onSelectTab} />
      <SidebarInset className="min-w-0">
        <header className="sticky top-0 z-10 flex h-16 items-center gap-3 border-b bg-background px-4 sm:px-6">
          <SidebarTrigger aria-label="Toggle navigation" />
          <h1 className="truncate text-lg font-semibold">
            {activeTab === "scan"
              ? "Accessibility Scanner"
              : activeTab === "recent"
              ? "Recent Scans"
              : "Accessibility Overview"}
          </h1>
        </header>

        <main className="flex flex-1 flex-col gap-6 p-4 sm:p-6">
          {activeTab === "scan" && scanContent ? (
            scanContent
          ) : activeTab === "recent" ? (
            <Card>
              <CardHeader>
                <CardTitle>Recent Scans</CardTitle>
                <CardDescription>Click any scan to inspect violations and patches</CardDescription>
              </CardHeader>
              <CardContent className="flex flex-col gap-3">
                {scans.length === 0 ? (
                  <div className="flex items-center gap-2 text-sm text-muted-foreground">
                    <ShieldAlert className="h-4 w-4" />
                    No scans recorded yet.
                  </div>
                ) : (
                  scans.map((s) => (
                    <button
                      key={s.id}
                      onClick={() => {
                        onSelectScan?.(s.id);
                        onSelectTab?.("scan");
                      }}
                      className="flex items-center justify-between gap-4 rounded-md border p-3 text-left hover:bg-accent transition"
                    >
                      <div className="min-w-0">
                        <div className="truncate text-sm font-medium">{s.url}</div>
                        <div className="text-xs text-muted-foreground">
                          {s.total_pages} pages • {s.fixed_violations}/{s.total_violations} fixed • {s.total_violations} issues
                        </div>
                      </div>
                      <div className="flex items-center gap-2 shrink-0">
                        {s.status === "completed" && (
                          <a
                            href={`${API_BASE}/api/scans/${s.id}/report.pdf`}
                            onClick={(e) => e.stopPropagation()}
                            className="inline-flex items-center gap-1 rounded border border-zinc-700 bg-zinc-900 px-2.5 py-1 text-xs font-medium text-white hover:bg-zinc-800"
                          >
                            <FileText className="h-3 w-3" />
                            PDF
                          </a>
                        )}
                        <Badge variant={s.status === "completed" ? "default" : "secondary"}>
                          {s.status}
                        </Badge>
                      </div>
                    </button>
                  ))
                )}
              </CardContent>
            </Card>
          ) : (
            <>
              <Card className="border-[#e5e7eb] bg-white shadow-sm">
                <CardHeader className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                  <div className="space-y-1.5">
                    <CardTitle className="text-xl tracking-tight text-[#18181b]">
                      Web Accessor — AI-Powered WCAG 2.2 Accessibility Checker
                    </CardTitle>
                    <CardDescription className="max-w-2xl text-sm text-[#52525b]">
                      Automatically crawl websites with Playwright, detect WCAG 2.2 violations via
                      axe-core &amp; custom heuristics, retrieve guidelines with FAISS RAG, generate
                      HTML/CSS/JS patches using AI, and re-validate fixes in real time.
                    </CardDescription>
                  </div>
                  <button
                    onClick={() => onSelectTab?.("scan")}
                    className="shrink-0 rounded-lg bg-[#059669] px-5 py-2.5 text-sm font-semibold text-white hover:bg-[#047857] transition shadow-sm"
                  >
                    Start New Scan
                  </button>
                </CardHeader>
              </Card>

              <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                {stats.map((stat) => (
                  <Card key={stat.label}>
                    <CardHeader className="flex flex-row items-center justify-between">
                      <CardTitle className="text-sm font-medium">{stat.label}</CardTitle>
                      <stat.icon aria-hidden className="size-5 text-muted-foreground" />
                    </CardHeader>
                    <CardContent>
                      <p className="text-2xl font-semibold tabular-nums">{stat.value}</p>
                      <p className="text-xs text-muted-foreground">{stat.hint}</p>
                    </CardContent>
                  </Card>
                ))}
              </div>

              <Card>
                <CardHeader>
                  <CardTitle>Violations Found vs. Fixed</CardTitle>
                  <CardDescription>Real-time results from your recent accessibility scans</CardDescription>
                </CardHeader>
                <CardContent>
                  {chartData.length === 0 ? (
                    <div className="flex h-48 items-center justify-center text-sm text-muted-foreground">
                      No scans yet. Go to the Scan tab to audit a website.
                    </div>
                  ) : (
                    <ChartContainer config={CHART_CONFIG} className="h-64 w-full">
                      <AreaChart data={chartData} margin={{ left: 4, right: 4, top: 8 }} accessibilityLayer>
                        <defs>
                          <linearGradient id="app1Fixed" x1="0" y1="0" x2="0" y2="1">
                            <stop offset="0%" stopColor="var(--color-fixed)" stopOpacity={0.25} />
                            <stop offset="100%" stopColor="var(--color-fixed)" stopOpacity={0.02} />
                          </linearGradient>
                        </defs>
                        <CartesianGrid vertical={false} strokeDasharray="3 3" />
                        <XAxis dataKey="name" tickLine={false} axisLine={false} tickMargin={8} />
                        <YAxis tickLine={false} axisLine={false} width={32} />
                        <ChartTooltip content={<ChartTooltipContent />} />
                        <ChartLegend content={<ChartLegendContent />} />
                        <Area dataKey="total" type="monotone" stroke="var(--color-total)" strokeDasharray="4 4" fill="none" strokeWidth={2} />
                        <Area dataKey="fixed" type="monotone" stroke="var(--color-fixed)" fill="url(#app1Fixed)" strokeWidth={2} />
                      </AreaChart>
                    </ChartContainer>
                  )}
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle>Recent Audits</CardTitle>
                  <CardDescription>Click any scan to inspect violations and patches</CardDescription>
                </CardHeader>
                <CardContent className="flex flex-col gap-3">
                  {scans.length === 0 ? (
                    <div className="flex items-center gap-2 text-sm text-muted-foreground">
                      <ShieldAlert className="h-4 w-4" />
                      No audits recorded yet.
                    </div>
                  ) : (
                    scans.slice(0, 10).map((s) => (
                      <button
                        key={s.id}
                        onClick={() => {
                          onSelectScan?.(s.id);
                          onSelectTab?.("scan");
                        }}
                        className="flex items-center justify-between gap-4 rounded-md border p-3 text-left hover:bg-accent transition"
                      >
                        <div className="min-w-0">
                          <div className="truncate text-sm font-medium">{s.url}</div>
                          <div className="text-xs text-muted-foreground">
                            {s.total_pages} pages • {s.fixed_violations}/{s.total_violations} fixed
                          </div>
                        </div>
                        <Badge variant={s.status === "completed" ? "default" : "secondary"}>
                          {s.status}
                        </Badge>
                      </button>
                    ))
                  )}
                </CardContent>
              </Card>
            </>
          )}
        </main>
      </SidebarInset>
    </SidebarProvider>
  );
}

export default App1;
