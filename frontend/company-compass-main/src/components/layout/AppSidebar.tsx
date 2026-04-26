import { NavLink, useLocation } from "react-router-dom";
import {
  Sidebar, SidebarContent, SidebarGroup, SidebarGroupContent, SidebarMenu,
  SidebarMenuButton, SidebarMenuItem, SidebarHeader, SidebarFooter, useSidebar,
} from "@/components/ui/sidebar";
import { Badge } from "@/components/ui/badge";
import {
  Boxes, Network, AlertTriangle, Database, ListChecks, Code2, Settings,
  Sparkles, GitBranch, RefreshCw,
} from "lucide-react";

const items = [
  { title: "Company Memory", url: "/memory", icon: Boxes },
  { title: "Graph", url: "/graph", icon: Network },
  { title: "Conflicts", url: "/conflicts", icon: AlertTriangle, badge: 3 },
  { title: "Sources", url: "/sources", icon: Database },
  { title: "Review Queue", url: "/review", icon: ListChecks },
  { title: "API Context", url: "/api-context", icon: Code2 },
  { title: "Updates", url: "/updates", icon: RefreshCw },
  { title: "Change Log", url: "/changelog", icon: GitBranch },
];

export function AppSidebar() {
  const { state } = useSidebar();
  const collapsed = state === "collapsed";
  const { pathname } = useLocation();

  return (
    <Sidebar collapsible="icon" className="border-r border-sidebar-border">
      <SidebarHeader className="px-3 py-4">
        <div className="flex items-center gap-2">
          <div className="flex h-8 w-8 items-center justify-center rounded-md bg-primary/15 ring-1 ring-primary/30">
            <Sparkles className="h-4 w-4 text-primary" />
          </div>
          {!collapsed && (
            <div className="leading-tight">
              <div className="text-sm font-semibold text-sidebar-foreground">FactoryMemory</div>
              <div className="text-[11px] text-muted-foreground">MemoryFS · v0.1</div>
            </div>
          )}
        </div>
      </SidebarHeader>

      <SidebarContent>
        <SidebarGroup>
          <SidebarGroupContent>
            <SidebarMenu>
              {items.map((item) => {
                const active = pathname === item.url || (item.url === "/memory" && pathname === "/");
                return (
                  <SidebarMenuItem key={item.title}>
                    <SidebarMenuButton asChild isActive={active}>
                      <NavLink to={item.url} className="flex items-center gap-2">
                        <item.icon className="h-4 w-4 shrink-0" />
                        {!collapsed && <span className="flex-1 truncate text-sm">{item.title}</span>}
                        {!collapsed && item.badge ? (
                          <Badge variant="secondary" className="h-5 bg-destructive/15 px-1.5 text-[10px] text-destructive ring-1 ring-destructive/30">
                            {item.badge}
                          </Badge>
                        ) : null}
                      </NavLink>
                    </SidebarMenuButton>
                  </SidebarMenuItem>
                );
              })}
            </SidebarMenu>
          </SidebarGroupContent>
        </SidebarGroup>
      </SidebarContent>

      <SidebarFooter className="border-t border-sidebar-border p-3">
        <NavLink to="/settings" className="flex items-center gap-2 text-xs text-muted-foreground hover:text-foreground">
          <Settings className="h-4 w-4" />
          {!collapsed && <span>Settings</span>}
        </NavLink>
      </SidebarFooter>
    </Sidebar>
  );
}
