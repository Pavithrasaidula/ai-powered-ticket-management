import { useState } from "react";
import {
  Bell,
  CheckCheck,
  Ticket,
  MessageCircle,
  UserPlus,
  AlertTriangle,
  Clock,
  Trash2,
} from "lucide-react";
import "../Notifications.css";

const initialNotifications = [
  {
    id: 1,
    title: "New ticket created",
    description: "A new support ticket #TK-1025 has been created.",
    time: "5 minutes ago",
    type: "ticket",
    unread: true,
  },
  {
    id: 2,
    title: "New customer message",
    description: "John Smith sent a message regarding his order.",
    time: "20 minutes ago",
    type: "message",
    unread: true,
  },
  {
    id: 3,
    title: "New agent joined",
    description: "Sarah Wilson has joined your support team.",
    time: "1 hour ago",
    type: "user",
    unread: false,
  },
  {
    id: 4,
    title: "SLA warning",
    description: "Ticket #TK-1018 is approaching its SLA deadline.",
    time: "2 hours ago",
    type: "warning",
    unread: false,
  },
  {
    id: 5,
    title: "Ticket resolved",
    description: "Ticket #TK-1012 has been successfully resolved.",
    time: "Yesterday",
    type: "ticket",
    unread: false,
  },
];

function Notifications() {
  const [notifications, setNotifications] = useState(initialNotifications);
  const [filter, setFilter] = useState("All");

  const unreadCount = notifications.filter(
    (notification) => notification.unread
  ).length;

  const filteredNotifications = notifications.filter((notification) => {
    if (filter === "Unread") return notification.unread;
    if (filter === "Read") return !notification.unread;
    return true;
  });

  const markAllRead = () => {
    setNotifications((previous) =>
      previous.map((notification) => ({
        ...notification,
        unread: false,
      }))
    );
  };

  const markAsRead = (id) => {
    setNotifications((previous) =>
      previous.map((notification) =>
        notification.id === id
          ? { ...notification, unread: false }
          : notification
      )
    );
  };

  const deleteNotification = (id) => {
    setNotifications((previous) =>
      previous.filter((notification) => notification.id !== id)
    );
  };

  const getIcon = (type) => {
    switch (type) {
      case "ticket":
        return <Ticket size={19} />;
      case "message":
        return <MessageCircle size={19} />;
      case "user":
        return <UserPlus size={19} />;
      case "warning":
        return <AlertTriangle size={19} />;
      default:
        return <Bell size={19} />;
    }
  };

  return (
    <div className="notifications-page">
      <div className="notifications-header">
        <div>
          <h1>Notifications</h1>
          <p>Stay updated with your latest activities.</p>
        </div>

        <button
          className="mark-all-btn"
          onClick={markAllRead}
          disabled={unreadCount === 0}
        >
          <CheckCheck size={17} />
          Mark all as read
        </button>
      </div>

      <div className="notification-summary">
        <div className="notification-summary-icon">
          <Bell size={23} />
        </div>
        <div>
          <h2>{unreadCount} Unread Notifications</h2>
          <p>You have {notifications.length} total notifications.</p>
        </div>
      </div>

      <div className="notifications-content">
        <div className="notifications-tabs">
          {["All", "Unread", "Read"].map((item) => (
            <button
              key={item}
              className={filter === item ? "active" : ""}
              onClick={() => setFilter(item)}
            >
              {item}
              {item === "Unread" && unreadCount > 0 && (
                <span>{unreadCount}</span>
              )}
            </button>
          ))}
        </div>

        <div className="notifications-list">
          {filteredNotifications.length > 0 ? (
            filteredNotifications.map((notification) => (
              <div
                key={notification.id}
                className={`notification-item ${
                  notification.unread ? "unread" : ""
                }`}
              >
                <div className={`notification-icon ${notification.type}`}>
                  {getIcon(notification.type)}
                </div>

                <div className="notification-details">
                  <h3>{notification.title}</h3>
                  <p>{notification.description}</p>
                  <span>
                    <Clock size={13} />
                    {notification.time}
                  </span>
                </div>

                <div className="notification-actions">
                  {notification.unread && (
                    <button
                      title="Mark as read"
                      onClick={() => markAsRead(notification.id)}
                    >
                      <CheckCheck size={17} />
                    </button>
                  )}

                  <button
                    title="Delete notification"
                    onClick={() => deleteNotification(notification.id)}
                  >
                    <Trash2 size={17} />
                  </button>
                </div>
              </div>
            ))
          ) : (
            <div className="notifications-empty">
              <Bell size={35} />
              <h3>No notifications found</h3>
              <p>You're all caught up!</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default Notifications;