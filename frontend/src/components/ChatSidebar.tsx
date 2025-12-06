import { Search, MessageSquare, SquarePen } from "lucide-react";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import { formatMessageTime } from "@/lib/dateUtils";
import { handleFeatureNotSupported } from "@/lib/featureUtils";
import type { Conversation } from "@/services/chatService";
import { useAuth } from "@/contexts/AuthContext";

// Helper function to extract initials from a name
// eslint-disable-next-line @typescript-eslint/no-explicit-any
const getInitials = (chat: Conversation, user: any): string => {
  let name: string | null | undefined = null;

  if (chat.type === "dm" && chat.members) {
    // Find the member who is not the current user
    const otherMember = chat.members.find(member => member.email !== user?.email);
    name = otherMember?.username;
  }

  // Fallback to chat name if not found
  if (!name) {
    name = chat.name;
  }

  if (!name || typeof name !== 'string') return "?";
  const words = name.trim().split(/\s+/);
  if (words.length === 0) return "?";
  if (words.length === 1) return words[0][0].toUpperCase();
  return (words[0][0] + words[words.length - 1][0]).toUpperCase();
};

interface ChatSidebarProps {
  chats: Conversation[];
  selectedChat: Conversation | null;
  onSelectChat: (chat: Conversation) => void;
  onNewChat: () => void;
}

export const ChatSidebar = ({ chats, selectedChat, onSelectChat, onNewChat }: ChatSidebarProps) => {

  const { user } = useAuth();

  return (
    <div className="w-80 bg-sidebar-background border-r border-border flex flex-col">
      {/* Header */}
      <div className="p-4 border-b border-border">
        <div className="flex items-center justify-between mb-4">
          <h1 className="text-xl font-semibold flex items-center gap-2">
            <MessageSquare className="h-6 w-6 text-primary" />
            Lisboa Chat
          </h1>
          <Button 
            variant="ghost" 
            size="icon"
            onClick={onNewChat}
            title="Start new conversation"
          >
            <SquarePen className="h-5 w-5" />
          </Button>
        </div>
        
        {/* Search */}
        <div className="relative">
          <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-muted-foreground h-4 w-4" />
          <Input 
            placeholder="Search conversations..." 
            className="pl-10 bg-message-background border-border"
            onClick={() => handleFeatureNotSupported("Search")}
            readOnly
          />
        </div>
      </div>


      {/* Chat List */}
      <div className="flex-1 overflow-y-auto custom-scrollbar">
        {chats.map((chat) => (
          <div
            key={chat.id}
            onClick={() => onSelectChat(chat)}
            className={`p-4 border-b border-border chat-hover transition-colors ${
              selectedChat?.id === chat.id ? 'bg-message-background' : ''
            }`}
          >
            <div className="flex items-start gap-3">
              <div className="relative">
                <Avatar className="h-12 w-12">
                  <AvatarFallback 
                    className={`text-lg text-white font-semibold ${
                      chat.type === "dm"  
                        ? "bg-green-500" 
                        : "bg-blue-500"
                    }`}
                  >
                    {getInitials(chat, user)}
                  </AvatarFallback>
                </Avatar>
                {/* {chat.isOnline && (
                  <div className="absolute -bottom-1 -right-1 w-4 h-4 bg-green-500 border-2 border-sidebar-background rounded-full" />
                )} */}
              </div>
              
              <div className="flex-1 min-w-0">
                <div className="flex items-center justify-between mb-1">
                  <h3 className="font-semibold text-sm truncate">
                    {chat.name || (() => {
                      // For new conversations without a name, show "New message to: {email}"
                      if (chat.members && chat.members.length > 0) {
                        const otherMembers = chat.members.filter(member => member.email !== user?.email);
                        if (otherMembers.length > 0) {
                          return otherMembers.map(member => member.username).join(", ");
                        } else {
                          console.log("No other members found.");
                        }
                      } else {
                        console.log("Chat members:", chat.members);
                      }
                      return "New message";
                    })()}
                  </h3>
                  <span className="text-xs text-muted-foreground ml-2 flex-shrink-0">
                    {chat.updated_at ? formatMessageTime(new Date(chat.updated_at)) : ""}
                  </span>
                </div>
                
                <div className="flex items-center justify-between">
                  <p className="text-sm text-muted-foreground truncate flex-1">
                    {chat.last_message ? (
                      chat.last_sender_name ? (
                        <span>
                          <span className="font-medium">{chat.last_sender_name}: </span>
                          {chat.last_message}
                        </span>
                      ) : (
                        chat.last_message
                      )
                    ) : (
                      "No messages yet"
                    )}
                  </p>
                  {chat.unread_count > 0 && (
                    <Badge 
                      variant="default" 
                      className="ml-2 bg-primary text-primary-foreground min-w-[20px] h-5 text-xs rounded-full flex items-center justify-center flex-shrink-0"
                    >
                      {chat.unread_count}
                    </Badge>
                  )}
                </div>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};