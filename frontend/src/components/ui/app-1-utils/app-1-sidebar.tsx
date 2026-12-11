import { History, Home, ScanSearch } from "lucide-react";
import { useSidebar } from "@/components/ui/app-1-utils/sidebar";

const NAV_ITEMS = [
  { id: "overview", label: "Overview", icon: Home },
  { id: "scan", label: "Scan", icon: ScanSearch },
  { id: "recent", label: "Recent Scans", icon: History },
];

export function App1Sidebar({
  activeTab = "scan",
  onSelectTab,
}: {
  activeTab?: string;
  onSelectTab?: (tab: string) => void;
}) {
  const { open } = useSidebar();
  if (!open) return null;

  return (
    <aside className="sticky top-0 hidden h-screen w-60 shrink-0 border-r bg-card p-4 md:flex md:flex-col md:gap-2">
      <div className="mb-4 px-2 text-sm font-semibold tracking-tight">Web Accessor</div>
      <nav className="flex flex-col gap-1">
        {NAV_ITEMS.map((item) => {
          const isActive = activeTab === item.id;
          return (
            <button
              key={item.id}
              onClick={() => onSelectTab?.(item.id)}
              className={`flex items-center gap-2.5 rounded-md px-2.5 py-2 text-sm transition ${
                isActive
                  ? "bg-primary text-primary-foreground font-medium"
                  : "text-muted-foreground hover:bg-accent hover:text-accent-foreground"
              }`}
            >
              <item.icon className="h-4 w-4" />
              <span>{item.label}</span>
            </button>
          );
        })}
      </nav>
    </aside>
  );
}
