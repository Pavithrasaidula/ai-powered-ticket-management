
import { useState } from "react";
import {
  LayoutDashboard,
  Ticket,
  Users,
  MessageSquare,
  BarChart3,
  Bot,
  Settings,
  Bell,
  Search,
  Plus,
  Clock,
  CheckCircle,
  AlertCircle,
  ArrowUpRight,
  Headset,
  Menu,
  X,
  ChevronDown,
  BookOpen,
} from "lucide-react";
import "../Dashboard.css";

function Dashboard({ onNavigate }) {
  const [activePage, setActivePage] = useState("Dashboard");
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const navigation = [
  { name: "Dashboard", icon: LayoutDashboard },
  { name: "Tickets", icon: Ticket },
  { name: "Customers", icon: Users },
  { name: "Agents", icon: Users },
  { name: "Live Chat", icon: MessageSquare },
  { name: "Notifications", icon: Bell },
  { name: "Analytics", icon: BarChart3 },
  { name: "AI Assistant", icon: Bot },
  { name: "Knowledge Base", icon: BookOpen },
];

  const tickets = [
    {
      id: "#TK-1024",
      title: "Unable to access my account",
      customer: "Sarah Johnson",
      date: "Dec 03, 2026",
      priority: "High",
      status: "Open",
    },
    {
      id: "#TK-1023",
      title: "Payment issue with subscription",
      customer: "Michael Brown",
      date: "Dec 03, 2026",
      priority: "Medium",
      status: "In Progress",
    },
    {
      id: "#TK-1022",
      title: "Need help with invoice",
      customer: "Emily Davis",
      date: "Dec 02, 2026",
      priority: "Low",
      status: "Resolved",
    },
    {
      id: "#TK-1021",
      title: "Application loading slowly",
      customer: "David Wilson",
      date: "Dec 02, 2026",
      priority: "High",
      status: "Open",
    },
  ];

  const stats = [
    { title: "Total Tickets", value: "248", icon: Ticket, color: "purple", change: "+12.5%" },
    { title: "Open Tickets", value: "42", icon: AlertCircle, color: "orange", change: "+4.2%" },
    { title: "In Progress", value: "18", icon: Clock, color: "blue", change: "-2.4%" },
    { title: "Resolved", value: "188", icon: CheckCircle, color: "green", change: "+18.2%" },
  ];

  return (
    <div className="dashboard-layout">

      {sidebarOpen && (
        <div
          className="dashboard-overlay"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      <aside className={`dashboard-sidebar ${sidebarOpen ? "sidebar-open" : ""}`}>
        <div className="dashboard-logo">
          <div className="dashboard-logo-icon">
            <Headset size={24} />
          </div>
          <span>HelpDesk<span>AI</span></span>
          <button className="sidebar-close" onClick={() => setSidebarOpen(false)}>
            <X size={20} />
          </button>
        </div>

        <div className="sidebar-workspace">
          <div className="workspace-avatar">H</div>
          <div>
            <strong>HelpDesk Workspace</strong>
            <span>Company account</span>
          </div>
          <ChevronDown size={16} />
        </div>

        <p className="sidebar-label">MAIN MENU</p>

        <nav className="dashboard-nav">
          {navigation.map((item) => {
            const Icon = item.icon;
            return (
              <button
                key={item.name}
                className={`nav-item ${activePage === item.name ? "active" : ""}`}
           onClick={() => {
if (
  item.name === "Tickets" ||
  item.name === "Customers" ||
  item.name === "Agents" ||
  item.name === "Live Chat" ||
  item.name === "Notifications"||
  
  item.name === "Knowledge Base"
) {
       onNavigate(item.name);
  } else {
    setActivePage(item.name);
  }
  setSidebarOpen(false);
}}
              >
                <Icon size={19} />
                <span>{item.name}</span>
              </button>

            );
          })}
        </nav>

        <p className="sidebar-label settings-label">PREFERENCES</p>

        <button
          className={`nav-item ${activePage === "Settings" ? "active" : ""}`}
          onClick={() => setActivePage("Settings")}
        >
          <Settings size={19} />
          <span>Settings</span>
        </button>

        <div className="sidebar-bottom">
          <div className="sidebar-help-card">
            <div className="help-card-icon"><Bot size={20} /></div>
            <strong>Need some help?</strong>
            <p>Our support team is here for you.</p>
            <button onClick={() => setActivePage("Live Chat")}>Contact Support</button>
          </div>

          <div className="sidebar-profile">
            <div className="profile-avatar">AD</div>
            <div>
              <strong>Admin User</strong>
              <span>Administrator</span>
            </div>
            <ChevronDown size={17} />
          </div>
        </div>
      </aside>

      <main className="dashboard-main">
        <header className="dashboard-header">
          <div className="header-left">
            <button
              className="mobile-menu"
              onClick={() => setSidebarOpen(true)}
            >
              <Menu size={22} />
            </button>
            <div>
              <h1>{activePage}</h1>
              <p>Welcome back! Here's what's happening today.</p>
            </div>
          </div>

          <div className="header-actions">
            <div className="dashboard-search">
              <Search size={18} />
              <input placeholder="Search anything..." />
              <span>⌘ K</span>
            </div>

            <button className="notification-button" aria-label="Notifications">
              <Bell size={20} />
              <span className="notification-dot"></span>
            </button>

            <div className="header-avatar">AD</div>
          </div>
        </header>

        {activePage === "Dashboard" ? (
          <>
            <section className="dashboard-welcome">
              <div>
                <h2>Good morning, Admin! 👋</h2>
                <p>Here's your support performance overview.</p>
              </div>
              <button className="create-ticket-button" onClick={() => onNavigate("Tickets")}>
                <Plus size={18} /> Create Ticket
              </button>
            </section>

            <section className="dashboard-stats">
              {stats.map((stat) => {
                const Icon = stat.icon;
                return (
                  <div className="stat-card" key={stat.title}>
                    <div className="stat-top">
                      <div className={`stat-icon ${stat.color}`}>
                        <Icon size={21} />
                      </div>
                      <span className="stat-change">
                        <ArrowUpRight size={14} /> {stat.change}
                      </span>
                    </div>
                    <p>{stat.title}</p>
                    <h2>{stat.value}</h2>
                    <span className="stat-caption">Compared to last month</span>
                  </div>
                );
              })}
            </section>

            <section className="dashboard-content-grid">
              <div className="dashboard-panel recent-tickets-panel">
                <div className="panel-heading">
                  <div>
                    <h3>Recent Tickets</h3>
                    <p>Track and manage latest support requests.</p>
                  </div>
                  <button onClick={() => setActivePage("Tickets")}>View all <ArrowUpRight size={15} /></button>
                </div>

                <div className="ticket-table-wrap">
                  <table className="dashboard-ticket-table">
                    <thead>
                      <tr>
                        <th>Ticket</th>
                        <th>Customer</th>
                        <th>Priority</th>
                        <th>Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {tickets.map((ticket) => (
                        <tr key={ticket.id}>
                          <td>
                            <strong>{ticket.title}</strong>
                            <span>{ticket.id}</span>
                          </td>
                          <td>{ticket.customer}</td>
                          <td>
                            <span className={`priority-tag ${ticket.priority.toLowerCase()}`}>
                              {ticket.priority}
                            </span>
                          </td>
                          <td>
                            <span className={`status-tag ${ticket.status.toLowerCase().replace(" ", "-")}`}>
                              {ticket.status}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              <div className="dashboard-side-panels">
                <div className="dashboard-panel overview-panel">
                  <h3>Quick Overview</h3>
                  <p>Your support activity</p>
                  <div className="overview-row">
                    <span>Resolved tickets</span><strong>188</strong>
                  </div>
                  <div className="overview-progress">
                    <span style={{ width: "76%" }}></span>
                  </div>
                  <div className="overview-row">
                    <span>Pending tickets</span><strong>42</strong>
                  </div>
                  <div className="overview-progress orange-progress">
                    <span style={{ width: "35%" }}></span>
                  </div>
                  <div className="overview-row">
                    <span>Active tickets</span><strong>18</strong>
                  </div>
                  <div className="overview-progress blue-progress">
                    <span style={{ width: "22%" }}></span>
                  </div>
                </div>

                <div className="ai-assistant-card">
                  <div className="ai-card-icon"><Bot size={23} /></div>
                  <span>AI POWERED</span>
                  <h3>Meet your AI Assistant</h3>
                  <p>Get smart suggestions and resolve tickets faster.</p>
                  <button onClick={() => setActivePage("AI Assistant")}>
                    Explore AI Assistant <ArrowUpRight size={16} />
                  </button>
                </div>
              </div>
            </section>
          </>
        ) : (
          <div className="dashboard-placeholder">
            <div className="placeholder-icon"><LayoutDashboard size={30} /></div>
            <h2>{activePage}</h2>
            <p>This page UI will be developed in the next steps.</p>
            <button onClick={() => setActivePage("Dashboard")}>
              Back to Dashboard
            </button>
          </div>
        )}

        <footer className="dashboard-footer">
          © 2026 HelpDeskAI. All rights reserved.
          <span>Made for smarter customer support.</span>
        </footer>
      </main>
    </div>
  );
}

export default Dashboard;
