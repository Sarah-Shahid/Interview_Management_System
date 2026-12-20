import { useEffect, useState } from "react";
import { interviewsApi } from "@/api/interviews";
import type { InterviewDetail, InterviewQuestion, IqStatus } from "@/api/types";
import { ApiError } from "@/api/client";
import { Button } from "@/components/Button";
import { TextArea } from "@/components/FormField";
import { useAutosave } from "@/hooks/useAutosave";

function useElapsedMinutes(startTime: string | null): number {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const id = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(id);
  }, []);
  if (!startTime) return 0;
  return Math.floor((now - new Date(startTime).getTime()) / 60000);
}

export function LiveSessionView({
  interview,
  onChanged,
}: {
  interview: InterviewDetail;
  onChanged: (updated: InterviewDetail) => void;
}) {
  const [index, setIndex] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [ending, setEnding] = useState(false);
  const questions = interview.questions;
  const current: InterviewQuestion | undefined = questions[index];
  const elapsed = useElapsedMinutes(interview.start_time);

  const [draft, setDraft] = useState({
    status: current?.status ?? "Pending",
    rating: current?.rating ?? null,
    notes: current?.notes ?? "",
  });

  useEffect(() => {
    if (current) {
      setDraft({ status: current.status, rating: current.rating, notes: current.notes ?? "" });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [current?.id]);

  const { status: saveStatus, flush } = useAutosave(draft, async (value) => {
    if (!current) return;
    await interviewsApi.updateQuestion(
      interview.id,
      current.id,
      { status: value.status as IqStatus, rating: value.rating, notes: value.notes },
      { keepalive: true },
    );
  });

  async function goTo(nextIndex: number) {
    await flush();
    setIndex(nextIndex);
  }

  async function endInterview() {
    await flush();
    setEnding(true);
    setError(null);
    try {
      onChanged(await interviewsApi.end(interview.id));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not end the interview.");
    } finally {
      setEnding(false);
    }
  }

  if (!current) {
    return <p className="text-sm text-text-secondary">This interview has no questions.</p>;
  }

  const askedOrSkipped = questions.filter((q) => q.status !== "Pending").length;

  return (
    <div>
      <div className="flex items-center justify-between mb-4 text-sm text-text-secondary">
        <div className="prog-track mb-4">
        <div className="prog-fill" style={{ width: `${(askedOrSkipped / questions.length) * 100}%` }} />
      </div>
        <span>
          Question {index + 1} of {questions.length} - {askedOrSkipped} covered
        </span>
        <span>
          {elapsed} / {interview.length_minutes} min - {saveStatus === "saving" ? "Saving" : saveStatus === "saved" ? "Saved" : saveStatus === "error" ? "Not saved" : ""}
        </span>
      </div>

      <div className="bg-surface border border-border rounded-md p-4 mb-4">
        <p className="text-base mb-2">{current.question?.text ?? current.adhoc_text}</p>
        {current.question?.expected_points && (
          <p className="text-sm text-text-secondary mb-1">
            Expected points: {current.question.expected_points}
          </p>
        )}
        {current.question?.follow_ups && (
          <p className="text-sm text-text-secondary">Follow-ups: {current.question.follow_ups}</p>
        )}
      </div>

      <div className="flex gap-2 mb-4">
        <Button
          variant={draft.status === "Asked" ? "primary" : "secondary"}
          onClick={() => setDraft({ ...draft, status: "Asked" })}
        >
          Asked
        </Button>
        <Button
          variant={draft.status === "Skipped" ? "primary" : "secondary"}
          onClick={() => setDraft({ ...draft, status: "Skipped", rating: null })}
        >
          Skipped
        </Button>
      </div>

      {draft.status === "Asked" && (
        <div className="flex gap-2 mb-4">
          {[1, 2, 3, 4, 5].map((n) => (
            <Button
              key={n}
              variant={draft.rating === n ? "primary" : "secondary"}
              onClick={() => setDraft({ ...draft, rating: n })}
            >
              {n}
            </Button>
          ))}
        </div>
      )}

      <TextArea
        placeholder="Notes"
        value={draft.notes}
        onChange={(e) => setDraft({ ...draft, notes: e.target.value })}
        className="mb-4"
      />

      {error && <p className="text-sm text-danger mb-3">{error}</p>}

      <div className="flex justify-between">
        <div className="flex gap-2">
          <Button variant="secondary" disabled={index === 0} onClick={() => goTo(index - 1)}>
            Previous
          </Button>
          <Button
            variant="secondary"
            disabled={index === questions.length - 1}
            onClick={() => goTo(index + 1)}
          >
            Next
          </Button>
        </div>
        <Button
          variant="danger"
          disabled={ending || saveStatus === "saving"}
          onClick={endInterview}
        >
          {ending ? "Ending..." : "End interview"}
        </Button>
      </div>
    </div>
  );
}
