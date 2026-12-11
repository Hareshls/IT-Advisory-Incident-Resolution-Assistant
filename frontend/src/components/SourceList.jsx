export default function SourceList({ step }) {
  return step?.source ? <p className="source">Source: IT guide, {step.source}</p> : null;
}
