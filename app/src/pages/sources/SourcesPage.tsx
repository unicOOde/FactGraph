import { useQuery } from "@tanstack/react-query";
import { api, SourceItem } from "@/lib/apiClient";
import { PageHeader } from "@/components/layout/PageHeader";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import {
  Mail, Database, Users, FileText, MessageSquare, Ticket, Briefcase, Plus, Sparkles,
} from "lucide-react";
import { useNavigate } from "react-router-dom";

const ICONS: Record<string, React.ComponentType<{ className?: string }>> = {
  mail: Mail, database: Database, users: Users, fileText: FileText,
  messageSquare: MessageSquare, ticket: Ticket, briefcase: Briefcase,
};

const COLOR: Record<string, string> = {
  info: "bg-info/15 text-info ring-info/30",
  success: "bg-success/15 text-success ring-success/30",
  warning: "bg-warning/15 text-warning ring-warning/30",
  primary: "bg-primary/15 text-primary ring-primary/30",
  destructive: "bg-destructive/15 text-destructive ring-destructive/30",
};

export default function SourcesPage() {
  const { data } = useQuery({ queryKey: ["sources"], queryFn: api.sources });
  const navigate = useNavigate();

  return (
    <div className="flex h-full flex-col">
      <PageHeader
        title="Sources"
        description="Raw data from across the company"
        actions={
          <Button size="sm" onClick={() => navigate("/build")} className="gap-1.5">
            <Sparkles className="h-3.5 w-3.5" /> Build Company Memory
          </Button>
        }
      />
      <div className="flex-1 p-6">
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {data?.items.map((s) => <SourceCard key={s.id} s={s} />)}
          <button className="group flex min-h-[120px] flex-col items-center justify-center gap-2 rounded-lg border border-dashed border-border bg-card/30 text-muted-foreground transition hover:border-primary/40 hover:text-foreground">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-secondary">
              <Plus className="h-5 w-5" />
            </div>
            <div className="text-sm font-medium">Connect Source</div>
            <div className="text-xs">Add more data</div>
          </button>
        </div>
        <div className="mt-6 flex items-center justify-between text-xs text-muted-foreground">
          <span>Total: {data?.totalRecords ?? 0} source records</span>
          <span>Last synced: {data?.lastSyncedMinutesAgo ?? 0} min ago</span>
        </div>
      </div>
    </div>
  );
}

function SourceCard({ s }: { s: SourceItem }) {
  const Icon = ICONS[s.icon] ?? Database;
  const colorCls = COLOR[s.color] ?? COLOR.primary;
  return (
    <Card className="group cursor-pointer p-4 transition hover:border-primary/30 hover:bg-card/80">
      <div className="flex items-start justify-between">
        <div className={`flex h-10 w-10 items-center justify-center rounded-lg ring-1 ring-inset ${colorCls}`}>
          <Icon className="h-5 w-5" />
        </div>
        {s.newCount > 0 && (
          <span className="rounded-md bg-primary/15 px-1.5 py-0.5 text-[10px] font-medium text-primary ring-1 ring-primary/30">
            +{s.newCount} new
          </span>
        )}
      </div>
      <div className="mt-4">
        <div className="text-sm font-medium">{s.name}</div>
        <div className="mt-1 text-2xl font-semibold tabular-nums">{s.count}</div>
        <div className="mt-1 text-[11px] text-muted-foreground">+{s.newCount} new</div>
      </div>
    </Card>
  );
}
