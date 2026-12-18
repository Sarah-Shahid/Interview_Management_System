import { useEffect, useState } from "react";
import { Link } from "react-router";
import { interviewsApi } from "@/api/interviews";
import type { InterviewDetail, InterviewStatus } from "@/api/types";
import { ApiError } from "@/api/client";
import { PageHeader } from "@/components/PageHeader";
import { Button } from "@/components/Button";
import { Select } from "@/components/FormField";
import { StatusBadge } from "@/components/StatusBadge";
import { EmptyState, ErrorState, LoadingState } from "@/components/States";

export function InterviewsPage() {
  const [status, setStatus] = useState<InterviewStatus | "">("");
  const [items, setItems] = useState<InterviewDetail[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  function load() {
    setError(null);
    interviewsApi
      .list(status ? { status } : {})
      .then((page) => setItems(page.items))
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not load interviews."));
  }

  useEffect(load, [status]);

  return (
    <div>
      <PageHeader
        title="Interviews"
        action={
          <Link to="/interviews/new">
            <Button variant="primary">New interview</Button>
          </Link>
        }
      />
      <Select
        value={status}
        onChange={(e) => setStatus(e.target.value as InterviewStatus | "")}
        className="mb-4 max-w-xs"
      >
        <option value="">All statuses</option>
        <option>Scheduled</option>
        <option>In Progress</option>
        <option>Completed</option>
        <option>Cancelled</option>
      </Select>

      {error && <ErrorState message={error} onRetry={load} />}
      {!error && items === null && <LoadingState />}
      {!error && items?.length === 0 && <EmptyState message="No interviews found." />}
      {!error && items && items.length > 0 && (
        <table className="w-full text-sm border border-border rounded-md overflow-hidden">
          <thead className="bg-page text-left">
            <tr>
              <th className="p-2">Candidate</th>
              <th className="p-2">Role</th>
              <th className="p-2">Tech stacks</th>
              <th className="p-2">Status</th>
            </tr>
          </thead>
          <tbody>
            {items.map((interview) => (
              <tr key={interview.id} className="border-t border-border">
                <td className="p-2">
                  <Link to={`/interviews/${interview.id}`} className="text-primary hover:underline">
                    {interview.candidate_name}
                  </Link>
                </td>
                <td className="p-2">{interview.role}</td>
                <td className="p-2">{interview.tech_stacks.join(", ")}</td>
                <td className="p-2">
                  <StatusBadge status={interview.status} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
