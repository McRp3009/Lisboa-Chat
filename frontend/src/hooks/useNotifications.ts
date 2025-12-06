import { useCallback } from "react";
import { NotificationService } from "@/services/notificationService";
import type { NotificationData } from "@/services/notificationService";
import type { Chat } from "@/data/mockData";
import type { Conversation, Message } from "@/services/chatService";

export const useNotifications = () => {
  /**
   * Show a notification for a new message
   */
  const showMessageNotification = useCallback((notification: NotificationData) => {
    NotificationService.showMessageNotification(notification);
  }, []);

  /**
   * Show a notification for missed messages during offline period
   */
  const showMissedMessagesNotification = useCallback((missedCount: number, chats: Chat[]) => {
    NotificationService.showMissedMessagesNotification(missedCount, chats);
  }, []);

  /**
   * Show a fake notification for testing purposes
   */
  const showFakeNotification = useCallback(() => {
    NotificationService.showFakeNotification();
  }, []);

  /**
   * Create a notification from a chat and message
   */
  const createMessageNotification = useCallback((chat: Chat, message: string, senderName?: string): NotificationData => {
    return {
      chatId: chat.id,
      chatName: chat.name,
      message,
      senderName,
      isGroup: chat.isGroup,
      timestamp: new Date(),
    };
  }, []);

  /**
   * Show a notification for a WebSocket message
   */
  const showWebSocketMessageNotification = useCallback((message: Message, conversation: Conversation) => {
    NotificationService.showWebSocketMessageNotification(message, conversation);
  }, []);

  /**
   * Set the callback for opening chats from notifications
   */
  const setOpenChatCallback = useCallback((callback: (chatId: string) => void) => {
    NotificationService.setOpenChatCallback(callback);
  }, []);

  return {
    showMessageNotification,
    showMissedMessagesNotification,
    showFakeNotification,
    createMessageNotification,
    showWebSocketMessageNotification,
    setOpenChatCallback,
  };
};
