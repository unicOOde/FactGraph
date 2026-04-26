import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/apiClient";
import { PageHeader } from "@/components/layout/PageHeader";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { ConfidenceBadge } from "@/components/common/ConfidenceBadge";

export default function ReviewQueuePage() {
  const { data } = useQuery({ queryKey: ["conflicts"], queryFn: api.conflicts });
  return (
    <div className="flex h-full flex-col">
      <PageHeader title="Review Queue" description="Items routed to humans" />
      <div className="space-y-3 p-6">
        {data?.items.map((c) => (
          <Card key={c.id} className="flex items-center gap-4 p-4">
            <ConfidenceBadge level={c.severity} />
            <div className="flex-1">
              <div className="text-sm font-medium">{c.title}</div>
              <div className="text-xs text-muted-foreground">{c.why}</div>
            </div>
            <Button size="sm" variant="secondary">Open</Button>
          </Card>
        ))}
      </div>
    </div>
  );
}
