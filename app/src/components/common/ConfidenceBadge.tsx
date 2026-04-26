import { cn } from "@/lib/utils";

const map: Record<string, string> = {
  high: "bg-success/15 text-success ring-success/30",
  medium: "bg-warning/15 text-warning ring-warning/30",
  low: "bg-muted text-muted-foreground ring-border",
  HIGH: "bg-destructive/15 text-destructive ring-destructive/30",
  MEDIUM: "bg-warning/15 text-warning ring-warning/30",
  LOW: "bg-muted text-muted-foreground ring-border",
};

export function ConfidenceBadge({ level, className }: { level: string; className?: string }) {
  const cls = map[level] ?? map.low;
  const label = level.charAt(0).toUpperCase() + level.slice(1).toLowerCase();
  return (
    <span className={cn("inline-flex items-center rounded-md px-1.5 py-0.5 text-[10px] font-medium ring-1 ring-inset", cls, className)}>
      {label}
    </span>
  );
}
