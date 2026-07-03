import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

interface StatusCardProps {
  online: boolean;
  lastMessageAt: Date | null;
  currentConversationId: number | null;
}

export default function StatusCard({ online, lastMessageAt, currentConversationId }: StatusCardProps) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Bot Status</CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="flex items-center gap-2">
          <div className={`h-2.5 w-2.5 rounded-full ${online ? "bg-green-500" : "bg-red-500"}`} />
          <span className="text-sm font-medium">{online ? "Online" : "Offline"}</span>
        </div>
        {lastMessageAt && (
          <div className="text-sm text-muted-foreground">
            Last message: {new Date(lastMessageAt).toLocaleString()}
          </div>
        )}
        {currentConversationId && (
          <div className="text-sm text-muted-foreground">
            Current conversation: #{currentConversationId}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
