
import { useState } from "react";
import {
  Search, Plus, Filter, Download, Eye,
  Clock, CheckCircle, AlertCircle
} from "lucide-react";
import "../Tickets.css";

const initialTickets = [
  { id: "TKT-1024", subject: "Unable to login to my account", customer: "John Smith", email: "john@example.com", priority: "High", status: "Open", date: "Dec 03, 2026", category: "Technical" },
  { id: "TKT-1023", subject: "Payment failed during checkout", customer: "Sarah Wilson", email: "sarah@example.com", priority: "High", status: "In Progress", date: "Dec 02, 2026", category: "Billing" },
  { id: "TKT-1022", subject: "Request for account upgrade", customer: "Michael Brown", email: "michael@example.com", priority: "Medium", status: "Open", date: "Dec 02, 2026", category: "Account" },
  { id: "TKT-1021", subject: "Website loading slowly", customer: "Emily Davis", email: "emily@example.com", priority: "Low", status: "Resolved", date: "Dec 01, 2026", category: "Technical" },
  { id: "TKT-1020", subject: "Need invoice for last payment", customer: "David Miller", email: "david@example.com", priority: "Medium", status: "In Progress", date: "Nov 30, 2026", category: "Billing" },
];

function Tickets({
  onCreateTicket,
  onBackToDashboard,
  onViewTicket,
}) {      const [tickets] = useState(initialTickets);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("All");
  const [priorityFilter, setPriorityFilter] = useState("All");

  const filteredTickets = tickets.filter((ticket) => {
    const matchesSearch =
      ticket.id.toLowerCase().includes(search.toLowerCase()) ||
      ticket.subject.toLowerCase().includes(search.toLowerCase()) ||
      ticket.customer.toLowerCase().includes(search.toLowerCase());

    const matchesStatus =
      statusFilter === "All" || ticket.status === statusFilter;

    const matchesPriority =
      priorityFilter === "All" || ticket.priority === priorityFilter;

    return matchesSearch && matchesStatus && matchesPriority;
  });

  return (
    <div className="tickets-page">
      <div className="tickets-heading">
        <div>
          <h2>Tickets Management</h2>
          <p>Manage and track all customer support tickets.</p>
        </div>
        <button
  className="tickets-back-btn"
  onClick={onBackToDashboard}
>
  Back to Dashboard
</button>
   <button
  className="tickets-create-btn"
  onClick={onCreateTicket}
>
          <Plus size={17} /> Create Ticket
        </button>
      </div>

      <div className="tickets-summary">
        <div className="ticket-summary-card">
          <div className="ticket-summary-icon purple-bg"><AlertCircle size={20} /></div>
          <p>Total Tickets</p>
          <h3>{tickets.length}</h3>
        </div>
        <div className="ticket-summary-card">
          <div className="ticket-summary-icon orange-bg"><Clock size={20} /></div>
          <p>Open Tickets</p>
          <h3>{tickets.filter(t => t.status === "Open").length}</h3>
        </div>
        <div className="ticket-summary-card">
          <div className="ticket-summary-icon blue-bg"><Clock size={20} /></div>
          <p>In Progress</p>
          <h3>{tickets.filter(t => t.status === "In Progress").length}</h3>
        </div>
        <div className="ticket-summary-card">
          <div className="ticket-summary-icon green-bg"><CheckCircle size={20} /></div>
          <p>Resolved</p>
          <h3>{tickets.filter(t => t.status === "Resolved").length}</h3>
        </div>
      </div>

      <div className="tickets-table-panel">
        <div className="tickets-toolbar">
          <div>
            <h3>All Tickets</h3>
            <p>View and manage customer requests</p>
          </div>
          <button className="tickets-export-btn">
            <Download size={15} /> Export
          </button>
        </div>

        <div className="tickets-filters">
          <div className="tickets-search">
            <Search size={17} />
            <input
              type="text"
              placeholder="Search tickets..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>

          <div className="tickets-filter-select">
            <Filter size={15} />
            <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
              <option value="All">All Status</option>
              <option value="Open">Open</option>
              <option value="In Progress">In Progress</option>
              <option value="Resolved">Resolved</option>
            </select>
          </div>

          <div className="tickets-filter-select">
            <select value={priorityFilter} onChange={(e) => setPriorityFilter(e.target.value)}>
              <option value="All">All Priority</option>
              <option value="High">High</option>
              <option value="Medium">Medium</option>
              <option value="Low">Low</option>
            </select>
          </div>
        </div>

        <div className="tickets-table-scroll">
          <table className="tickets-table">
            <thead>
              <tr>
                <th>Ticket ID</th>
                <th>Subject</th>
                <th>Customer</th>
                <th>Category</th>
                <th>Priority</th>
                <th>Status</th>
                <th>Created Date</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {filteredTickets.map((ticket) => (
                <tr key={ticket.id}>
                  <td className="ticket-id">{ticket.id}</td>
                  <td className="ticket-subject">{ticket.subject}</td>
                  <td>
                    <strong>{ticket.customer}</strong>
                    <span className="ticket-email">{ticket.email}</span>
                  </td>
                  <td>{ticket.category}</td>
                  <td>
                    <span className={`ticket-priority ${ticket.priority.toLowerCase()}`}>
                      {ticket.priority}
                    </span>
                  </td>
                  <td>
                    <span className={`ticket-status ${ticket.status.toLowerCase().replace(" ", "-")}`}>
                      {ticket.status}
                    </span>
                  </td>
                  <td>{ticket.date}</td>
                  <td>
                    <button
  className="ticket-view-btn"
  title="View ticket"
  onClick={() => onViewTicket(ticket)}
>
  <Eye size={17} />
</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>

          {filteredTickets.length === 0 && (
            <div className="tickets-empty">
              <Search size={25} />
              <p>No tickets found.</p>
            </div>
          )}
        </div>

        <div className="tickets-table-footer">
          Showing {filteredTickets.length} of {tickets.length} tickets
        </div>
      </div>
    </div>
  );
}

export default Tickets;

