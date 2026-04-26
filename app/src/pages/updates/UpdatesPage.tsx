import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/apiClient";
import { PageHeader } from "@/components/layout/PageHeader";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { ArrowRight, FileText, GitBranch, Zap, ShieldAlert } from "lucide-react";
import { toast } from "sonner";

export default function UpdatesPage() {
  const { data } = useQuery({ queryKey: ["update-preview"], queryFn: api.updatePreview });
  return (
    <div className="flex h-full flex-col">
      <PageHeader title="Source Update & Propagation" description="Simulate a change in the source system" />
      <div className="grid gap-4 p-6 lg:grid-cols-2">
        <Card className="p-5">
          <h3 className="text-sm font-semibold">{`IT Ticket ${data?.ticket.id ?? ""}`}</h3>
          <p className="mt-0.5 text-sm text-muted-foreground">{data?.ticket.title}</p>

          <div className="mt-5 space-y-4 text-sm">
            <div className="flex items-center gap-3">
              <span className="text-muted-foreground">Current status:</span>
              <Badge variant="secondary" className="bg-warning/15 text-warning ring-1 ring-warning/30">{data?.ticket.currentStatus}</Badge>
              <ArrowRight className="h-4 w-4 text-muted-foreground" />
              <span className="text-muted-foreground">New status:</span>
              <Badge variant="secondary" className="bg-success/15 text-success ring-1 ring-success/30">{data?.ticket.newStatus}</Badge>
            </div>
            <div>
              <div className="mb-1 text-[11px] uppercase tracking-wider text-muted-foreground">Resolution note</div>
              <p>{data?.ticket.note}</p>
            </div>
            <div>
              <div className="mb-1 text-[11px] uppercase tracking-wider text-muted-foreground">Update time</div>
              <code className="text-mono text-xs">{data?.ticket.updateTime}</code>
            </div>
          </div>

          <Button className="mt-6 w-full" onClick={() => toast.success("Update applied across memory")}>
            Apply Update
          </Button>
        </Card>

        <Card className="p-5">
          <h3 className="text-sm font-semibold">Impact Preview</h3>
          <p className="mt-0.5 text-xs text-muted-foreground">This update will affect:</p>
          <ul className="mt-4 space-y-3 text-sm">
            <Impact icon={Zap} label="Facts" value={data?.impact.facts ?? ""} />
            <Impact icon={FileText} label="Files" value={data?.impact.files ?? ""} />
            <Impact icon={GitBranch} label="Graph" value={data?.impact.graph ?? ""} />
            <Impact icon={ShieldAlert} label="Risk" value={data?.impact.risk ?? ""} />
          </ul>
          <button className="mt-4 text-xs font-medium text-primary hover:underline">See details →</button>
        </Card>
      </div>
    </div>
  );
}

function Impact({ icon: Icon, label, value }: { icon: any; label: string; value: string }) {
  return (
    <li className="flex items-start gap-3 rounded-md border border-border bg-secondary/30 p-3">
      <div className="flex h-8 w-8 items-center justify-center rounded-md bg-primary/15 text-primary ring-1 ring-primary/30">
        <Icon className="h-4 w-4" />
      </div>
      <div>
        <div className="text-xs font-medium uppercase tracking-wider text-muted-foreground">{label}</div>
        <div>{value}</div>
      </div>
    </li>
  );
}
