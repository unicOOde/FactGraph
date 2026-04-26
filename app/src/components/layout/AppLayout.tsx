import { ReactNode } from "react";
import { SidebarProvider, SidebarTrigger } from "@/components/ui/sidebar";
import { AppSidebar } from "./AppSidebar";
import { Button } from "@/components/ui/button";
import { Search, Sparkles, Activity, ChevronDown } from "lucide-react";
import { useNavigate } from "react-router-dom";

export function AppLayout({ children }: { children: ReactNode }) {
  const navigate = useNavigate();
  return (
    <SidebarProvider>
      <div className="flex min-h-screen w-full bg-background">
        <AppSidebar />
        <div className="flex flex-1 flex-col">
          <header className="sticky top-0 z-30 flex h-14 items-center gap-3 border-b border-border bg-background/80 px-4 backdrop-blur">
            <SidebarTrigger className="text-muted-foreground hover:text-foreground" />
            <button className="flex items-center gap-2 rounded-md px-2 py-1 text-sm font-medium hover:bg-secondary/60">
              <div className="h-5 w-5 rounded bg-gradient-to-br from-primary to-accent" />
              ACME Workspace
              <ChevronDown className="h-3.5 w-3.5 text-muted-foreground" />
            </button>

            <div className="ml-4 hidden flex-1 max-w-md items-center gap-2 rounded-md border border-border bg-secondary/40 px-3 py-1.5 text-sm text-muted-foreground md:flex">
              <Search className="h-4 w-4" />
              <span className="flex-1">Search facts, files, entities…</span>
              <kbd className="rounded border border-border bg-background px-1.5 text-[10px]">⌘K</kbd>
            </div>

            <div className="ml-auto flex items-center gap-3">
              <div className="hidden items-center gap-1.5 text-xs text-muted-foreground md:flex">
                <Activity className="h-3.5 w-3.5 text-success" />
                Synced 1m ago
              </div>
              <Button size="sm" onClick={() => navigate("/build")} className="gap-1.5">
                <Sparkles className="h-3.5 w-3.5" />
                Build Company Memory
              </Button>
            </div>
          </header>

          <main className="flex-1 overflow-auto scrollbar-thin">{children}</main>
        </div>
      </div>
    </SidebarProvider>
  );
}
