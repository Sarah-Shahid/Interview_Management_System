export function PageHeader({ title, action }: { title: string; action?: ReactNode }) {
  return (
    <div className="mb-6">
      <div className="flex items-center justify-between">
        <h1 className="text-3xl font-bold tracking-tight text-text">{title}</h1>
        {action}
      </div>
      <div className="bar" />
    </div>
  );
}