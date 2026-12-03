
import { useState } from "react";
import Dashboard from "./pages/Dashboard";
import Tickets from "./pages/Tickets";
import CreateTicket from "./pages/CreateTicket";
import TicketDetails from "./pages/TicketDetails";
import Customers from "./pages/Customers";
import Agents from "./pages/Agents";
import LiveChat from "./pages/LiveChat";
import Notifications from "./pages/Notifications"; 
import KnowledgeBase from "./pages/KnowledgeBase";

function App() {
  const [activePage, setActivePage] = useState("Dashboard");
  const [selectedTicket, setSelectedTicket] = useState(null);

  const openTicketDetails = (ticket) => {
    setSelectedTicket(ticket);
    setActivePage("TicketDetails");
  };

  return (
    <>
      {activePage === "Dashboard" && (
        <Dashboard onNavigate={setActivePage} />
      )}

      {activePage === "Tickets" && (
        <Tickets
          onCreateTicket={() => setActivePage("CreateTicket")}
          onBackToDashboard={() => setActivePage("Dashboard")}
          onViewTicket={openTicketDetails}
        />
      )}

      {activePage === "CreateTicket" && (
        <CreateTicket onBack={() => setActivePage("Tickets")} />
      )}

      {activePage === "TicketDetails" && (
        <TicketDetails
          ticket={selectedTicket}
          onBack={() => setActivePage("Tickets")}
        />
      )}
      {activePage === "Customers" && (
  <Customers />
  
)}
{activePage === "Agents" && (
  <Agents />
)}
{activePage === "Live Chat" && (
  <LiveChat />
)}
{activePage === "Notifications" && (
  <Notifications />
)}
{activePage === "Knowledge Base" && (
  <KnowledgeBase />
)}
    </>
  );
}

export default App;
