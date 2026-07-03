import { get, del } from "@/lib/api-client";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/components/ui/alert-dialog";

interface Memory {
  id: number;
  category: string;
  content: string;
  metadata: Record<string, unknown>;
  created_at: string;
}

async function deleteMemory(id: number): Promise<void> {
  "use server";
  await del(`/api/memories/${id}`);
}

const categoryColors: Record<string, string> = {
  preference: "bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200",
  fact: "bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200",
  task: "bg-amber-100 text-amber-800 dark:bg-amber-900 dark:text-amber-200",
  context: "bg-purple-100 text-purple-800 dark:bg-purple-900 dark:text-purple-200",
};

export default async function MemoriesPage() {
  let memories: Memory[] = [];
  try {
    memories = await get<Memory[]>("/api/memories");
  } catch (err) {
    console.error("Failed to load memories:", err);
  }

  return (
    <div className="mx-auto max-w-4xl px-4 py-8">
      <div className="mb-8">
        <h1 className="text-2xl font-bold tracking-tight">Memories</h1>
        <p className="text-muted-foreground">Information your assistant has learned about you</p>
      </div>

      {memories.length === 0 ? (
        <div className="text-center py-12">
          <p className="text-muted-foreground">No memories yet. The assistant will save information during conversations.</p>
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {memories.map((mem) => (
            <Card key={mem.id}>
              <CardHeader className="pb-2">
                <div className="flex items-center justify-between">
                  <CardTitle className="text-sm font-medium">
                    {mem.content}
                  </CardTitle>
                  <AlertDialog>
                    <AlertDialogTrigger>
                      <button
                        type="button"
                        className="h-8 w-8 flex items-center justify-center rounded-md hover:bg-muted transition-colors"
                      >
                        🗑
                      </button>
                    </AlertDialogTrigger>
                    <AlertDialogContent>
                      <AlertDialogHeader>
                        <AlertDialogTitle>Delete memory</AlertDialogTitle>
                        <AlertDialogDescription>
                          Are you sure you want to delete this memory? This cannot be undone.
                        </AlertDialogDescription>
                      </AlertDialogHeader>
                      <AlertDialogFooter>
                        <AlertDialogCancel>Cancel</AlertDialogCancel>
                        <form action={deleteMemory.bind(null, mem.id)}>
                          <AlertDialogAction type="submit">Delete</AlertDialogAction>
                        </form>
                      </AlertDialogFooter>
                    </AlertDialogContent>
                  </AlertDialog>
                </div>
              </CardHeader>
              <CardContent>
                <div className="flex items-center gap-2 text-xs">
                  <span className={`rounded-full px-2 py-0.5 font-medium ${categoryColors[mem.category] || "bg-gray-100 text-gray-800"}`}>
                    {mem.category}
                  </span>
                  <span className="text-muted-foreground">
                    {new Date(mem.created_at).toLocaleDateString()}
                  </span>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
