import type { ChartConfig } from "@/components/ui/chart";

export const app1User = {
  name: "Alex Morgan",
  initials: "AM",
  avatar: "https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=200&auto=format&fit=crop&q=80",
};

export const app1ChartConfig: ChartConfig = {
  opened: { label: "Opened", color: "#a1a1aa" },
  completed: { label: "Completed", color: "#ffffff" },
};

export const app1Chart = [
  { week: "W1", opened: 18, completed: 14 },
  { week: "W2", opened: 22, completed: 19 },
  { week: "W3", opened: 16, completed: 21 },
  { week: "W4", opened: 25, completed: 23 },
  { week: "W5", opened: 20, completed: 24 },
  { week: "W6", opened: 28, completed: 26 },
  { week: "W7", opened: 24, completed: 29 },
  { week: "W8", opened: 21, completed: 27 },
];

export const app1Projects = [
  {
    id: "p1",
    name: "WCAG 2.2 Audit Engine",
    description: "Automated Playwright + axe-core multi-page crawler and validator.",
    status: "In progress" as const,
    progress: 82,
    dueDate: "Dec 18",
    team: [
      { name: "Alex Morgan", initials: "AM", avatar: "https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=100&auto=format&fit=crop&q=80" },
      { name: "Sam Lee", initials: "SL", avatar: "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=100&auto=format&fit=crop&q=80" },
    ],
  },
  {
    id: "p2",
    name: "RAG Repair Pipeline",
    description: "FAISS + Sentence Transformers retrieval for WCAG 2.2 patches.",
    status: "In review" as const,
    progress: 95,
    dueDate: "Dec 12",
    team: [
      { name: "Jordan Kim", initials: "JK", avatar: "https://images.unsplash.com/photo-1517841905240-472988babdf9?w=100&auto=format&fit=crop&q=80" },
    ],
  },
];

export const app1Activity = [
  {
    id: "a1",
    person: { name: "Alex Morgan", initials: "AM", avatar: "https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=100&auto=format&fit=crop&q=80" },
    action: "verified 25 WCAG 2.2 patches on MarsCommuter",
    time: "12m ago",
  },
  {
    id: "a2",
    person: { name: "Sam Lee", initials: "SL", avatar: "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=100&auto=format&fit=crop&q=80" },
    action: "exported PDF accessibility report",
    time: "1h ago",
  },
];
