
import { useState } from "react";
import {
  ArrowLeft,
  Paperclip,
  Send,
  User,
  Clock,
  Tag,
  AlertCircle,
  MessageSquare,
} from "lucide-react";
import "../TicketDetails.css";

function TicketDetails({ onBack, ticket }) {
  const [reply, setReply] = useState("");
  const [messages, setMessages] = useState([
    {
      id: 1,
      sender: "Sarah Johnson",
      role: "Customer",
      time: "Today, 10:30 AM",
      text: "Hi, I am unable to access my account. It keeps showing an error when I try to log in.",
      type: "customer",
    },
    {
      id: 2,
      sender: "Support Agent",
      role: "Support Team",
      time: "Today, 10:45 AM",
      text: "Hello Sarah! Thanks for reaching out. We are checking this issue and will help you shortly.",
      type: "agent",
    },
  ]);

  const subject = ticket?.subject || "Unable to access my account";
  const customer = ticket?.customer || "Sarah Johnson";
  const status = ticket?.status || "Open";
  const priority = ticket?.priority || "High";
  const ticketId = ticket?.id || "#TK-1001";

  const handleSend = (e) => {
    e.preventDefault();

    if (!reply.trim()) return;

    setMessages((prev) => [
      ...prev,
      {
        id: Date.now(),
        sender: "You",
        role: "Support Agent",
        time: "Just now",
        text: reply.trim(),
        type: "agent",
      },
    ]);

    setReply("");
  };

  return (
    <div className="ticket-details-page">
      <div className="ticket-details-header">
        <button className="ticket-back-btn" onClick={onBack}>
          <ArrowLeft size={18} />
          Back to Tickets
        </button>

        <span className="ticket-reference">{ticketId}</span>
      </div>

      <div className="ticket-details-title">
        <div>
          <p className="ticket-details-label">TICKET DETAILS</p>
          <h1>{subject}</h1>
          <p className="ticket-created-text">
            Created today by {customer}
          </p>
        </div>

        <button className="ticket-details-action">
          <Tag size={16} />
          Assign Ticket
        </button>
      </div>

      <div className="ticket-details-layout">
        <main className="ticket-conversation">
          <div className="conversation-heading">
            <div>
              <MessageSquare size={19} />
              <h2>Conversation</h2>
            </div>
            <span>{messages.length} messages</span>
          </div>

          <div className="conversation-messages">
            {messages.map((message) => (
              <div
                className={`conversation-message ${message.type}`}
                key={message.id}
              >
                <div className="message-avatar">
                  <User size={18} />
                </div>

                <div className="message-content">
                  <div className="message-author">
                    <strong>{message.sender}</strong>
                    <span>{message.role}</span>
                    <time>{message.time}</time>
                  </div>

                  <p>{message.text}</p>
                </div>
              </div>
            ))}
          </div>

          <form className="ticket-reply-form" onSubmit={handleSend}>
            <textarea
              placeholder="Write your reply..."
              value={reply}
              onChange={(e) => setReply(e.target.value)}
              rows={4}
            />

            <div className="reply-actions">
              <button
                type="button"
                className="reply-attach-btn"
                onClick={() => alert("Attachment upload will be added later.")}
              >
                <Paperclip size={17} />
                Attach file
              </button>

              <button type="submit" className="reply-send-btn">
                <Send size={16} />
                Send Reply
              </button>
            </div>
          </form>
        </main>

        <aside className="ticket-info-panel">
          <h2>Ticket Information</h2>

          <div className="ticket-info-item">
            <span>Status</span>
            <strong className="ticket-status-value">
              <span className="ticket-status-dot" />
              {status}
            </strong>
          </div>

          <div className="ticket-info-item">
            <span>Priority</span>
            <strong className="ticket-priority-value">
              <AlertCircle size={15} />
              {priority}
            </strong>
          </div>

          <div className="ticket-info-item">
            <span>Ticket ID</span>
            <strong>{ticketId}</strong>
          </div>

          <div className="ticket-info-item">
            <span>Created</span>
            <strong>Today</strong>
          </div>

          <div className="ticket-info-divider" />

          <h3>Customer Details</h3>

          <div className="ticket-customer">
            <div className="customer-avatar">
              <User size={21} />
            </div>
            <div>
              <strong>{customer}</strong>
              <span>Customer</span>
            </div>
          </div>

          <div className="ticket-info-item">
            <span>Email</span>
            <strong>sarah@example.com</strong>
          </div>

          <div className="ticket-info-item">
            <span>Assigned Agent</span>
            <strong>Support Team</strong>
          </div>

          <div className="ticket-info-divider" />

          <div className="ticket-last-update">
            <Clock size={16} />
            Last updated just now
          </div>
        </aside>
      </div>
    </div>
  );
}

export default TicketDetails;

