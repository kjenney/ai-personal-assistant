import { get } from "@/lib/api-client";

interface Message {
  id: number;
  role: string;
  content: string;
  created_at: string;
}

interface ConversationDetail {
  id: number;
  title: string | null;
  messages: Message[];
}

export default async function ConversationDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;

  let conversation: ConversationDetail | null = null;
  try {
    conversation = await get<ConversationDetail>(`/api/conversations/${id}`);
  } catch (err) {
    console.error("Failed to load conversation:", err);
  }

  if (!conversation) {
    return (
      <div className="mx-auto max-w-4xl px-4 py-8">
        <p className="text-muted-foreground">Conversation not found.</p>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-4xl px-4 py-8">
      <div className="mb-6">
        <a href="/conversations" className="text-sm text-muted-foreground hover:text-foreground">
          ← Back to conversations
        </a>
        <h1 className="text-2xl font-bold tracking-tight mt-2">{conversation.title || `Chat #${conversation.id}`}</h1>
      </div>

      <div className="space-y-6">
        {conversation.messages.map((msg) => (
          <div
            key={msg.id}
            className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}
          >
            <div
              className={`max-w-[80%] rounded-lg px-4 py-3 ${
                msg.role === "user"
                  ? "bg-primary text-primary-foreground"
                  : msg.role === "assistant"
                    ? "bg-muted text-muted-foreground"
                    : "bg-muted text-muted-foreground"
              }`}
            >
              <div className="text-sm font-medium mb-1">
                {msg.role === "user"
                  ? "You"
                  : msg.role === "assistant"
                    ? "Assistant"
                    : msg.role}
              </div>
              <div className="text-sm whitespace-pre-wrap break-words">
                {msg.content}
              </div>
              <div className={`text-xs mt-2 ${msg.role === "user" ? "text-primary-foreground/60" : "text-muted-foreground"}`}>
                {new Date(msg.created_at).toLocaleString()}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
