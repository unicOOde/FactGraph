import { PageHeader } from "@/components/layout/PageHeader";
import { Card } from "@/components/ui/card";

export default function SettingsPage() {
  return (
    <div className="flex h-full flex-col">
      <PageHeader title="Settings" description="Workspace configuration" />
      <div className="p-6">
        <Card className="p-6 text-sm text-muted-foreground">Coming soon — workspace, sources, retention, model preferences.</Card>
      </div>
    </div>
  );
}
