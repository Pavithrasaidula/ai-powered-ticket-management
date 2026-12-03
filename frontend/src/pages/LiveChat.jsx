import { useState } from "react";
import {
  Search,
  Send,
  Paperclip,
  MoreVertical,
  MessageCircle,
  User,
} from "lucide-react";
import "../LiveChat.css";

const initialChats = [
  {
    id: 1,
    name: "John Smith",
    email: "john@example.com",
    status: "Online",
    lastMessage: "I need help with my order",
    time: "10:30 AM",
    messages: [
      {
        sender: "customer",
        text: "Hello, I need help with my order.",
        time: "10:28 AM",
      },
      {
        sender: "agent",
        text: "Sure! I'd be happy to help you.",
        time: "10:29 AM",
      },
      {
        sender: "customer",
        text: "I haven't received my order yet.",
        time: "10:30 AM",
      },
    ],
  },
  {
    id: 2,
    name: "Sarah Johnson",
    email: "sarah@example.com",
    status: "Offline",
    lastMessage: "Thank you for your support",
    time: "09:45 AM",
    messages: [
      {
        sender: "customer",
        text: "Thank you for your support!",
        time: "09:45 AM",
      },
    ],
  },
  {
    id: 3,
    name: "Michael Brown",
    email: "michael@example.com",
    status: "Online",
    lastMessage: "Can you check my ticket?",
    time: "Yesterday",
    messages: [
      {
        sender: "customer",
        text: "Can you check my ticket?",
        time: "Yesterday",
      },
    ],
  },
];

function LiveChat() {
  const [chats, setChats] = useState(initialChats);
  const [selectedChat, setSelectedChat] = useState(initialChats[0]);
  const [message, setMessage] = useState("");
  const [search, setSearch] = useState("");

  const sendMessage = () => {
    if (!message.trim() || !selectedChat) return;

    const newMessage = {
      sender: "agent",
      text: message.trim(),
      time: new Date().toLocaleTimeString([], {
        hour: "2-digit",
        minute: "2-digit",
      }),
    };

    const updatedChats = chats.map((chat) =>
      chat.id === selectedChat.id
        ? {
            ...chat,
            lastMessage: newMessage.text,
            messages: [...chat.messages, newMessage],
          }
        : chat
    );

    setChats(updatedChats);
    setSelectedChat(
      updatedChats.find((chat) => chat.id === selectedChat.id)
    );
    setMessage("");
  };

  const filteredChats = chats.filter(
    (chat) =>
      chat.name.toLowerCase().includes(search.toLowerCase()) ||
      chat.email.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="livechat-page">
      <header className="livechat-header">
        <div>
          <h1>Live Chat</h1>
          <p>Communicate with your customers in real time</p>
        </div>
        <span className="livechat-status">
          <span></span> Chat Support
        </span>
      </header>

      <div className="livechat-container">
        <aside className="livechat-sidebar">
          <div className="livechat-sidebar-title">
            <h2>Conversations</h2>
            <span>{chats.length}</span>
          </div>

          <div className="livechat-search">
            <Search size={17} />
            <input
              placeholder="Search conversations..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>

          <div className="livechat-list">
            {filteredChats.map((chat) => (
              <button
                key={chat.id}
                className={`livechat-item ${
                  selectedChat?.id === chat.id ? "active" : ""
                }`}
                onClick={() => setSelectedChat(chat)}
              >
                <div className="livechat-avatar">
                  {chat.name.charAt(0)}
                </div>

                <div className="livechat-item-info">
                  <div className="livechat-item-top">
                    <strong>{chat.name}</strong>
                    <small>{chat.time}</small>
                  </div>
                  <p>{chat.lastMessage}</p>
                  <span
                    className={`chat-user-status ${
                      chat.status === "Online" ? "online" : ""
                    }`}
                  >
                    {chat.status}
                  </span>
                </div>
              </button>
            ))}
          </div>
        </aside>

        <main className="livechat-main">
          {selectedChat ? (
            <>
              <div className="livechat-chat-header">
                <div className="livechat-avatar">
                  {selectedChat.name.charAt(0)}
                </div>
                <div>
                  <h3>{selectedChat.name}</h3>
                  <p>{selectedChat.status}</p>
                </div>
                <button className="livechat-more">
                  <MoreVertical size={20} />
                </button>
              </div>

              <div className="livechat-messages">
                <div className="chat-date">Today</div>

                {selectedChat.messages.map((msg, index) => (
                  <div
                    key={index}
                    className={`chat-message ${
                      msg.sender === "agent" ? "sent" : "received"
                    }`}
                  >
                    <div className="chat-message-content">
                      <p>{msg.text}</p>
                      <small>{msg.time}</small>
                    </div>
                  </div>
                ))}
              </div>

              <div className="livechat-input-area">
                <button className="chat-attachment">
                  <Paperclip size={20} />
                </button>
                <input
                  placeholder="Type your message..."
                  value={message}
                  onChange={(e) => setMessage(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter") sendMessage();
                  }}
                />
                <button
                  className="chat-send"
                  onClick={sendMessage}
                  disabled={!message.trim()}
                >
                  <Send size={18} />
                </button>
              </div>
            </>
          ) : (
            <div className="livechat-empty">
              <MessageCircle size={40} />
              <h3>Select a conversation</h3>
              <p>Choose a customer to view messages.</p>
            </div>
          )}
        </main>
      </div>
    </div>
  );
}

export default LiveChat;