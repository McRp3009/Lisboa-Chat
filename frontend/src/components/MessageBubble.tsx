import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import type { Message } from "@/services/chatService";

interface MessageBubbleProps {
  userId: string | null;
  message: Message;
  showAvatar: boolean;
  isGroup: boolean;
}

export const MessageBubble = ({ userId, message, showAvatar, isGroup }: MessageBubbleProps) => {
  return (
    <div className={`flex gap-2 ${message.sender_id === userId ? 'flex-row-reverse' : ''}`}>
      {/* Avatar - only show for others' messages in groups and when needed */}
      {message.sender_id !== userId && isGroup && showAvatar && (
        <Avatar className="h-8 w-8 mt-1">
          <AvatarFallback className="text-xs bg-muted">
            {message.sender_name.charAt(0)}
          </AvatarFallback>
        </Avatar>
      )}
      
      {/* Spacer for alignment in groups when no avatar */}
      {message.sender_id !== userId && isGroup && !showAvatar && (
        <div className="w-8" />
      )}

      <div className={`flex flex-col max-w-xs ${message.sender_id === userId ? 'items-end' : 'items-start'}`}>
        {/* Sender name for group chats */}
        {message.sender_id !== userId && isGroup && showAvatar && (
          <span className="text-xs text-muted-foreground mb-1 px-1">
            {message.sender_name}
          </span>
        )}
        
        {/* Message bubble */}
        <div
          className={`message-bubble animate-in slide-in-from-bottom-2 duration-200 ${
            message.sender_id === userId 
              ? 'message-sent bg-gradient-to-r from-green-500 to-green-600 text-white' 
              : 'message-received bg-message-received text-message-received-foreground'
          }`}
        >
          <p className="text-sm">{message.content}</p>
        </div>
        
        {/* Timestamp */}
        <span className="text-xs text-muted-foreground mt-1 px-1">
          {/* {formatMessageTime(message.)} */}
        </span>
      </div>
    </div>
  );
};