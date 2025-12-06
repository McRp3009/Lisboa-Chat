import { useEffect, useState, useRef, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { ChatSidebar } from "@/components/ChatSidebar";
import { ChatArea } from "@/components/ChatArea";
import { NewChatDialog } from "@/components/NewChatDialog";
import { Button } from "@/components/ui/button";
import { UserInfoDebug } from "@/components/UserInfoDebug";
import { useAuth } from "@/contexts/AuthContext";
import { chatService, type Conversation, type Message } from "@/services/chatService";
import { useNotifications } from "@/hooks/useNotifications";

const Index = () => {
  const [chats, setChats] = useState<Conversation[]>();
  const [loadedChats, setLoadedChats] = useState<Set<string>>(new Set());
  const [selectedChat, setSelectedChat] = useState<Conversation | null>(null);
  const [isNewChatOpen, setIsNewChatOpen] = useState(false);
  const navigate = useNavigate();
  const { user, logout } = useAuth();
  const { showWebSocketMessageNotification, setOpenChatCallback } = useNotifications();

  // Ref to always have the latest selectedChat in message handler
  const selectedChatRef = useRef<Conversation | null>(null);
  useEffect(() => {
    selectedChatRef.current = selectedChat;
  }, [selectedChat]);

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  const handleNewChatDialogChange = (open: boolean, conversation?: Conversation | null) => {
    setIsNewChatOpen(open);
    if (conversation) {
      // Check if conversation already exists in chats
      const existingChat = chats?.find(c => c.id === conversation.id);
      
      if (existingChat) {
        // If conversation already exists, just select it
        setSelectedChat(existingChat);
        // Reset unread count
        setChats(prevChats => 
          prevChats ? prevChats.map(c => 
            c.id === conversation.id ? { ...c, unread_count: 0 } : c
          ) : prevChats
        );
      } else {
        // If it's a new conversation, add it to the list
        setChats(chats ? [conversation, ...chats] : [conversation]);
        setSelectedChat(conversation);
        conversation.unread_count = 0;
      }
    }
  };

  const handleMessageSent = async (chatId: string, msg: Message) => {
    setChats(prevChats => {
      if (!prevChats) return prevChats;
      
      // Find and update the chat, then move it to the top
      const updatedChats = prevChats.map(c =>
        c.id === chatId
          ? { 
              ...c, 
              messages: [...c.messages, msg],
              last_message: msg.content,
              last_sender_name: msg.sender_name,
              updated_at: msg.timestamp
            }
          : c
      );
      
      // Move the updated chat to the top
      const updatedChat = updatedChats.find(c => c.id === chatId);
      const otherChats = updatedChats.filter(c => c.id !== chatId);
      
      return updatedChat ? [updatedChat, ...otherChats] : updatedChats;
    });

    // If the conversation name is missing, fetch the proper conversation info
    const currentChat = chats?.find(c => c.id === chatId);
    console.log("Current chat before fetch:", currentChat);
    if (currentChat && (!currentChat.name || currentChat.name === "New message") && user) {
      try {
        console.log("Fetching conversation info for:", chatId);
        const conversationInfo = await chatService.getConversationInfo(chatId, user.id);
        console.log("Conversation info received:", conversationInfo);
        
        let updatedName = conversationInfo.conversation.name;
        
        // If no name and it's a DM, generate name from other participant
        if (!updatedName && conversationInfo.conversation.type === "dm" && conversationInfo.members) {
          const otherMember = conversationInfo.members.find((member: { id: string; username: string; email: string }) => member.id !== user.id);
          if (otherMember) {
            updatedName = otherMember.username;
            console.log("Generated DM name from username:", updatedName);
          }
        }
        
        if (updatedName) {
          console.log("Updating name to:", updatedName);
          
          // Update the chats array
          setChats(prevChats =>
            prevChats
              ? prevChats.map(c =>
                  c.id === chatId
                    ? { ...c, name: updatedName }
                    : c
                )
              : prevChats
          );
          
          // Also update the selected chat if it's the same conversation
          if (selectedChat && selectedChat.id === chatId) {
            setSelectedChat(prev => prev ? { ...prev, name: updatedName } : prev);
          }
        } else {
          console.log("No name found in conversation info and couldn't generate one");
        }
      } catch (error) {
        console.error("Failed to fetch conversation info:", error);
      }
    } else {
      console.log("Skipping fetch - conditions not met:", {
        hasCurrentChat: !!currentChat,
        hasName: !!currentChat?.name,
        nameValue: currentChat?.name,
        hasUser: !!user
      });
    }
  };

  const handleSelectChat = useCallback(async (chat: Conversation) => {
    if (!user) return;

    let updatedChat = chat;

    // Only fetch if not loaded yet
    if (!loadedChats.has(chat.id)) {
      const messages = await chatService.getConversationMessages(chat.id, user.id);
      updatedChat = { ...chat, messages: messages ?? [] };
      setLoadedChats(prev => new Set(prev).add(chat.id));
      // Update chats array with messages
      setChats(prev =>
        prev
          ? prev.map(c => c.id === chat.id ? updatedChat : c)
          : prev
      );
    } else {
      // Use the chat from the current chats state to ensure messages are up-to-date
      updatedChat = chats?.find(c => c.id === chat.id) ?? chat;
    }

    // Always reset unread_count and keep messages
    const chatWithUnreadReset = { ...updatedChat, unread_count: 0 };
    setSelectedChat(chatWithUnreadReset);

    // Update chats array with unread_count reset
    setChats(prev =>
      prev
        ? prev.map(c => c.id === chat.id ? chatWithUnreadReset : c)
        : prev
    );

    await chatService.markConversationAsRead(chat.id, user.id);
  }, [user, loadedChats, chats]);

  // Set up notification callback to open chats
  useEffect(() => {
    setOpenChatCallback((chatId: string) => {
      const chat = chats?.find(c => c.id === chatId);
      if (chat) {
        handleSelectChat(chat);
      }
    });
  }, [chats, setOpenChatCallback, handleSelectChat]);

  useEffect(() => {
    if (selectedChat && chats) {
      const updated = chats.find(c => c.id === selectedChat.id);
      if (updated && updated !== selectedChat) {
        setSelectedChat(updated);
        updated.unread_count = 0;
      }
    }
  }, [chats, selectedChat]);

  useEffect(() => {
    if (user) {
      chatService.getUserConversations(user.id).then(convs => {
        setChats(convs.map(conv => ({
          ...conv,
          messages: conv.messages ?? []
        })));
      });
    }
  }, [user]);

  useEffect(() => {
    // Clear any existing message handlers to prevent duplicates
    chatService.clearMessageHandlers();

    const handleIncomingMessage = (data: unknown) => {
      const messageData = data as { message: Message; conversation_type: "dm" | "group"; conversation_name?: string };
      const msg = messageData.message;
      const type = messageData.conversation_type;
      const name = messageData.conversation_name || msg.sender_name || "Unknown Contact";
      console.log("Received message via WebSocket: ", msg);

      // Check if the message is from the currently open chat
      const isCurrentChatOpen = selectedChatRef.current && selectedChatRef.current.id === msg.conversation_id;
      
      // Debug logging
      console.log("WebSocket message received:", {
        messageId: msg.id,
        senderId: msg.sender_id,
        currentUserId: user?.id,
        isFromCurrentUser: msg.sender_id === user?.id,
        isCurrentChatOpen,
        conversationId: msg.conversation_id
      });

      setChats(prevChats => {
        if (!prevChats) {
          setLoadedChats(prev => new Set(prev).add(msg.conversation_id));
          const newChat: Conversation = {
            id: msg.conversation_id,
            type: type,
            name: name,
            last_message: msg.content,
            last_sender_name: msg.sender_name,
            unread_count: 1,
            updated_at: msg.timestamp,
            messages: [msg]
          };

          // Show notification for new chat if not from current user
          if (!isCurrentChatOpen && user && msg.sender_id !== user.id) {
            console.log("Showing notification for new chat:", newChat.name);
            showWebSocketMessageNotification(msg, newChat);
          } else {
            console.log("Skipping notification for new chat:", {
              isCurrentChatOpen,
              hasUser: !!user,
              isFromCurrentUser: msg.sender_id === user?.id,
              senderId: msg.sender_id,
              currentUserId: user?.id
            });
          }

          return [newChat];
        }

        const chatExists = prevChats.some(chat => chat.id === msg.conversation_id);

        if (chatExists) {
          return prevChats.map(chat => {
            if (chat.id === msg.conversation_id) {
              const updatedChat: Conversation = {
                ...chat,
                messages: [...chat.messages, msg],
                unread_count: isCurrentChatOpen ? 0 : (chat.unread_count ?? 0) + 1,
                last_message: msg.content,
                last_sender_name: msg.sender_name,
                updated_at: msg.timestamp,
              };

              // Show notification if chat is not currently open and message is not from current user
              if (!isCurrentChatOpen && user && msg.sender_id !== user.id) {
                console.log("Showing notification for existing chat:", updatedChat.name);
                showWebSocketMessageNotification(msg, updatedChat);
              } else {
                console.log("Skipping notification for existing chat:", {
                  isCurrentChatOpen,
                  hasUser: !!user,
                  isFromCurrentUser: msg.sender_id === user?.id,
                  senderId: msg.sender_id,
                  currentUserId: user?.id,
                  chatName: updatedChat.name
                });
              }

              return updatedChat;
            }
            return chat;
          });
        } else {
          setLoadedChats(prev => new Set(prev).add(msg.conversation_id));
          const newChat: Conversation = {
            id: msg.conversation_id,
            type: type,
            name: name,
            last_message: msg.content,
            last_sender_name: msg.sender_name,
            unread_count: 1,
            updated_at: msg.timestamp,
            messages: [msg],
          };

          // Show notification for new chat if not from current user
          if (!isCurrentChatOpen && user && msg.sender_id !== user.id) {
            console.log("Showing notification for new chat (else block):", newChat.name);
            showWebSocketMessageNotification(msg, newChat);
          } else {
            console.log("Skipping notification for new chat (else block):", {
              isCurrentChatOpen,
              hasUser: !!user,
              isFromCurrentUser: msg.sender_id === user?.id,
              senderId: msg.sender_id,
              currentUserId: user?.id
            });
          }

          return [newChat, ...prevChats];
        }
      });

      if(isCurrentChatOpen && user) {
        chatService.markConversationAsRead(msg.conversation_id, user.id);
      }
    };

    chatService.onMessage(handleIncomingMessage);

    return () => {
      // Clean up message handlers when component unmounts or dependencies change
      chatService.clearMessageHandlers();
    };
  }, [user, showWebSocketMessageNotification]);

  useEffect(() => {
    console.log("Updated chats state: ", chats);
  }, [chats]);

  return (
    <div className="flex h-screen bg-background overflow-hidden relative">
      {/* Debug Login Button - Only show if not authenticated */}
      {!user && (
        <Button
          onClick={() => {
            console.log("Navigating to login");
            navigate("/login")
          }}
          className="fixed bottom-4 left-4 z-50 bg-primary hover:bg-primary-hover text-primary-foreground shadow-lg"
          size="sm"
        >
          🔐 Login
        </Button>
      )}
      
      {/* Logout Button - Only show if authenticated */}
      {user && (
        <Button
          onClick={handleLogout}
          className="fixed bottom-4 left-4 z-50 bg-destructive hover:bg-destructive/80 text-destructive-foreground shadow-lg"
          size="sm"
        >
          🚪 Logout ({user.name})
        </Button>
      )}
      
      {/* User Info Debug - Only show if authenticated */}
      {user && <UserInfoDebug />}
      
      <ChatSidebar 
        chats={chats || []}
        selectedChat={selectedChat}
        onSelectChat={handleSelectChat}
        onNewChat={() => setIsNewChatOpen(true)}
      />
      <div className="flex-1 flex flex-col">
        {selectedChat ? (
          <ChatArea chat={selectedChat} onMessageSent={handleMessageSent}/>
        ) : (
          <div className="flex-1 flex items-center justify-center bg-chat-background">
            <div className="text-center text-muted-foreground">
              <h2 className="text-2xl font-semibold mb-2">Welcome to Lisboa Chat</h2>
              <p>Select a conversation to start messaging</p>
            </div>
          </div>
        )}
      </div>
      
      {/* New Chat Dialog */}
      <NewChatDialog 
        open={isNewChatOpen}
        onOpenChange={handleNewChatDialogChange}
      />
    </div>
  );
};

export default Index;