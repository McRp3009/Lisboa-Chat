import { useState, useEffect } from "react";
import { Phone, Video, MoreVertical, Search } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { MessageBubble } from "@/components/MessageBubble";
import { MessageInput } from "@/components/MessageInput";
// import { type Chat, type Message } from "@/data/mockData";
import { handleFeatureNotSupported } from "@/lib/featureUtils";
import { chatService } from "@/services/chatService";
import type { Conversation, Message } from "@/services/chatService";
import { useAuth } from "@/contexts/AuthContext";

// Helper function to extract initials from a name
const getInitials = (name: string | null | undefined): string => {
  if (!name || typeof name !== 'string') return "?";
  const words = name.trim().split(/\s+/);
  if (words.length === 0) return "?";
  if (words.length === 1) return words[0][0].toUpperCase();
  return (words[0][0] + words[words.length - 1][0]).toUpperCase();
};

interface ChatAreaProps {
  chat: Conversation;
  onMessageSent: (chatId: string, msg: Message) => void;
}

export const ChatArea = ({ chat, onMessageSent }: ChatAreaProps) => {
  const [messages, setMessages] = useState<Message[]>(chat.messages ?? []);
  const { user } = useAuth();

  // Update messages when chat changes
  useEffect(() => {
    setMessages(chat.messages ?? []);
  }, [chat.id, chat.messages]);

  const handleSendMessage = async (content: string) => {
  try {
    const data = await chatService.sendMessage(chat.id, content);
    console.log("Message sent successfully:", data);
    setMessages(prev => [...prev, data]);
    onMessageSent(chat.id, data);
  } catch (error) {
    // Optionally handle error (e.g., show a toast)
    console.error("Failed to send message:", error);
  }
};

  return (
    <div className="flex flex-col h-full bg-chat-background">
      {/* Chat Header */}
      <div className="p-4 border-b border-border bg-sidebar-background">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="relative">
              <Avatar className="h-10 w-10">
                <AvatarFallback 
                  className={`text-white font-semibold ${
                    chat.type === "dm" 
                      ? "bg-green-500" 
                      : "bg-blue-500"
                  }`}
                >
                  {getInitials(chat.name)}
                </AvatarFallback>
              </Avatar>
              {/* {chat.isOnline && (
                <div className="absolute -bottom-1 -right-1 w-3 h-3 bg-green-500 border-2 border-sidebar-background rounded-full" />
              )} */}
            </div>
            <div>
              <h2 className="font-semibold">
                {chat.name || (() => {
                  // For new conversations without a name, show "New message to: {email}"
                  if (chat.members && chat.members.length > 0) {
                    const otherMembers = chat.members.filter(member => member.email !== user?.email);
                    if (otherMembers.length > 0) {
                      return `New message to: ${otherMembers[0].email}`;
                    }
                  }
                  return "New message";
                })()}
              </h2>
              {chat.type === "group" ? (
                <p className="text-sm text-muted-foreground">
                  {chat.members && chat.members.length > 0 ? (
                    chat.members.map(member => member.username).join(", ")
                  ) : (
                    "No members yet"
                  )}
                </p>
              ) : (
                <p className="text-sm text-muted-foreground">
                  {/* {chat.isOnline ? "Online" : "Last seen recently"} */}
                </p>
              )}
            </div>
          </div>
          
          <div className="flex items-center gap-2">
            <Button variant="ghost" size="icon" onClick={() => handleFeatureNotSupported("Search")}>
              <Search className="h-5 w-5" />
            </Button>
            <Button variant="ghost" size="icon" onClick={() => handleFeatureNotSupported("Voice call")}>
              <Phone className="h-5 w-5" />
            </Button>
            <Button variant="ghost" size="icon" onClick={() => handleFeatureNotSupported("Video call")}>
              <Video className="h-5 w-5" />
            </Button>
            <Button variant="ghost" size="icon" onClick={() => handleFeatureNotSupported("More options")}>
              <MoreVertical className="h-5 w-5" />
            </Button>
          </div>
        </div>
      </div>

      {/* Messages Area */}
      <div className="flex-1 overflow-y-auto custom-scrollbar p-4 space-y-4">
        {messages.map((message, index) => {
          const showAvatar = index === 0 || messages[index - 1].sender_id !== message.sender_id;
          return (
            <MessageBubble
              key={message.id}
              userId={user?.id ?? null}
              message={message}
              showAvatar={showAvatar}
              isGroup={chat.type === "group"}
            />
          );
        })}
      </div>
        
      {/* Message Input */}
      <MessageInput onSendMessage={handleSendMessage} />
    </div>
  );
};