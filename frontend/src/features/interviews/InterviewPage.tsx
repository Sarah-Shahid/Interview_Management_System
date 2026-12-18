import { useEffect, useState } from "react";
import { useParams } from "react-router";
import { interviewsApi } from "@/api/interviews";
import type { InterviewDetail } from "@/api/types";
import { ApiError } from "@/api/client";
import { PageHeader } from "@/components/PageHeader";
import { StatusBadge } from "@/components/StatusBadge";
import { Button } from "@/components/Button";
import { ErrorState, LoadingState } from "@/components/States";
import { InterviewSetupView } from "./InterviewSetupView";
import { LiveSessionView } from "@/features/session/LiveSessionView";
import { FeedbackView } from "@/features/feedback/FeedbackView";

export function InterviewPage() {
  const { id } = useParams();
  const interviewId = Number(id);
  const [interview, setInterview] = useState<InterviewDetail | null>(null);
  const [error, setError] = useState<string | null>(null);

  function load() {
    setError(null);
    interviewsApi
      .get(interviewId)
      .then(setInterview)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not load interview."));
  }

  useEffect(load, [interviewId]);

  if (error) return <ErrorState message={error} onRetry={load} />;
  if (!interview) return <LoadingState />;

  return (
    <div>
      <PageHeader
        title={`${interview.role} - ${interview.candidate_name}`}
        action={
          <div className="flex items-center gap-3">
            <StatusBadge status={interview.status} />
            {interview.status === "Scheduled" && (
              <Button variant="danger" onClick={() => interviewsApi.cancel(interview.id).then(load)}>
                Cancel interview
              </Button>
            )}
          </div>
        }
      />

      {interview.status === "Scheduled" && (
        <InterviewSetupView interview={interview} onChanged={setInterview} />
      )}
      {interview.status === "In Progress" && (
        <LiveSessionView interview={interview} onChanged={setInterview} />
      )}
      {interview.status === "Completed" && <FeedbackView interview={interview} />}
      {interview.status === "Cancelled" && (
        <p className="text-sm text-text-secondary">This interview was cancelled.</p>
      )}
    </div>
  );
}
