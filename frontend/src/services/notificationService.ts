import { toast } from "sonner";
import type { Chat } from "@/data/mockData";
import type { Conversation, Message as ChatMessage } from "@/services/chatService";

export interface NotificationData {
  chatId: string;
  chatName: string;
  message: string;
  senderName?: string;
  isGroup: boolean;
  timestamp: Date;
}

// Callback type for opening chats
type OpenChatCallback = (chatId: string) => void;

export class NotificationService {
  private static openChatCallback: OpenChatCallback | null = null;

  /**
   * Set the callback function for opening chats
   */
  static setOpenChatCallback(callback: OpenChatCallback) {
    this.openChatCallback = callback;
  }

  /**
   * Show a notification for a new message
   */
  static showMessageNotification(notification: NotificationData) {
    const { chatId, chatName, message, senderName, isGroup } = notification;
    
    // Truncate message to one line with ellipsis if needed
    const truncatedMessage = message.length > 50 
      ? message.substring(0, 47) + "..." 
      : message;
    
    // Format the title and description
    const title = chatName;
    const description = isGroup && senderName 
      ? `${senderName}: ${truncatedMessage}`
      : truncatedMessage;

    toast(title, {
      description,
      action: {
        label: "Open",
        onClick: () => {
          if (this.openChatCallback) {
            this.openChatCallback(chatId);
          } else {
            console.warn("No open chat callback set");
          }
        },
      },
      duration: 5000, // 5 seconds
    });
  }

  /**
   * Show a notification for a new message from WebSocket
   */
  static showWebSocketMessageNotification(message: ChatMessage, conversation: Conversation) {
    const notification: NotificationData = {
      chatId: message.conversation_id,
      chatName: conversation.name,
      message: message.content,
      senderName: message.sender_name,
      isGroup: conversation.type === "group",
      timestamp: new Date(message.timestamp),
    };

    this.showMessageNotification(notification);
  }

  /**
   * Show a notification for missed messages during offline period
   */
  static showMissedMessagesNotification(missedCount: number, chats: Chat[]) {
    if (missedCount === 0) return;

    const chatNames = chats.slice(0, 3).map(chat => chat.name);
    const moreCount = chats.length - 3;
    
    let description = `You have ${missedCount} missed message${missedCount > 1 ? 's' : ''} from: ${chatNames.join(', ')}`;
    if (moreCount > 0) {
      description += ` and ${moreCount} more`;
    }

    toast("Missed Messages", {
      description,
      action: {
        label: "View All",
        onClick: () => {
          // TODO: Navigate to chat list or show missed messages
          console.log("Viewing missed messages");
        },
      },
      duration: 8000, // 8 seconds for missed messages
    });
  }

  /**
   * Show a fake notification for testing purposes
   */
  static showFakeNotification() {
    const fakeNotifications = [
      {
        chatName: "Alice Johnson",
        message: "Hey! How's your project coming along?",
        senderName: "Alice Johnson",
        isGroup: false,
      },
      {
        chatName: "Dev Team",
        message: "Great work everyone! The demo looks amazing.",
        senderName: "Sarah Chen",
        isGroup: true,
      },
      {
        chatName: "Bob Wilson",
        message: "Thanks for the help with the API!",
        senderName: "Bob Wilson",
        isGroup: false,
      },
      {
        chatName: "Emma Davis",
        message: "The new UI mockups are ready for review",
        senderName: "Emma Davis",
        isGroup: false,
      },
      {
        chatName: "Leon",
        message: "Perfect! Let's meet at 7pm at the restaurant in Baixa",
        senderName: "Leon",
        isGroup: false,
      },
    ];

    const randomNotification = fakeNotifications[Math.floor(Math.random() * fakeNotifications.length)];
    
    this.showMessageNotification({
      chatId: "fake-" + Date.now(),
      chatName: randomNotification.chatName,
      message: randomNotification.message,
      senderName: randomNotification.senderName,
      isGroup: randomNotification.isGroup,
      timestamp: new Date(),
    });
  }
}
