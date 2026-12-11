export default function OutageBanner({ outage }) {
  if (!outage) return null;
  return (
    <div className={`banner ${outage.status}`}>
      <div className="banner-top">
        <span className="status-dot" aria-hidden="true" />
        <strong>Outage status: {outage.status}</strong>
        {outage.reference && <span className="banner-ref">{outage.reference}</span>}
        {outage.update && <span className="banner-update">{outage.update}</span>}
        {outage.last_updated && <span className="banner-time">{outage.last_updated}</span>}
      </div>
      {(outage.warnings || []).map(w => <div className="banner-warning" key={w}>{w}</div>)}
    </div>
  );
}
