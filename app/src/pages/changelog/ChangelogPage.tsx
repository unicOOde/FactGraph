import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/apiClient";
import { PageHeader } from "@/components/layout/PageHeader";
import { Card } from "@/components/ui/card";
import { Clock, FileText, GitBranch } from "lucide-react";

export default function ChangelogPage() {
  const { data } = useQuery({ queryKey: ["changelog"], queryFn: api.changelog });
  return (
    <div className="flex h-full flex-col">
      <PageHeader title="Change Log" description="Living memory updates" />
      <div className="p-6">
        <Card className="divide-y divide-border">
          {data?.items.map((c, i) => {
            const Icon = c.kind === "fact" ? Clock : c.kind === "graph" ? GitBranch : FileText;
            return (
              <div key={i} className="flex items-start gap-3 p-4">
                <div className="flex h-8 w-8 items-center justify-center rounded-md bg-secondary text-muted-foreground ring-1 ring-border">
                  <Icon className="h-4 w-4" />
                </div>
                <div className="flex-1">
                  <div className="text-sm font-medium">{c.title}</div>
                  {c.detail && <div className="text-xs text-muted-foreground">{c.detail}</div>}
                  {c.from && (
                    <div className="text-mono mt-1 text-xs">
                      <span className="text-destructive line-through">{c.from}</span>{" → "}
                      <span className="text-success">{c.to}</span>
                    </div>
                  )}
                </div>
                <span className="text-xs text-muted-foreground">{c.when}</span>
              </div>
            );
          })}
        </Card>
      </div>
    </div>
  );
}
