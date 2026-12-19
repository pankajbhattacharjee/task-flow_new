export default function StatusBadge({ value }) {
  const className = value.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/-$/, "");
  return <span className={`status-badge badge-${className}`}>{value}</span>;
}
