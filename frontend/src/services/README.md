# Notification System

This directory contains the notification system implementation using shadcn's Sonner toast component.

## Overview

The notification system provides a general-purpose way to display notifications for:
- New incoming messages
- Missed messages when users come back online
- System notifications and alerts

## Files

### `notificationService.ts`
Core service class that handles all notification logic:
- `showMessageNotification()` - Shows notifications for new messages
- `showMissedMessagesNotification()` - Shows notifications for missed messages
- `showFakeNotification()` - Debug function for testing notifications

### `useNotifications.ts` (in hooks/)
React hook that provides a clean interface to the notification service:
- `showMessageNotification()` - Display a message notification
- `showMissedMessagesNotification()` - Display missed messages notification
- `showFakeNotification()` - Trigger a fake notification for testing
- `createMessageNotification()` - Helper to create notification data from chat and message

## Usage Examples

### Basic Message Notification
```typescript
import { useNotifications } from "@/hooks/useNotifications";

const { showMessageNotification, createMessageNotification } = useNotifications();

// When a new message arrives
const handleNewMessage = (chat: Chat, message: string, senderName?: string) => {
  const notification = createMessageNotification(chat, message, senderName);
  showMessageNotification(notification);
};
```

### Missed Messages Notification
```typescript
const { showMissedMessagesNotification } = useNotifications();

// When user comes back online
const handleUserOnline = (missedChats: Chat[]) => {
  const totalMissed = missedChats.reduce((sum, chat) => sum + chat.unreadCount, 0);
  showMissedMessagesNotification(totalMissed, missedChats);
};
```

### Testing Notifications
```typescript
const { showFakeNotification } = useNotifications();

// Trigger a random fake notification for testing
showFakeNotification();
```

## Notification Format

### Message Notifications
- **Title**: Chat name (person or group name)
- **Description**: 
  - For direct messages: Just the message text
  - For group messages: "Sender Name: message text"
- **Action**: "Open" button to navigate to the chat
- **Duration**: 5 seconds

### Missed Messages Notifications
- **Title**: "Missed Messages"
- **Description**: "You have X missed messages from: Chat1, Chat2, Chat3 and Y more"
- **Action**: "View All" button to show all missed messages
- **Duration**: 8 seconds

## Integration Points

The notification system is designed to integrate with:
1. **WebSocket connections** - Trigger notifications when new messages arrive
2. **Authentication system** - Show missed messages when users log in
3. **Chat components** - Display notifications for incoming messages
4. **Navigation system** - Handle "Open" button clicks to navigate to specific chats

## Future Enhancements

- Add notification preferences (sound, vibration, etc.)
- Implement notification history
- Add notification categories (messages, system, etc.)
- Support for notification actions (reply, mark as read, etc.)
- Integration with browser notification API for background notifications
