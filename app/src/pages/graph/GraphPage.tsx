import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/apiClient";
import { PageHeader } from "@/components/layout/PageHeader";
import { Card } from "@/components/ui/card";
import { Switch } from "@/components/ui/switch";
import { Checkbox } from "@/components/ui/checkbox";
import {
  User, Building2, Package, ShieldCheck, TicketIcon, Briefcase,
} from "lucide-react";

const ICONS: Record<string, React.ComponentType<{ className?: string }>> = {
  Person: User, Customer: Building2, Product: Package, Policy: ShieldCheck, Ticket: TicketIcon, Project: Briefcase,
};

const COLORS: Record<string, string> = {
  Person: "from-info/30 to-info/10 text-info ring-info/30",
  Customer: "from-primary/30 to-primary/10 text-primary ring-primary/40",
  Product: "from-accent/30 to-accent/10 text-accent ring-accent/30",
  Policy: "from-warning/30 to-warning/10 text-warning ring-warning/30",
  Ticket: "from-destructive/30 to-destructive/10 text-destructive ring-destructive/30",
  Project: "from-success/30 to-success/10 text-success ring-success/30",
};

function buildPosMap(nodes: { id: string }[]): Record<string, { x: number; y: number }> {
  const cx = 470, cy = 330, r = Math.min(260, 60 + nodes.length * 14);
  const map: Record<string, { x: number; y: number }> = {};
  nodes.forEach((n, i) => {
    const angle = (2 * Math.PI * i) / Math.max(nodes.length, 1) - Math.PI / 2;
    map[n.id] = { x: Math.round(cx + r * Math.cos(angle)), y: Math.round(cy + r * Math.sin(angle)) };
  });
  return map;
}

export default function GraphPage() {
  const { data } = useQuery({ queryKey: ["graph"], queryFn: api.graph });
  const types = useMemo(() => Array.from(new Set((data?.nodes ?? []).map((n) => n.type))), [data]);
  const [enabled, setEnabled] = useState<Record<string, boolean>>({});
  const isOn = (t: string) => enabled[t] ?? true;

  const visibleNodes = data?.nodes.filter((n) => isOn(n.type)) ?? [];
  const visibleIds = new Set(visibleNodes.map((n) => n.id));
  const visibleEdges = data?.edges.filter((e) => visibleIds.has(e.from) && visibleIds.has(e.to)) ?? [];
  const POS = useMemo(() => buildPosMap(visibleNodes), [visibleNodes]);

  return (
    <div className="flex h-full flex-col">
      <PageHeader title="Graph" description="Entity relationships" />
      <div className="grid flex-1 grid-cols-[1fr_240px] overflow-hidden">
        <div className="relative overflow-hidden bg-[radial-gradient(circle_at_50%_30%,hsl(252_60%_18%/0.4),transparent_60%)]">
          <svg className="h-full w-full" viewBox="0 0 940 660" preserveAspectRatio="xMidYMid meet">
            <defs>
              <marker id="arrow" markerWidth="10" markerHeight="10" refX="9" refY="3" orient="auto" markerUnits="strokeWidth">
                <path d="M0,0 L0,6 L9,3 z" fill="hsl(var(--muted-foreground))" />
              </marker>
            </defs>
            {visibleEdges.map((e, i) => {
              const a = POS[e.from], b = POS[e.to];
              if (!a || !b) return null;
              const mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2;
              return (
                <g key={i}>
                  <line x1={a.x} y1={a.y} x2={b.x} y2={b.y} stroke="hsl(var(--border))" strokeWidth={1.5} markerEnd="url(#arrow)" />
                  <text x={mx} y={my - 6} textAnchor="middle" className="fill-muted-foreground text-[10px]">{e.label}</text>
                </g>
              );
            })}
            {visibleNodes.map((n) => {
              const p = POS[n.id]; if (!p) return null;
              const Icon = ICONS[n.type] ?? Building2;
              return (
                <foreignObject key={n.id} x={p.x - 90} y={p.y - 30} width={180} height={60}>
                  <div className={`flex h-full w-full items-center gap-2 rounded-lg bg-gradient-to-br ${COLORS[n.type] ?? COLORS.Customer} p-2 ring-1 ring-inset backdrop-blur`}>
                    <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-md bg-background/40">
                      <Icon className="h-4 w-4" />
                    </div>
                    <div className="min-w-0">
                      <div className="truncate text-xs font-semibold text-foreground">{n.label}</div>
                      <div className="text-[10px] text-muted-foreground">{n.type}</div>
                    </div>
                  </div>
                </foreignObject>
              );
            })}
          </svg>
        </div>

        <Card className="m-4 h-fit p-4">
          <h3 className="mb-3 text-sm font-semibold">Filters</h3>
          <div className="space-y-2">
            {types.map((t) => (
              <label key={t} className="flex items-center gap-2 text-sm">
                <Checkbox checked={isOn(t)} onCheckedChange={(v) => setEnabled((s) => ({ ...s, [t]: !!v }))} />
                {t}s
              </label>
            ))}
          </div>
          <div className="mt-4 flex items-center justify-between border-t border-border pt-3 text-sm">
            <span>Show conflicts</span>
            <Switch defaultChecked />
          </div>
        </Card>
      </div>
    </div>
  );
}
