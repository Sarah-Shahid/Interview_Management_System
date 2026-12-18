const COLORS: Record<string, string> = {
  Scheduled: "text-text-secondary border-border",
  "In Progress": "text-primary border-primary",
  Completed: "text-success border-success",
  Cancelled: "text-danger border-danger",
  Pending: "text-text-secondary border-border",
  Asked: "text-success border-success",
  Skipped: "text-warning border-warning",
};

export function StatusBadge({ status }: { status: string }) {
  const style = COLORS[status] ?? "text-text-secondary border-border";
  return (
    <span className={`inline-block text-xs font-medium border rounded-sm px-2 py-0.5 ${style}`}>
      {status}
    </span>
  );
}
