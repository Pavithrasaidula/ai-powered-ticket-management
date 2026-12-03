
import { useState } from "react";
import {
  Search,
  Plus,
  Users,
  UserCheck,
  Ticket,
  Eye,
  Mail,
} from "lucide-react";
import "../Agents.css";

const initialAgents = [
  {
    id: 1,
    name: "Alex Johnson",
    email: "alex@helpdesk.com",
    role: "Senior Support Agent",
    tickets: 24,
    status: "Available",
  },
  {
    id: 2,
    name: "Sophia Williams",
    email: "sophia@helpdesk.com",
    role: "Support Agent",
    tickets: 18,
    status: "Busy",
  },
  {
    id: 3,
    name: "James Anderson",
    email: "james@helpdesk.com",
    role: "Technical Support",
    tickets: 15,
    status: "Available",
  },
  {
    id: 4,
    name: "Olivia Martin",
    email: "olivia@helpdesk.com",
    role: "Support Agent",
    tickets: 12,
    status: "Offline",
  },
  {
    id: 5,
    name: "William Taylor",
    email: "william@helpdesk.com",
    role: "Team Lead",
    tickets: 20,
    status: "Available",
  },
];

function Agents() {
  const [agents] = useState(initialAgents);
  const [search, setSearch] = useState("");

  const filteredAgents = agents.filter(
    (agent) =>
      agent.name.toLowerCase().includes(search.toLowerCase()) ||
      agent.email.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="agents-page">
      <div className="agents-heading">
        <div>
          <h2>Agents Management</h2>
          <p>Manage your support team and monitor agent activity.</p>
        </div>

        <button
          className="agents-add-btn"
          onClick={() => alert("Add Agent form will be added later.")}
        >
          <Plus size={17} />
          Add Agent
        </button>
      </div>

      <div className="agents-summary">
        <div className="agent-summary-card">
          <div className="agent-summary-icon purple-bg">
            <Users size={21} />
          </div>
          <p>Total Agents</p>
          <h3>{agents.length}</h3>
        </div>

        <div className="agent-summary-card">
          <div className="agent-summary-icon green-bg">
            <UserCheck size={21} />
          </div>
          <p>Available Agents</p>
          <h3>{agents.filter((a) => a.status === "Available").length}</h3>
        </div>

        <div className="agent-summary-card">
          <div className="agent-summary-icon orange-bg">
            <Ticket size={21} />
          </div>
          <p>Busy Agents</p>
          <h3>{agents.filter((a) => a.status === "Busy").length}</h3>
        </div>
      </div>

      <div className="agents-table-panel">
        <div className="agents-toolbar">
          <div>
            <h3>All Agents</h3>
            <p>View and manage your support team</p>
          </div>

          <div className="agents-search">
            <Search size={17} />
            <input
              type="text"
              placeholder="Search agents..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
        </div>

        <div className="agents-table-scroll">
          <table className="agents-table">
            <thead>
              <tr>
                <th>Agent</th>
                <th>Role</th>
                <th>Email</th>
                <th>Assigned Tickets</th>
                <th>Status</th>
                <th>Action</th>
              </tr>
            </thead>

            <tbody>
              {filteredAgents.map((agent) => (
                <tr key={agent.id}>
                  <td>
                    <div className="agent-name-cell">
                      <div className="agent-table-avatar">
                        {agent.name.charAt(0)}
                      </div>
                      <strong>{agent.name}</strong>
                    </div>
                  </td>

                  <td>{agent.role}</td>

                  <td>
                    <span className="agent-email">
                      <Mail size={13} />
                      {agent.email}
                    </span>
                  </td>

                  <td>{agent.tickets}</td>

                  <td>
                    <span
                      className={`agent-status ${agent.status.toLowerCase()}`}
                    >
                      {agent.status}
                    </span>
                  </td>

                  <td>
                    <button
                      className="agent-view-btn"
                      title="View agent"
                      onClick={() => alert(`Agent: ${agent.name}`)}
                    >
                      <Eye size={17} />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>

          {filteredAgents.length === 0 && (
            <div className="agents-empty">
              <Search size={24} />
              <p>No agents found.</p>
            </div>
          )}
        </div>

        <div className="agents-table-footer">
          Showing {filteredAgents.length} of {agents.length} agents
        </div>
      </div>
    </div>
  );
}

export default Agents;
