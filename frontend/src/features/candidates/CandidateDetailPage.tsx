import { useEffect, useState } from "react";
import { Link, useParams } from "react-router";
import { candidatesApi } from "@/api/candidates";
import type { CandidateDetail } from "@/api/types";
import { ApiError } from "@/api/client";
import { PageHeader } from "@/components/PageHeader";
import { Button } from "@/components/Button";
import { StatusBadge } from "@/components/StatusBadge";
import { EmptyState, ErrorState, LoadingState } from "@/components/States";

export function CandidateDetailPage() {
  const { id } = useParams();
  const candidateId = Number(id);
  const [candidate, setCandidate] = useState<CandidateDetail | null>(null);
  const [error, setError] = useState<string | null>(null);

  function load() {
    setError(null);
    candidatesApi
      .get(candidateId)
      .then(setCandidate)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not load candidate."));
  }

  useEffect(load, [candidateId]);

  if (error) return <ErrorState message={error} onRetry={load} />;
  if (!candidate) return <LoadingState />;

  return (
    <div>
      <PageHeader
        title={candidate.name}
        action={
          <Link to={`/interviews/new?candidate_id=${candidate.id}`}>
            <Button variant="primary">New interview</Button>
          </Link>
        }
      />
      <div className="bg-surface border border-border rounded-md p-4 mb-6 max-w-md">
        <p className="text-sm mb-1">
          <span className="text-text-secondary">Years of experience:</span> {candidate.yoe}
        </p>
        {candidate.notes && <p className="text-sm mb-1">{candidate.notes}</p>}
        {candidate.resume_text && (
          <p className="text-sm text-text-secondary whitespace-pre-wrap">{candidate.resume_text}</p>
        )}
      </div>

      <h2 className="text-sm font-semibold text-text-secondary mb-2">Interviews</h2>
      {candidate.interviews.length === 0 ? (
        <EmptyState message="No interviews yet for this candidate." />
      ) : (
        <ul className="divide-y divide-border border border-border rounded-md">
          {candidate.interviews.map((interview) => (
            <li key={interview.id} className="p-3 flex items-center justify-between">
              <div>
                <Link to={`/interviews/${interview.id}`} className="text-primary hover:underline">
                  {interview.role}
                </Link>
                <p className="text-xs text-text-secondary">{interview.tech_stacks.join(", ")}</p>
              </div>
              <StatusBadge status={interview.status} />
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
