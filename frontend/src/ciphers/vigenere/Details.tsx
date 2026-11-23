export default function Details({ details }: { details: { key?: string } }) {
  if (!details?.key) return null;
  return <div><h3>Cleaned keyword</h3><p className="mono">{details.key}</p><p className="muted">The key repeats over message letters. Spaces and punctuation do not use a key letter.</p></div>;
}
