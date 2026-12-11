const ACTIONS = [
  ["Worked", "worked", "step-btn--worked"],
  ["Did not work", "did not work", "step-btn--failed"],
  ["Could not try", "could not try", "step-btn--skipped"],
];

export default function StepCard({ step, busy, onSend }) {
  if (!step?.id) return null;
  return (
    <div className="card step-card">
      <div className="step-header">
        <b className="step-badge">{step.id}</b>
        <span className="step-label">Recommended step</span>
      </div>
      <p className="step-text">{step.text}</p>
      <div className="step-actions">
        {ACTIONS.map(([label, msg, mod]) => (
          <button key={msg} type="button" className={`step-btn ${mod}`} disabled={busy} onClick={() => onSend(msg)}>
            {label}
          </button>
        ))}
      </div>
    </div>
  );
}
