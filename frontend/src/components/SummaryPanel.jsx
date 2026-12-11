// Right-hand incident context panel; hides empty sections instead of showing blank placeholders.

const SERVICES = ["Wi-Fi", "Printer", "Email", "VPN", "Login", "Laptop", "Software", "Shared Drive"];

export default function SummaryPanel({ info, onSelectService }) {
  const attempted = info.attempted || [];
  const history = info.history || [];

  return (
    <aside className="summary">
      <div className="summary-section">
        <div className="summary-heading">
          <h2>Incident</h2>
          {info.service && <span className="live-pill">Active</span>}
        </div>
        <div className="fact-grid">
          <div className="fact-row">
            <span className="fact-label">Location</span>
            <span className={`fact-value ${info.location ? "" : "is-empty"}`}>{info.location || "Not set"}</span>
          </div>
          <div className="fact-row">
            <span className="fact-label">Service</span>
            <span className={`fact-value ${info.service ? "" : "is-empty"}`}>{info.service || "Not set"}</span>
          </div>
          {info.ticket && (
            <div className="fact-row">
              <span className="fact-label">Ticket</span>
              <span className="fact-value fact-accent">{info.ticket.status} ({info.ticket.priority})</span>
            </div>
          )}
        </div>
      </div>

      {attempted.length > 0 && (
        <div className="summary-section">
          <div className="summary-heading">
            <h2>Attempted steps</h2>
            <span className="count-pill">{attempted.length}</span>
          </div>
          <ul className="summary-list summary-chip-list">
            {attempted.map(s => <li className="step-pill" key={s}>{s}</li>)}
          </ul>
        </div>
      )}

      {history.length > 0 && (
        <div className="summary-section">
          <div className="summary-heading">
            <h2>Similar past incidents</h2>
            <span className="count-pill">{history.length}</span>
          </div>
          <ul className="summary-list">
            {history.map(h => (
              <li className="history-item" key={h.incident_id}>
                <strong>{h.symptom}:</strong> {h.resolution}
              </li>
            ))}
          </ul>
        </div>
      )}

      {attempted.length === 0 && history.length === 0 && (
        <div className="summary-section">
          <div className="summary-heading">
            <h2>Supported services</h2>
          </div>
          <div className="service-tags">
            {SERVICES.map(svc => (
              <button
                key={svc}
                type="button"
                className="service-tag"
                onClick={() => onSelectService?.(`My ${svc} is not working`)}
              >
                {svc}
              </button>
            ))}
          </div>
          <p className="tip-note">
            Include your <strong>city</strong> and <strong>OS</strong> for faster troubleshooting, and an employee ID like <code>E1234</code> if a ticket is needed.
          </p>
        </div>
      )}
    </aside>
  );
}
