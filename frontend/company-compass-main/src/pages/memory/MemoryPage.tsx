import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api, EntityResponse, KeyFact, ProvenanceItem, TreeNode } from "@/lib/apiClient";
import { PageHeader } from "@/components/layout/PageHeader";
import { Card } from "@/components/ui/card";
import { ConfidenceBadge } from "@/components/common/ConfidenceBadge";
import { Sheet, SheetContent, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import { Folder, FolderOpen, FileText, ChevronRight, ExternalLink, AlertOctagon, Clock, GitBranch } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";

export default function MemoryPage() {
  const { data: filesData } = useQuery({ queryKey: ["files"], queryFn: api.files });
  const { data: entity } = useQuery({ queryKey: ["entity"], queryFn: () => api.entity("acme") });
  const { data: prov } = useQuery({ queryKey: ["prov"], queryFn: api.provenance });
  const [openFact, setOpenFact] = useState<string | null>(null);
  const provItem: ProvenanceItem | undefined = openFact && prov ? prov[openFact] : undefined;

  return (
    <div className="flex h-full flex-col">
      <PageHeader title="Company Memory" description={entity?.path ?? ""} />
      <div className="grid flex-1 grid-cols-[260px_1fr] overflow-hidden">
        <aside className="overflow-auto border-r border-border bg-card/30 p-2 scrollbar-thin">
          {filesData?.tree.map((n, i) => <TreeRow key={i} node={n} depth={0} />)}
        </aside>
        <section className="overflow-auto p-6 scrollbar-thin">
          {entity && <EntityView entity={entity} onFactClick={setOpenFact} />}
        </section>
      </div>

      <Sheet open={!!openFact} onOpenChange={(o) => !o && setOpenFact(null)}>
        <SheetContent className="w-[480px] sm:max-w-[480px]">
          <SheetHeader>
            <SheetTitle className="text-base">Fact Provenance</SheetTitle>
          </SheetHeader>
          {provItem && (
            <div className="mt-6 space-y-5 text-sm">
              <Field label="Claim">{provItem.claim}</Field>
              <Field label="Source">
                <code className="text-mono text-xs text-primary">{provItem.source}</code>
              </Field>
              <Field label="Section">{provItem.section}</Field>
              <Field label="Excerpt">
                <blockquote className="border-l-2 border-primary/50 pl-3 italic text-muted-foreground">
                  "{provItem.excerpt}"
                </blockquote>
              </Field>
              <div className="grid grid-cols-2 gap-4">
                <Field label="Observed"><span className="text-mono text-xs">{provItem.observed}</span></Field>
                <Field label="Confidence">{Math.round(provItem.confidence * 100)}%</Field>
              </div>
              <Field label="Used in">{provItem.filesUsed} files</Field>
              <button className="inline-flex items-center gap-1.5 text-xs font-medium text-primary hover:underline">
                View source document <ExternalLink className="h-3 w-3" />
              </button>
            </div>
          )}
        </SheetContent>
      </Sheet>
    </div>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div>
      <div className="mb-1 text-[11px] uppercase tracking-wider text-muted-foreground">{label}</div>
      <div className="text-sm">{children}</div>
    </div>
  );
}

function TreeRow({ node, depth }: { node: TreeNode; depth: number }) {
  const [open, setOpen] = useState(node.open ?? depth === 0);
  if (node.type === "folder") {
    return (
      <div>
        <button
          onClick={() => setOpen((o) => !o)}
          className="flex w-full items-center gap-1.5 rounded px-2 py-1 text-sm text-sidebar-foreground hover:bg-sidebar-accent"
          style={{ paddingLeft: 8 + depth * 12 }}
        >
          <ChevronRight className={cn("h-3 w-3 transition-transform", open && "rotate-90")} />
          {open ? <FolderOpen className="h-3.5 w-3.5 text-primary" /> : <Folder className="h-3.5 w-3.5 text-muted-foreground" />}
          <span className="truncate">{node.name}</span>
        </button>
        {open && node.children?.map((c, i) => <TreeRow key={i} node={c} depth={depth + 1} />)}
      </div>
    );
  }
  return (
    <button
      className={cn(
        "flex w-full items-center gap-1.5 rounded px-2 py-1 text-sm hover:bg-sidebar-accent",
        node.active && "bg-primary/15 text-primary",
      )}
      style={{ paddingLeft: 22 + depth * 12 }}
    >
      <FileText className="h-3.5 w-3.5" />
      <span className="truncate">{node.name}</span>
    </button>
  );
}

function EntityView({ entity, onFactClick }: { entity: EntityResponse; onFactClick: (id: string) => void }) {
  return (
    <div className="grid grid-cols-1 gap-6 xl:grid-cols-[1fr_320px]">
      <div className="space-y-6">
        <Card className="p-6">
          <div className="mb-1 flex items-center gap-2">
            <h2 className="text-lg font-semibold">{entity.name}</h2>
            <Badge variant="secondary" className="bg-primary/15 text-primary ring-1 ring-primary/30">{entity.type}</Badge>
            <span className="ml-auto text-xs text-muted-foreground">Last updated: {entity.lastUpdated}</span>
          </div>
          <h3 className="mt-4 text-xs font-medium uppercase tracking-wider text-muted-foreground">Summary</h3>
          <p className="mt-1.5 text-sm leading-relaxed text-foreground/90">{entity.summary}</p>

          <h3 className="mt-6 text-xs font-medium uppercase tracking-wider text-muted-foreground">Key Facts</h3>
          <div className="mt-2 divide-y divide-border rounded-md border border-border">
            {entity.keyFacts.map((f) => <FactRow key={f.id} f={f} onClick={() => onFactClick(f.id)} />)}
          </div>

          <h3 className="mt-6 text-xs font-medium uppercase tracking-wider text-muted-foreground">Open Risks ({entity.openRisks.length})</h3>
          <ul className="mt-2 space-y-1.5 text-sm">
            {entity.openRisks.map((r, i) => (
              <li key={i} className="flex items-start gap-2 text-foreground/90">
                <AlertOctagon className="mt-0.5 h-3.5 w-3.5 shrink-0 text-warning" />
                {r}
              </li>
            ))}
          </ul>
        </Card>
      </div>

      <Card className="h-fit p-5">
        <h3 className="text-sm font-semibold">Recent Changes</h3>
        <ul className="mt-3 space-y-3 text-sm">
          {entity.recentChanges.map((c, i) => (
            <li key={i} className="space-y-0.5">
              <div className="flex items-center gap-1.5 text-xs text-muted-foreground">
                {c.kind === "fact" ? <Clock className="h-3 w-3" /> : c.kind === "graph" ? <GitBranch className="h-3 w-3" /> : <FileText className="h-3 w-3" />}
                {c.title}
              </div>
              <div className="text-foreground/90">{c.detail}</div>
              {c.from && (
                <div className="text-mono text-xs">
                  <span className="text-destructive line-through">{c.from}</span>{" → "}
                  <span className="text-success">{c.to}</span>
                </div>
              )}
            </li>
          ))}
        </ul>
      </Card>
    </div>
  );
}

function FactRow({ f, onClick }: { f: KeyFact; onClick: () => void }) {
  return (
    <button onClick={onClick} className="flex w-full items-center gap-3 px-3 py-2 text-left text-sm transition hover:bg-secondary/40">
      <span className="flex-1 text-foreground/90">
        <span className="text-muted-foreground">{f.label}{f.value && ":"}</span>{" "}
        <span className="font-medium">{f.value}</span>
      </span>
      <ConfidenceBadge level={f.confidence} />
    </button>
  );
}
