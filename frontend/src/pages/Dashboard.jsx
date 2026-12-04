
import { useEffect,useState } from "react";
import { apiRequest } from "../services/api";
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
  ShieldCheck,
} from "lucide-react";
import "../Dashboard.css";

function Dashboard({ onNavigate, session }) {
  const role=session?.company?.role||"company_admin";
  const displayName=session?.user?.username||"User";
  const companyName=session?.company?.name||"Workspace";
  const [activePage, setActivePage] = useState("Dashboard");
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const initials=(displayName||"U").trim().split(/\s+/).slice(0,2).map(x=>x[0]).join("").toUpperCase();

  const allNavigation = [
  { name: "Dashboard", icon: LayoutDashboard },
  { name: "Tickets", icon: Ticket },
  { name: "Customers", icon: Users },
  { name: "Agents", icon: Users },
  { name: "Live Chat", icon: MessageSquare },
  { name: "Notifications", icon: Bell },
  { name: "Analytics", icon: BarChart3 },
  { name: "AI Assistant", icon: Bot },
  { name: "Knowledge Base", icon: BookOpen },
  { name: "Administration", icon: ShieldCheck },
];
  const navigation=allNavigation.filter(item=>{
    if(role==="company_admin")return ["Dashboard","Tickets","Customers","Agents","Live Chat","Notifications","Analytics","Knowledge Base","Administration"].includes(item.name);
    if(role==="agent")return ["Dashboard","Tickets","Live Chat","Notifications","Knowledge Base"].includes(item.name);
    return ["Dashboard","Tickets","Live Chat","Notifications","Knowledge Base","AI Assistant"].includes(item.name);
  });
  const [tickets,setTickets]=useState([]);
  const [dashboardError,setDashboardError]=useState("");
  const [stats,setStats]=useState([
    {title:"Total Tickets",value:"—",icon:Ticket,color:"purple",change:""},
    {title:"Open Tickets",value:"—",icon:AlertCircle,color:"orange",change:""},
    {title:"In Progress",value:"—",icon:Clock,color:"blue",change:""},
    {title:"Resolved",value:"—",icon:CheckCircle,color:"green",change:""},
  ]);
  useEffect(()=>{
    let active=true;
    const companyId=session.company.id,token=session.access;
    const ticketPath=role==="company_admin"?`/companies/${companyId}/admin/tickets/`:role==="agent"?`/companies/${companyId}/agent/tickets/`:`/companies/${companyId}/customer/tickets/`;
    Promise.all([apiRequest(ticketPath,{token}),role==="company_admin"?apiRequest(`/companies/${companyId}/admin/reports/`,{token}).catch(()=>null):Promise.resolve(null)]).then(([items,report])=>{
      if(!active)return;
      const rows=items||[];
      setTickets(rows.slice(0,5).map(item=>({id:item.ticket_number||`#${item.id}`,title:item.subject||`Support request #${item.id}`,customer:item.customer_name||session.user.username,priority:item.priority||"—",status:(item.status||"pending").replaceAll("_"," ")})));
      const statusRows=report?.tickets?.by_status||[],total=report?.tickets?.total??rows.length;
      const count=name=>statusRows.length?statusRows.filter(item=>item.status===name).reduce((sum,item)=>sum+item.count,0):rows.filter(item=>item.status===name).length;
      setStats([
        {title:"Total Tickets",value:total,icon:Ticket,color:"purple",change:""},
        {title:"Open Tickets",value:statusRows.length?count("open"):count("pending"),icon:AlertCircle,color:"orange",change:""},
        {title:"In Progress",value:count("in_progress"),icon:Clock,color:"blue",change:""},
        {title:"Resolved",value:count("resolved")+count("closed"),icon:CheckCircle,color:"green",change:""},
      ]);
    }).catch(error=>{if(active){setTickets([]);setDashboardError(error.message||"Unable to load dashboard data.");}});
    return ()=>{active=false;};
  },[session.company.id,session.access,session.user.username,role]);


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
            <strong>{companyName}</strong>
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
           onClick={() => {onNavigate(item.name);setActivePage(item.name);setSidebarOpen(false);}}
              >
                <Icon size={19} />
                <span>{item.name}</span>
              </button>

            );
          })}
        </nav>

        <p className="sidebar-label settings-label">PREFERENCES</p>

        {role==="company_admin"&&<button
          className={`nav-item ${activePage === "Settings" ? "active" : ""}`}
          onClick={() => onNavigate("Settings")}
        >
          <Settings size={19} />
          <span>Settings</span>
        </button>}

        <div className="sidebar-bottom">
          <div className="sidebar-help-card">
            <div className="help-card-icon"><Bot size={20} /></div>
            <strong>Need some help?</strong>
            <p>Our support team is here for you.</p>
            <button onClick={() => onNavigate("Live Chat")}>Contact Support</button>
          </div>

          <button className="nav-item" onClick={()=>onNavigate("Logout")}>Sign out</button>
        <div className="sidebar-profile">
            <div className="profile-avatar">{initials}</div>
            <div>
              <strong>{displayName}</strong>
              <span>{role.replaceAll("_"," ")}</span>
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
              <input placeholder="Search recent tickets..." value={searchQuery} onChange={e=>setSearchQuery(e.target.value)} aria-label="Search recent tickets" />
              <span>⌘ K</span>
            </div>

            <button className="notification-button" aria-label="Notifications" onClick={()=>onNavigate("Notifications")}>
              <Bell size={20} />
              <span className="notification-dot"></span>
            </button>

            <div className="header-avatar">{initials}</div>
          </div>
        </header>

        {activePage === "Dashboard" ? (
          <>
            <section className="dashboard-welcome">
              <div>
                <h2>Welcome back, {displayName}! 👋</h2>
                <p>Here's your support performance overview.</p>
              </div>
              <button className="create-ticket-button" onClick={() => onNavigate(role==="customer"?"CreateTicket":"Tickets")}>
                <Plus size={18} /> {role==="customer"?"Create Ticket":"Manage Tickets"}
              </button>
            </section>

            {dashboardError&&<p role="alert">{dashboardError}</p>}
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
                    <span className="stat-caption">Current workspace totals</span>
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
                  <button onClick={() => onNavigate("Tickets")}>View all <ArrowUpRight size={15} /></button>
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
                      {tickets.filter(ticket=>`${ticket.id} ${ticket.title} ${ticket.customer} ${ticket.status}`.toLowerCase().includes(searchQuery.toLowerCase())).map((ticket) => (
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
                  {tickets.filter(ticket=>`${ticket.id} ${ticket.title} ${ticket.customer} ${ticket.status}`.toLowerCase().includes(searchQuery.toLowerCase())).length===0&&<p className="dashboard-no-results">No recent tickets match your search.</p>}
                </div>
              </div>

              <div className="dashboard-side-panels">
                <div className="dashboard-panel overview-panel">
                  <h3>Quick Overview</h3>
                  <p>Your support activity</p>
                  <div className="overview-row"><span>Resolved tickets</span><strong>{stats.find(item=>item.title==="Resolved")?.value??0}</strong></div><div className="overview-progress"><span style={{width:stats[0]?.value?(`${Number(stats[3]?.value||0)/Number(stats[0]?.value)*100}%`):"0%"}}/></div><div className="overview-row"><span>Open / pending</span><strong>{stats.find(item=>item.title==="Open Tickets")?.value??0}</strong></div><div className="overview-progress orange-progress"><span style={{width:stats[0]?.value?(`${Number(stats[1]?.value||0)/Number(stats[0]?.value)*100}%`):"0%"}}/></div><div className="overview-row"><span>In progress</span><strong>{stats.find(item=>item.title==="In Progress")?.value??0}</strong></div><div className="overview-progress blue-progress"><span style={{width:stats[0]?.value?(`${Number(stats[2]?.value||0)/Number(stats[0]?.value)*100}%`):"0%"}}/></div></div>

                {role==="customer"&&<div className="ai-assistant-card">
                  <div className="ai-card-icon"><Bot size={23} /></div>
                  <span>AI POWERED</span>
                  <h3>Meet your AI Assistant</h3>
                  <p>Get smart suggestions and resolve tickets faster.</p>
                  <button onClick={() => onNavigate("AI Assistant")}>
                    Explore AI Assistant <ArrowUpRight size={16} />
                  </button>
                </div>}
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
