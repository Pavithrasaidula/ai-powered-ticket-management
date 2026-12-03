
import { useState } from "react";
import {
  BarChart3,
  TrendingUp,
  Ticket,
  Clock,
  CheckCircle,
  Download,
  Users,
} from "lucide-react";
import "../Analytics.css";

function Analytics() {
  const [period, setPeriod] = useState("Last 7 Days");

  const stats = [
    {
      title: "Total Tickets",
      value: "1,248",
      change: "+12.5%",
      icon: Ticket,
      color: "purple",
    },
    {
      title: "Resolved Tickets",
      value: "986",
      change: "+8.2%",
      icon: CheckCircle,
      color: "green",
    },
    {
      title: "Average Response Time",
      value: "2.4 hrs",
      change: "-15.3%",
      icon: Clock,
      color: "orange",
    },
    {
      title: "Customer Satisfaction",
      value: "94.8%",
      change: "+5.6%",
      icon: Users,
      color: "blue",
    },
  ];

  const weeklyData = [
    { day: "Mon", tickets: 45, resolved: 38 },
    { day: "Tue", tickets: 65, resolved: 52 },
    { day: "Wed", tickets: 52, resolved: 46 },
    { day: "Thu", tickets: 80, resolved: 67 },
    { day: "Fri", tickets: 70, resolved: 60 },
    { day: "Sat", tickets: 42, resolved: 35 },
    { day: "Sun", tickets: 58, resolved: 49 },
  ];

  const maxValue = Math.max(...weeklyData.map((item) => item.tickets));

  const categories = [
    { name: "Technical Support", count: 420, percentage: 85 },
    { name: "Account Issues", count: 310, percentage: 65 },
    { name: "Billing", count: 240, percentage: 50 },
    { name: "General Queries", count: 180, percentage: 38 },
  ];

  return (
    <div className="analytics-page">
      <header className="analytics-header">
        <div>
          <h1>Analytics & Reports</h1>
          <p>Track performance and understand your support operations.</p>
        </div>

        <div className="analytics-actions">
          <select
            value={period}
            onChange={(e) => setPeriod(e.target.value)}
          >
            <option>Last 7 Days</option>
            <option>Last 30 Days</option>
            <option>Last 90 Days</option>
          </select>

          <button
            className="analytics-export"
            onClick={() => window.print()}
          >
            <Download size={17} />
            Export Report
          </button>
        </div>
      </header>

      <section className="analytics-stats">
        {stats.map((stat) => {
          const Icon = stat.icon;

          return (
            <div className="analytics-stat-card" key={stat.title}>
              <div className={`analytics-stat-icon ${stat.color}`}>
                <Icon size={22} />
              </div>

              <p>{stat.title}</p>
              <h2>{stat.value}</h2>

              <span>
                <TrendingUp size={14} />
                {stat.change} from previous period
              </span>
            </div>
          );
        })}
      </section>

      <section className="analytics-main-grid">
        <div className="analytics-card">
          <div className="analytics-card-header">
            <div>
              <h2>Ticket Overview</h2>
              <p>Tickets created and resolved this week</p>
            </div>
            <BarChart3 size={21} />
          </div>

          <div className="analytics-legend">
            <span><i className="legend-created" /> Created</span>
            <span><i className="legend-resolved" /> Resolved</span>
          </div>

          <div className="analytics-chart">
            {weeklyData.map((item) => (
              <div className="analytics-chart-column" key={item.day}>
                <div className="analytics-bars">
                  <div
                    className="analytics-bar created"
                    style={{
                      height: `${(item.tickets / maxValue) * 100}%`,
                    }}
                    title={`Created: ${item.tickets}`}
                  />
                  <div
                    className="analytics-bar resolved"
                    style={{
                      height: `${(item.resolved / maxValue) * 100}%`,
                    }}
                    title={`Resolved: ${item.resolved}`}
                  />
                </div>
                <span>{item.day}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="analytics-card">
          <div className="analytics-card-header">
            <div>
              <h2>Tickets by Category</h2>
              <p>Distribution across support categories</p>
            </div>
          </div>

          <div className="analytics-category-list">
            {categories.map((category) => (
              <div className="analytics-category" key={category.name}>
                <div className="analytics-category-info">
                  <span>{category.name}</span>
                  <strong>{category.count}</strong>
                </div>

                <div className="analytics-progress">
                  <div
                    style={{ width: `${category.percentage}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="analytics-card analytics-performance">
        <div className="analytics-card-header">
          <div>
            <h2>Support Performance</h2>
            <p>Key service performance indicators</p>
          </div>
        </div>

        <div className="analytics-performance-grid">
          <div>
            <span>First Response Time</span>
            <strong>2.4 hrs</strong>
          </div>
          <div>
            <span>Average Resolution Time</span>
            <strong>6.8 hrs</strong>
          </div>
          <div>
            <span>SLA Compliance</span>
            <strong>96.2%</strong>
          </div>
          <div>
            <span>Reopened Tickets</span>
            <strong>3.5%</strong>
          </div>
        </div>
      </section>
    </div>
  );
}

export default Analytics;
