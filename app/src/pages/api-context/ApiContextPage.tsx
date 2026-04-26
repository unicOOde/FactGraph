import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/apiClient";
import { PageHeader } from "@/components/layout/PageHeader";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/tabs";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Copy, Check } from "lucide-react";

export default function ApiContextPage() {
  const { data } = useQuery({ queryKey: ["api-context"], queryFn: api.apiContext });
  const [fetched, setFetched] = useState(false);
  const [copied, setCopied] = useState(false);
  const json = JSON.stringify(data, null, 2);
  const md = data ? toMarkdown(data) : "";

  const copy = (text: string) => {
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 1200);
  };

  return (
    <div className="flex h-full flex-col">
      <PageHeader title="API Context" description="AI-ready context for agents" />
      <div className="space-y-4 p-6">
        <Card className="p-4">
          <div className="flex flex-wrap items-end gap-3">
            <div className="min-w-[260px] flex-1">
              <label className="mb-1 block text-xs text-muted-foreground">Entity</label>
              <Select defaultValue="customer.acme-corp">
                <SelectTrigger><SelectValue /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="customer.acme-corp">ACME Corp (customer.acme-corp)</SelectItem>
                  <SelectItem value="customer.globex">Globex (customer.globex)</SelectItem>
                  <SelectItem value="product.analytics-suite">Analytics Suite (product.analytics-suite)</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <Button onClick={() => setFetched(true)}>Get Context</Button>
          </div>
        </Card>

        {fetched && data && (
          <Card className="p-0">
            <Tabs defaultValue="json">
              <div className="flex items-center justify-between border-b border-border px-4">
                <TabsList className="h-10 bg-transparent p-0">
                  <TabsTrigger value="json" className="data-[state=active]:bg-secondary">JSON</TabsTrigger>
                  <TabsTrigger value="md" className="data-[state=active]:bg-secondary">Markdown</TabsTrigger>
                </TabsList>
                <Button size="sm" variant="ghost" onClick={() => copy(json)} className="gap-1.5">
                  {copied ? <Check className="h-3.5 w-3.5 text-success" /> : <Copy className="h-3.5 w-3.5" />}
                  Copy
                </Button>
              </div>
              <TabsContent value="json" className="m-0">
                <pre className="text-mono max-h-[60vh] overflow-auto p-4 text-xs leading-relaxed scrollbar-thin">{json}</pre>
              </TabsContent>
              <TabsContent value="md" className="m-0">
                <pre className="text-mono max-h-[60vh] overflow-auto p-4 text-xs leading-relaxed text-foreground/90 scrollbar-thin">{md}</pre>
              </TabsContent>
            </Tabs>
          </Card>
        )}
      </div>
    </div>
  );
}

function toMarkdown(d: any): string {
  const facts = (d.key_facts ?? []).map((f: any) => `- **${f.claim}** _(confidence ${f.confidence})_`).join("\n");
  return `# ${d.entity?.name}\n\n_${d.entity?.type}_ · ${d.entity?.id}\n\n## Summary\n${d.summary}\n\n## Key Facts\n${facts}\n\n## Active Conflicts\n${d.active_conflicts}\n\n## Related\n${(d.related_entities ?? []).join(", ")}\n`;
}
