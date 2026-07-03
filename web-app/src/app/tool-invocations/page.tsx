import { get } from "@/lib/api-client";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";

interface ToolInvocation {
  id: number;
  tool_name: string;
  input: Record<string, unknown>;
  output: Record<string, unknown>;
  created_at: string;
}

export default async function ToolInvocationsPage() {
  let invocations: ToolInvocation[] = [];
  try {
    invocations = await get<ToolInvocation[]>("/api/tool-invocations");
  } catch (err) {
    console.error("Failed to load tool invocations:", err);
  }

  return (
    <div className="mx-auto max-w-5xl px-4 py-8">
      <div className="mb-8">
        <h1 className="text-2xl font-bold tracking-tight">Tool Invocations</h1>
        <p className="text-muted-foreground">History of tools used by the assistant</p>
      </div>

      {invocations.length === 0 ? (
        <div className="text-center py-12">
          <p className="text-muted-foreground">No tool invocations yet.</p>
        </div>
      ) : (
        <div className="space-y-4">
          {invocations.map((inv) => (
            <Card key={inv.id}>
              <CardHeader className="pb-2">
                <div className="flex items-center justify-between">
                  <CardTitle className="text-sm font-medium flex items-center gap-2">
                    <span className="rounded-full bg-primary/10 text-primary px-2 py-0.5 text-xs font-medium">
                      {inv.tool_name}
                    </span>
                  </CardTitle>
                  <span className="text-xs text-muted-foreground">
                    {new Date(inv.created_at).toLocaleString()}
                  </span>
                </div>
              </CardHeader>
              <CardContent>
                <div className="grid gap-4 md:grid-cols-2">
                  <div>
                    <h3 className="text-xs font-medium text-muted-foreground mb-1">Input</h3>
                    <pre className="text-xs bg-muted p-2 rounded-md overflow-x-auto">
                      {JSON.stringify(inv.input, null, 2)}
                    </pre>
                  </div>
                  <div>
                    <h3 className="text-xs font-medium text-muted-foreground mb-1">Output</h3>
                    <pre className="text-xs bg-muted p-2 rounded-md overflow-x-auto">
                      {JSON.stringify(inv.output, null, 2)}
                    </pre>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
