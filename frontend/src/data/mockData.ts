export interface Message {
  id: string;
  content: string;
  timestamp: Date;
  senderId: string;
  senderName: string;
  isOwn: boolean;
}

export interface Chat {
  id: string;
  name: string;
  avatar: string;
  isGroup: boolean;
  lastMessage: string;
  lastMessageTime: Date;
  unreadCount: number;
  isOnline: boolean;
  messages: Message[];
}

export const mockChats: Chat[] = [
  {
    id: "1",
    name: "Alice Johnson",
    avatar: "👩‍💼",
    isGroup: false,
    lastMessage: "Hey! How's your project coming along?",
    lastMessageTime: new Date(Date.now() - 5 * 60000), // 5 minutes ago
    unreadCount: 2,
    isOnline: true,
    messages: [
      {
        id: "1-1",
        content: "Hi there! 👋",
        timestamp: new Date(Date.now() - 2 * 60 * 60000),
        senderId: "alice",
        senderName: "Alice Johnson",
        isOwn: false,
      },
      {
        id: "1-2",
        content: "Hello Alice! Good to hear from you.",
        timestamp: new Date(Date.now() - 2 * 60 * 60000 + 30000),
        senderId: "me",
        senderName: "You",
        isOwn: true,
      },
      {
        id: "1-3",
        content: "How's everything going with the new messaging app?",
        timestamp: new Date(Date.now() - 30 * 60000),
        senderId: "alice",
        senderName: "Alice Johnson",
        isOwn: false,
      },
      {
        id: "1-4",
        content: "Hey! How's your project coming along?",
        timestamp: new Date(Date.now() - 5 * 60000),
        senderId: "alice",
        senderName: "Alice Johnson",
        isOwn: false,
      },
    ],
  },
  {
    id: "2",
    name: "Dev Team",
    avatar: "👥",
    isGroup: true,
    lastMessage: "Great work everyone! The demo looks amazing.",
    lastMessageTime: new Date(Date.now() - 15 * 60000),
    unreadCount: 0,
    isOnline: false,
    messages: [
      {
        id: "2-1",
        content: "Morning everyone! Ready for today's standup?",
        timestamp: new Date(Date.now() - 3 * 60 * 60000),
        senderId: "sarah",
        senderName: "Sarah Chen",
        isOwn: false,
      },
      {
        id: "2-2",
        content: "Yes! I've finished the authentication flow.",
        timestamp: new Date(Date.now() - 3 * 60 * 60000 + 60000),
        senderId: "me",
        senderName: "You",
        isOwn: true,
      },
      {
        id: "2-3",
        content: "Awesome! I'll test it after lunch.",
        timestamp: new Date(Date.now() - 2 * 60 * 60000),
        senderId: "mike",
        senderName: "Mike Torres",
        isOwn: false,
      },
      {
        id: "2-4",
        content: "Great work everyone! The demo looks amazing.",
        timestamp: new Date(Date.now() - 15 * 60000),
        senderId: "sarah",
        senderName: "Sarah Chen",
        isOwn: false,
      },
    ],
  },
  {
    id: "3",
    name: "Bob Wilson",
    avatar: "👨‍💻",
    isGroup: false,
    lastMessage: "Thanks for the help with the API!",
    lastMessageTime: new Date(Date.now() - 2 * 60 * 60000),
    unreadCount: 0,
    isOnline: false,
    messages: [
      {
        id: "3-1",
        content: "Could you help me with the WebSocket connection?",
        timestamp: new Date(Date.now() - 4 * 60 * 60000),
        senderId: "bob",
        senderName: "Bob Wilson",
        isOwn: false,
      },
      {
        id: "3-2",
        content: "Sure! Are you having issues with the real-time updates?",
        timestamp: new Date(Date.now() - 3 * 60 * 60000),
        senderId: "me",
        senderName: "You",
        isOwn: true,
      },
      {
        id: "3-3",
        content: "Yes, messages aren't showing up immediately.",
        timestamp: new Date(Date.now() - 3 * 60 * 60000 + 30000),
        senderId: "bob",
        senderName: "Bob Wilson",
        isOwn: false,
      },
      {
        id: "3-4",
        content: "Thanks for the help with the API!",
        timestamp: new Date(Date.now() - 2 * 60 * 60000),
        senderId: "bob",
        senderName: "Bob Wilson",
        isOwn: false,
      },
    ],
  },
  {
    id: "4",
    name: "Emma Davis",
    avatar: "👩‍🎨",
    isGroup: false,
    lastMessage: "The new UI mockups are ready for review",
    lastMessageTime: new Date(Date.now() - 6 * 60 * 60000),
    unreadCount: 1,
    isOnline: true,
    messages: [
      {
        id: "4-1",
        content: "Working on the new design concepts",
        timestamp: new Date(Date.now() - 8 * 60 * 60000),
        senderId: "emma",
        senderName: "Emma Davis",
        isOwn: false,
      },
      {
        id: "4-2",
        content: "Can't wait to see them!",
        timestamp: new Date(Date.now() - 7 * 60 * 60000),
        senderId: "me",
        senderName: "You",
        isOwn: true,
      },
      {
        id: "4-3",
        content: "The new UI mockups are ready for review",
        timestamp: new Date(Date.now() - 6 * 60 * 60000),
        senderId: "emma",
        senderName: "Emma Davis",
        isOwn: false,
      },
    ],
  },
  {
    id: "5",
    name: "Leon",
    avatar: "👨🏻‍🚀",
    isGroup: false,
    lastMessage: "Perfect! Let's meet at 7pm at the restaurant in Baixa",
    lastMessageTime: new Date(Date.now() - 10 * 60000),
    unreadCount: 0,
    isOnline: true,
    messages: [
      {
        id: "5-1",
        content: "Hey! What are you up to tonight?",
        timestamp: new Date(Date.now() - 30 * 60000),
        senderId: "leon",
        senderName: "Leon",
        isOwn: false,
      },
      {
        id: "5-2",
        content: "I'm not sure yet, but I'd be down to go out! I just need to grab something to eat first.",
        timestamp: new Date(Date.now() - 25 * 60000),
        senderId: "me",
        senderName: "You",
        isOwn: true,
      },
      {
        id: "5-3",
        content: "Perfect! How about we go grab something at a restaurant in Baixa and then head to the Kayo festival at Palmela Castle?",
        timestamp: new Date(Date.now() - 20 * 60000),
        senderId: "leon",
        senderName: "Leon",
        isOwn: false,
      },
      {
        id: "5-4",
        content: "That sounds like a great plan! I'm in!",
        timestamp: new Date(Date.now() - 15 * 60000),
        senderId: "me",
        senderName: "You",
        isOwn: true,
      },
      {
        id: "5-5",
        content: "Perfect! Let's meet at 7pm at the restaurant in Baixa",
        timestamp: new Date(Date.now() - 10 * 60000),
        senderId: "leon",
        senderName: "Leon",
        isOwn: false,
      },
    ],
  },
];