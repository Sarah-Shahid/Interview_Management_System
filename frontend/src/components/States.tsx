import type { ReactNode } from "react";
import { Button } from "./Button";

export function LoadingState({ label = "Loading..." }: { label?: string }) {
  return <p className="text-sm text-text-secondary py-6">{label}</p>;
}

export function EmptyState({ message, action }: { message: string; action?: ReactNode }) {
  return (
    <div className="text-center py-10 border border-dashed border-border rounded-md">
      <p className="text-sm text-text-secondary mb-3">{message}</p>
      {action}
    </div>
  );
}

export function ErrorState({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div className="border border-border rounded-md p-4 bg-surface">
      <p className="text-sm text-danger mb-2">{message}</p>
      {onRetry && (
        <Button variant="secondary" onClick={onRetry}>
          Retry
        </Button>
      )}
    </div>
  );
}
