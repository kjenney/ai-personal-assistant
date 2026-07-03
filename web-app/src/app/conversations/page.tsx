import { get } from "@/lib/api-client";

interface Conversation {
  id: number;
  title: string | null;
  last_message_at: string;
}

export default async function ConversationsPage() {
  let conversations: Conversation[] = [];
  try {
    conversations = await get<Conversation[]>("/api/conversations");
  } catch (err) {
    console.error("Failed to load conversations:", err);
  }

  return (
    <div className="mx-auto max-w-4xl px-4 py-8">
      <div className="mb-8">
        <h1 className="text-2xl font-bold tracking-tight">Conversations</h1>
        <p className="text-muted-foreground">Chat history with your assistant</p>
      </div>

      {conversations.length === 0 ? (
        <div className="text-center py-12">
          <p className="text-muted-foreground">No conversations yet. Send a DM to your bot to start chatting.</p>
        </div>
      ) : (
        <div className="space-y-2">
          {conversations.map((conv) => (
            <a
              key={conv.id}
              href={`/conversations/${conv.id}`}
              className="block rounded-lg border border-border p-4 hover:bg-muted transition-colors"
            >
              <div className="font-medium">{conv.title || `Chat #${conv.id}`}</div>
              <div className="text-sm text-muted-foreground">
                {new Date(conv.last_message_at).toLocaleString()}
              </div>
            </a>
          ))}
        </div>
      )}
    </div>
  );
}
