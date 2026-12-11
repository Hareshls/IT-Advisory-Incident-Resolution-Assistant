export default function TicketCard({ ticket }) {
  if (!ticket) return null;
  return (
    <div className="card ticket-card">
      <div className="ticket-head">
        <b className="ticket-status">Ticket {ticket.status}</b>
        <span className="ticket-meta">Priority: {ticket.priority}</span>
      </div>
      <p className="ticket-id">{ticket.ticket_id}</p>
    </div>
  );
}
