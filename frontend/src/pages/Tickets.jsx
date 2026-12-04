import {useCallback,useEffect,useState} from "react";
import {Search,Plus,Filter,Download,Eye,Clock,CheckCircle,AlertCircle} from "lucide-react";
import {apiRequest} from "../services/api";
import "../Tickets.css";
function Tickets({onCreateTicket,onBackToDashboard,onViewTicket,session}){
 const [tickets,setTickets]=useState([]),[pendingComplaints,setPendingComplaints]=useState([]),[pendingCustomerRequests,setPendingCustomerRequests]=useState([]);
 const [search,setSearch]=useState(""),[statusFilter,setStatusFilter]=useState("All"),[priorityFilter,setPriorityFilter]=useState("All"),[loading,setLoading]=useState(true),[error,setError]=useState("");
 const role=session.company.role,companyId=session.company.id,token=session.access;
 const load=useCallback(async()=>{
  setError("");
  try{
   const endpoint=role==="company_admin"?`/companies/${companyId}/admin/tickets/`:role==="agent"?`/companies/${companyId}/agent/tickets/`:`/companies/${companyId}/customer/tickets/`;
   const calls=[apiRequest(endpoint,{token})];
   if(role==="agent")calls.push(apiRequest(`/companies/${companyId}/agent/complaints/`,{token}));
   if(role==="customer")calls.push(apiRequest(`/companies/${companyId}/complaints/`,{token}));
   const [rows,pending]=await Promise.all(calls);
   setTickets((rows||[]).map(x=>({id:x.ticket_number||`#${x.id}`,rawId:x.id,subject:x.subject||`Support request #${x.id}`,customer:x.customer_name||session.user.username,priority:x.priority||"—",status:(x.status||"pending").replaceAll("_"," "),date:x.created_at?new Date(x.created_at).toLocaleDateString():"—",category:x.category||"—",assigned_agent_id:x.assigned_agent_id||null,assigned_agent:x.assigned_agent||null})));
   setPendingComplaints(role==="agent"?(pending||[]):[]);
   setPendingCustomerRequests(role==="customer"?(pending||[]):[]);
  }catch(e){setError(e.message);}finally{setLoading(false);}
 },[role,companyId,token,session.user.username]);
 useEffect(()=>{load();},[load]);
 const acceptComplaint=async id=>{try{setError("");await apiRequest(`/companies/${companyId}/agent/complaints/accept/`,{method:"POST",token,body:{complaint_id:id}});await load();}catch(e){setError(e.message);}};
 const filtered=tickets.filter(t=>`${t.id} ${t.subject} ${t.customer}`.toLowerCase().includes(search.toLowerCase())&&(statusFilter==="All"||t.status.toLowerCase()===statusFilter.toLowerCase())&&(priorityFilter==="All"||t.priority.toLowerCase()===priorityFilter.toLowerCase()));
 const count=s=>tickets.filter(t=>t.status.toLowerCase()===s).length;
 return <div className="tickets-page">
  <div className="tickets-heading"><div><h2>{role==="customer"?"My Tickets":"Tickets Management"}</h2><p>View and track support requests in your workspace.</p></div><button className="tickets-back-btn" onClick={onBackToDashboard}>Back to Dashboard</button>{role==="customer"&&<button className="tickets-create-btn" onClick={onCreateTicket}><Plus size={17}/> Create Ticket</button>}</div>
  <div className="tickets-summary"><div className="ticket-summary-card"><div className="ticket-summary-icon purple-bg"><AlertCircle size={20}/></div><p>Total Tickets</p><h3>{tickets.length}</h3></div><div className="ticket-summary-card"><div className="ticket-summary-icon orange-bg"><Clock size={20}/></div><p>Open / Pending</p><h3>{count("open")+count("pending")}</h3></div><div className="ticket-summary-card"><div className="ticket-summary-icon blue-bg"><Clock size={20}/></div><p>In Progress</p><h3>{count("in progress")}</h3></div><div className="ticket-summary-card"><div className="ticket-summary-icon green-bg"><CheckCircle size={20}/></div><p>Resolved</p><h3>{count("resolved")}</h3></div></div>
  {role==="customer"&&pendingCustomerRequests.length>0&&<div className="tickets-table-panel"><div className="tickets-toolbar"><div><h3>Awaiting agent acceptance</h3><p>Submitted requests waiting for a support agent.</p></div></div><div className="tickets-table-scroll"><table className="tickets-table"><thead><tr><th>Request</th><th>Category</th><th>Status</th><th>Submitted</th></tr></thead><tbody>{pendingCustomerRequests.map(c=><tr key={c.id}><td><strong>{c.subject}</strong></td><td>{c.category}</td><td><span className="ticket-status pending">Pending</span></td><td>{new Date(c.created_at).toLocaleDateString()}</td></tr>)}</tbody></table></div></div>}
  {role==="agent"&&pendingComplaints.length>0&&<div className="tickets-table-panel"><div className="tickets-toolbar"><div><h3>New complaints waiting</h3><p>Accept a complaint to create and assign its ticket to you.</p></div></div><div className="tickets-table-scroll"><table className="tickets-table"><thead><tr><th>Complaint</th><th>Customer</th><th>Received</th><th>Action</th></tr></thead><tbody>{pendingComplaints.map(c=><tr key={c.id}><td><strong>{c.subject}</strong><p>{c.description}</p></td><td>{`${c["customer__first_name"]||""} ${c["customer__last_name"]||""}`.trim()}</td><td>{new Date(c.created_at).toLocaleDateString()}</td><td><button className="tickets-create-btn" onClick={()=>acceptComplaint(c.id)}>Accept</button></td></tr>)}</tbody></table></div></div>}
  <div className="tickets-table-panel"><div className="tickets-toolbar"><div><h3>Support Requests</h3><p>Live data from the connected backend</p></div><button className="tickets-export-btn" onClick={()=>window.print()}><Download size={15}/> Export</button></div>
   <div className="tickets-filters"><div className="tickets-search"><Search size={17}/><input placeholder="Search tickets..." value={search} onChange={e=>setSearch(e.target.value)}/></div><div className="tickets-filter-select"><Filter size={15}/><select value={statusFilter} onChange={e=>setStatusFilter(e.target.value)}><option>All</option><option>Open</option><option>Pending</option><option>In Progress</option><option>Resolved</option><option>Closed</option></select></div><div className="tickets-filter-select"><select value={priorityFilter} onChange={e=>setPriorityFilter(e.target.value)}><option>All</option><option>Urgent</option><option>High</option><option>Medium</option><option>Low</option></select></div></div>
   {error&&<p role="alert">{error}</p>}{loading?<p>Loading tickets…</p>:<div className="tickets-table-scroll"><table className="tickets-table"><thead><tr><th>Ticket ID</th><th>Subject</th><th>Customer</th><th>Category</th><th>Priority</th><th>Status</th><th>Created</th><th>Action</th></tr></thead><tbody>{filtered.map(t=><tr key={t.rawId}><td className="ticket-id">{t.id}</td><td className="ticket-subject">{t.subject}</td><td><strong>{t.customer}</strong></td><td>{t.category}</td><td><span className={`ticket-priority ${t.priority.toLowerCase()}`}>{t.priority}</span></td><td><span className={`ticket-status ${t.status.toLowerCase().replaceAll(" ","-")}`}>{t.status}</span></td><td>{t.date}</td><td><button className="ticket-view-btn" title="View ticket" onClick={()=>onViewTicket(t)}><Eye size={17}/></button></td></tr>)}</tbody></table>{!filtered.length&&<div className="tickets-empty"><Search size={25}/><p>No tickets found.</p></div>}</div>}
  </div><div className="tickets-table-footer">Showing {filtered.length} of {tickets.length} records</div>
 </div>;
}
export default Tickets;