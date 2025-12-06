export interface Conversation {
  id: string;
  type: "dm" | "group";
  name: string;
  last_message?: string;
  last_sender_name?: string;
  unread_count: number;
  updated_at: string;
  messages: Message[];
  members?: Array<{
    id: string;
    username: string;
    email: string;
  }>;
  is_new?: boolean;
}

export interface Message {
  id: string;
  conversation_id: string;
  sender_id: string;
  sender_name: string;
  content: string;
  timestamp: string;
}

class ChatService {
  private ws: WebSocket | null = null;
  private userId: string | null = null;
  private messageHandlers: ((message: unknown) => void)[] = [];
  private reconnectAttempts = 0;
  private maxReconnectAttempts = 3;
  private reconnectTimeout: NodeJS.Timeout | null = null;
  private baseUrl = "/api";

  // --- WebSocket Connection ---
  async connect(userId: string): Promise<void> {
    return new Promise((resolve, reject) => {
      console.log("ChatService: Connecting WebSocket using baseUrl ", this.baseUrl);
      this.userId = userId;
      const wsProtocol = window.location.protocol === "https:" ? "wss" : "ws";
      const token = localStorage.getItem('token'); 
      const wsUrl = `${wsProtocol}://${window.location.host}${this.baseUrl}/ws/${userId}?token=${token}`;
      console.log("Connecting to WebSocket at:", wsUrl);
      this.ws = new WebSocket(wsUrl);

      this.ws.onopen = () => {
        console.log("ChatService: WebSocket connected");
        this.reconnectAttempts = 0;
        resolve();
      };

      this.ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          console.log("Received:", data);
          this.handleMessage(data);
        } catch (error) {
          console.error("ChatService: Error parsing message:", error);
        }
      };

      this.ws.onclose = () => {
        console.log("ChatService: WebSocket disconnected");
        this.handleReconnection();
      };

      this.ws.onerror = (error) => {
        console.error("ChatService: WebSocket error:", error);
        reject(error);
      };
    });
  }

  disconnect(): void {
    if (this.reconnectTimeout) {
      clearTimeout(this.reconnectTimeout);
      this.reconnectTimeout = null;
    }
    if (this.ws) {
      this.ws.close(1000, "User initiated disconnect");
      this.ws = null;
    }
    this.userId = null;
  }

  private handleReconnection(): void {
    if (this.reconnectAttempts < this.maxReconnectAttempts && this.userId) {
      this.reconnectAttempts++;
      const delay = Math.pow(2, this.reconnectAttempts) * 1000;
      this.reconnectTimeout = setTimeout(() => {
        this.connect(this.userId!);
      }, delay);
    }
  }

  // --- Message Handling ---
  private handleMessage(data: unknown): void {
    this.messageHandlers.forEach((handler) => {
      try {
        handler(data);
      } catch (error) {
        console.error("ChatService: Error in message handler:", error);
      }
    });
  }

  onMessage(handler: (message: unknown) => void): void {
    this.messageHandlers.push(handler);
  }

  clearMessageHandlers(): void {
    this.messageHandlers = [];
  }

  sendWebSocketMessage(message: unknown): void {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(message));
    }
  }

  // --- Authentication ---
  private async makeAuthenticatedRequest(url: string, options: RequestInit = {}): Promise<Response> {
    const token = localStorage.getItem('token');
    
    const response = await fetch(url, {
      ...options,
      headers: {
        ...options.headers,
        'Authorization': token ? `Bearer ${token}` : '',
        'Content-Type': 'application/json',
      },
    });

    if (response.status === 401) {
      localStorage.removeItem('token');
      window.location.href = '/login';
    }

    return response;
  }

  // --- REST API Methods ---
  async getUserConversations(userId: string): Promise<Conversation[]> {
    const response = await this.makeAuthenticatedRequest(`${this.baseUrl}/conversations/${userId}`);
    if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
    const data = await response.json();
    console.log("\n\ngetUserConversations response data:", data);
    return data.conversations;
  }

  async getConversationMessages(
    conversationId: string,
    userId: string
  ): Promise<Message[]> {
    const response = await this.makeAuthenticatedRequest(
      `${this.baseUrl}/conversations/${conversationId}/messages?user_id=${userId}`
    );
    if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
    const data = await response.json();
    console.log("\n\ngetConversationMessages response data:", data);
    return data.messages;
  }

  async createConversation(participantEmails: string[], groupName?: string): Promise<Conversation> {
    const requestBody: { participant_emails: string[]; group_name?: string } = { participant_emails: participantEmails };
    if (groupName) {
      requestBody.group_name = groupName;
    }
    
    const response = await this.makeAuthenticatedRequest(`${this.baseUrl}/conversations`, {
      method: "POST",
      body: JSON.stringify(requestBody),
    });
    if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
    const data = await response.json();
    data.conversation.messages = [];
    return data.conversation;
  }

  async sendMessage(conversationId: string, content: string): Promise<Message> {
    const response = await this.makeAuthenticatedRequest(`${this.baseUrl}/conversations/${conversationId}/messages`, {
      method: "POST",
      body: JSON.stringify({ sender_id: this.userId, content }),
    });
    if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
    const data = await response.json();
    console.log("sendMessage response data:", data);
    return data.message;
  }

  async getAllConversationsWithMessages(email: string): Promise<Conversation[]> {
    const response = await this.makeAuthenticatedRequest(`${this.baseUrl}/conversations/all?email=${email}`);
    if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
    const data = await response.json();
    return data.conversations;
  }

  async markConversationAsRead(conversationId: string, userId: string) {
    await this.makeAuthenticatedRequest(`${this.baseUrl}/conversations/${conversationId}/read`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ user_id: userId }),
    });
  }

  async getConversationInfo(conversationId: string, userId: string) {
    const response = await this.makeAuthenticatedRequest(`${this.baseUrl}/conversations/${conversationId}/info?user_id=${userId}`);
    if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
    return await response.json();
  }
  
}

export const chatService = new ChatService();