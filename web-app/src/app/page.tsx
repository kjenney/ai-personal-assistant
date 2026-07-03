import StatusCard from "@/components/status-card";
import { get } from "@/lib/api-client";

interface StatusResponse {
  online: boolean;
  last_message_at: string | null;
  current_conversation_id: number | null;
}

export default async function DashboardPage() {
  // Fetch status from API server
  let status: StatusResponse | null = null;
  try {
    status = await get<StatusResponse>("/api/status");
  } catch {
    // If API is down, show offline status
  }

  // Fetch recent conversations
  let conversations: { id: number; title: string; last_message_at: string }[] = [];
  try {
    conversations = await get<{ id: number; title: string; last_message_at: string }[]>("/api/conversations");
  } catch {
    // If API is down, show empty list
  }

  return (
    <div className="mx-auto max-w-7xl px-4 py-8">
      <div className="mb-8">
        <h1 className="text-2xl font-bold tracking-tight">Dashboard</h1>
        <p className="text-muted-foreground">Overview of your AI assistant</p>
      </div>

      <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
        <StatusCard
          online={status?.online ?? false}
          lastMessageAt={status?.last_message_at ? new Date(status.last_message_at) : null}
          currentConversationId={status?.current_conversation_id ?? null}
        />
      </div>

      <div className="mt-8">
        <h2 className="text-xl font-semibold tracking-tight mb-4">Recent Conversations</h2>
        {conversations.length === 0 ? (
          <p className="text-muted-foreground">No conversations yet. Send a DM to your bot to start chatting.</p>
        ) : (
          <div className="space-y-2">
            {conversations.slice(0, 10).map((conv) => (
              <a
                key={conv.id}
                href={`/conversations/${conv.id}`}
                className="block rounded-lg border border-border p-3 hover:bg-muted transition-colors"
              >
                <div className="font-medium">{conv.title}</div>
                <div className="text-xs text-muted-foreground">
                  {new Date(conv.last_message_at).toLocaleString()}
                </div>
              </a>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
