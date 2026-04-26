import { useQuery } from "@tanstack/react-query";
import { api, Conflict } from "@/lib/apiClient";
import { PageHeader } from "@/components/layout/PageHeader";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { ConfidenceBadge } from "@/components/common/ConfidenceBadge";
import { toast } from "sonner";

export default function ConflictsPage() {
  const { data } = useQuery({ queryKey: ["conflicts"], queryFn: api.conflicts });
  return (
    <div className="flex h-full flex-col">
      <PageHeader
        title="Conflicts"
        description="Review and resolve important ambiguities"
        actions={<span className="text-xs text-muted-foreground">{data?.items.length ?? 0} open conflicts</span>}
      />
      <div className="space-y-4 p-6">
        {data?.items.map((c) => <ConflictCard key={c.id} c={c} />)}
      </div>
    </div>
  );
}

function ConflictCard({ c }: { c: Conflict }) {
  return (
    <Card className="p-5">
      <div className="mb-4 flex items-center gap-2">
        <ConfidenceBadge level={c.severity} />
        <h3 className="text-sm font-semibold">{c.title}</h3>
      </div>
      <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
        {c.sources.map((s, i) => (
          <div key={i} className="rounded-md border border-border bg-secondary/30 p-3">
            <div className="mb-1 flex items-center gap-2 text-xs">
              <span className="rounded bg-primary/15 px-1.5 py-0.5 font-medium text-primary ring-1 ring-primary/30">{s.label}</span>
              <code className="text-mono text-[11px] text-muted-foreground">{s.ref}</code>
            </div>
            <div className="text-sm font-medium">{s.claim}</div>
            <div className="mt-2 flex items-center justify-between text-[11px] text-muted-foreground">
              <span>Observed: {s.observed}</span>
              <span>Confidence: {s.confidence.toFixed(2)}</span>
            </div>
          </div>
        ))}
      </div>
      <div className="mt-4 grid grid-cols-1 gap-4 lg:grid-cols-[1fr_auto]">
        <div className="space-y-2 text-sm">
          <div>
            <div className="text-[11px] uppercase tracking-wider text-muted-foreground">Why this matters</div>
            <p className="text-foreground/90">{c.why}</p>
          </div>
          <div>
            <div className="text-[11px] uppercase tracking-wider text-muted-foreground">Recommended action</div>
            <p className="text-foreground/90">{c.recommended}</p>
          </div>
        </div>
        <div className="flex flex-col gap-2">
          <Button size="sm" variant="secondary" onClick={() => toast.success(`Accepted ${c.sources[0]?.label}`)}>Accept {c.sources[0]?.label}</Button>
          <Button size="sm" variant="secondary" onClick={() => toast.success(`Accepted ${c.sources[1]?.label}`)}>Accept {c.sources[1]?.label}</Button>
          <Button size="sm" onClick={() => toast.success("Merged fact created")}>Create merged fact</Button>
          <Button size="sm" variant="ghost" onClick={() => toast("Assigned to human owner")}>Assign human owner</Button>
        </div>
      </div>
    </Card>
  );
}
