
import { useState } from "react";
import {
  Search,
  Plus,
  Users,
  UserCheck,
  Ticket,
  Eye,
  Mail,
  Phone,
} from "lucide-react";
import "../Customers.css";

const initialCustomers = [
  {
    id: 1,
    name: "John Smith",
    email: "john@example.com",
    phone: "+91 9876543210",
    tickets: 8,
    status: "Active",
    joined: "Dec 01, 2026",
  },
  {
    id: 2,
    name: "Sarah Wilson",
    email: "sarah@example.com",
    phone: "+91 9876543211",
    tickets: 12,
    status: "Active",
    joined: "Nov 28, 2026",
  },
  {
    id: 3,
    name: "Michael Brown",
    email: "michael@example.com",
    phone: "+91 9876543212",
    tickets: 5,
    status: "Active",
    joined: "Nov 25, 2026",
  },
  {
    id: 4,
    name: "Emily Davis",
    email: "emily@example.com",
    phone: "+91 9876543213",
    tickets: 3,
    status: "Inactive",
    joined: "Nov 20, 2026",
  },
  {
    id: 5,
    name: "David Miller",
    email: "david@example.com",
    phone: "+91 9876543214",
    tickets: 6,
    status: "Active",
    joined: "Nov 15, 2026",
  },
];

function Customers() {
  const [customers] = useState(initialCustomers);
  const [search, setSearch] = useState("");

  const filteredCustomers = customers.filter((customer) =>
    customer.name.toLowerCase().includes(search.toLowerCase()) ||
    customer.email.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="customers-page">
      <div className="customers-heading">
        <div>
          <h2>Customers Management</h2>
          <p>Manage and track all your customers in one place.</p>
        </div>

        <button
          className="customers-add-btn"
          onClick={() => alert("Add Customer form will be added later.")}
        >
          <Plus size={17} />
          Add Customer
        </button>
      </div>

      <div className="customers-summary">
        <div className="customer-summary-card">
          <div className="customer-summary-icon purple-bg">
            <Users size={21} />
          </div>
          <p>Total Customers</p>
          <h3>{customers.length}</h3>
        </div>

        <div className="customer-summary-card">
          <div className="customer-summary-icon green-bg">
            <UserCheck size={21} />
          </div>
          <p>Active Customers</p>
          <h3>{customers.filter((c) => c.status === "Active").length}</h3>
        </div>

        <div className="customer-summary-card">
          <div className="customer-summary-icon blue-bg">
            <Ticket size={21} />
          </div>
          <p>Total Tickets</p>
          <h3>{customers.reduce((sum, c) => sum + c.tickets, 0)}</h3>
        </div>
      </div>

      <div className="customers-table-panel">
        <div className="customers-toolbar">
          <div>
            <h3>All Customers</h3>
            <p>View and manage customer information</p>
          </div>

          <div className="customers-search">
            <Search size={17} />
            <input
              type="text"
              placeholder="Search customers..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
        </div>

        <div className="customers-table-scroll">
          <table className="customers-table">
            <thead>
              <tr>
                <th>Customer</th>
                <th>Contact</th>
                <th>Total Tickets</th>
                <th>Joined Date</th>
                <th>Status</th>
                <th>Action</th>
              </tr>
            </thead>

            <tbody>
              {filteredCustomers.map((customer) => (
                <tr key={customer.id}>
                  <td>
                    <div className="customer-name-cell">
                      <div className="customer-table-avatar">
                        {customer.name.charAt(0)}
                      </div>
                      <strong>{customer.name}</strong>
                    </div>
                  </td>

                  <td>
                    <div className="customer-contact">
                      <span>
                        <Mail size={13} />
                        {customer.email}
                      </span>
                      <span>
                        <Phone size={13} />
                        {customer.phone}
                      </span>
                    </div>
                  </td>

                  <td>{customer.tickets}</td>
                  <td>{customer.joined}</td>

                  <td>
                    <span
                      className={`customer-status ${customer.status.toLowerCase()}`}
                    >
                      {customer.status}
                    </span>
                  </td>

                  <td>
                    <button
                      className="customer-view-btn"
                      title="View customer"
                      onClick={() => alert(`Customer: ${customer.name}`)}
                    >
                      <Eye size={17} />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>

          {filteredCustomers.length === 0 && (
            <div className="customers-empty">
              <Search size={24} />
              <p>No customers found.</p>
            </div>
          )}
        </div>

        <div className="customers-table-footer">
          Showing {filteredCustomers.length} of {customers.length} customers
        </div>
      </div>
    </div>
  );
}

export default Customers;
