/** Server-Sent Events client for real-time dashboard updates. */

interface SSEEventListener {
  type: string;
  callback: (data: Record<string, unknown>) => void;
}

const listeners: SSEEventListener[] = [];
let eventSource: EventSource | null = null;

export function sseConnect(): () => void {
  const baseUrl = (typeof window !== "undefined" && process.env.NEXT_PUBLIC_API_URL)
    ? process.env.NEXT_PUBLIC_API_URL
    : "";

  const url = `${baseUrl}/api/events`;
  eventSource = new EventSource(url);

  eventSource.onopen = () => {
    console.log("SSE connected");
  };

  eventSource.onerror = (err) => {
    console.error("SSE error:", err);
  };

  eventSource.addEventListener("message", (event) => {
    try {
      const data = JSON.parse(event.data);
      for (const listener of listeners) {
        if (listener.type === data.type) {
          listener.callback(data);
        }
      }
    } catch (err) {
      console.error("Failed to parse SSE event:", err);
    }
  });

  // Cleanup function
  return () => {
    eventSource?.close();
    eventSource = null;
  };
}

export function addEventListener(type: string, callback: (data: Record<string, unknown>) => void): void {
  listeners.push({ type, callback });
}

export function removeEventListener(type: string, callback: (data: Record<string, unknown>) => void): void {
  const index = listeners.findIndex((l) => l.type === type && l.callback === callback);
  if (index !== -1) listeners.splice(index, 1);
}
