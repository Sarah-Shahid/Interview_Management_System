import { useState } from "react";
import { interviewsApi } from "@/api/interviews";
import type { InterviewDetail } from "@/api/types";
import { ApiError } from "@/api/client";
import { Button } from "@/components/Button";
import { TextInput } from "@/components/FormField";
import { EmptyState } from "@/components/States";

export function InterviewSetupView({
  interview,
  onChanged,
}: {
  interview: InterviewDetail;
  onChanged: (updated: InterviewDetail) => void;
}) {
  const [adhocText, setAdhocText] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function run(action: () => Promise<InterviewDetail | void>) {
    setBusy(true);
    setError(null);
    try {
      const updated = await action();
      if (updated) onChanged(updated);
      else onChanged(await interviewsApi.get(interview.id));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "That action could not be completed.");
    } finally {
      setBusy(false);
    }
  }

  function moveUp(index: number) {
    if (index === 0) return;
    const ids = interview.questions.map((q) => q.id);
    [ids[index - 1], ids[index]] = [ids[index], ids[index - 1]];
    run(() => interviewsApi.reorderQuestions(interview.id, ids));
  }

  function moveDown(index: number) {
    if (index === interview.questions.length - 1) return;
    const ids = interview.questions.map((q) => q.id);
    [ids[index], ids[index + 1]] = [ids[index + 1], ids[index]];
    run(() => interviewsApi.reorderQuestions(interview.id, ids));
  }

  const canStart = interview.questions.length > 0;

  return (
    <div>
      <div className="flex items-center justify-between mb-4">
        <p className="text-sm text-text-secondary">
          Total: {interview.total_minutes} / {interview.length_minutes} minutes
        </p>
        <div className="flex gap-2">
          <Button
            variant="secondary"
            disabled={busy}
            onClick={() => run(() => interviewsApi.recommend(interview.id).then((r) => r.interview))}
          >
            Generate recommendations
          </Button>
          <Button
            variant="primary"
            disabled={busy || !canStart}
            onClick={() => run(() => interviewsApi.start(interview.id))}
          >
            Start interview
          </Button>
        </div>
      </div>

      {error && <p className="text-sm text-danger mb-3">{error}</p>}

      {interview.questions.length === 0 ? (
        <EmptyState message="No questions yet. Generate recommendations or add one below." />
      ) : (
        <ul className="divide-y divide-border border border-border rounded-md mb-4">
          {interview.questions.map((iq, index) => (
            <li key={iq.id} className="p-3 flex items-start justify-between gap-3">
              <div>
                <p className="text-sm">{iq.question?.text ?? iq.adhoc_text}</p>
                {iq.reasons && (
                  <p className="text-xs text-text-secondary">
                    Tags: {iq.reasons.matched_tags.join(", ") || "generic"} - {iq.reasons.difficulty} -
                    {" "}
                    {iq.reasons.estimated_minutes} min
                  </p>
                )}
              </div>
              <div className="flex gap-1 shrink-0">
                <Button variant="secondary" onClick={() => moveUp(index)} disabled={busy}>
                  Up
                </Button>
                <Button variant="secondary" onClick={() => moveDown(index)} disabled={busy}>
                  Down
                </Button>
                <Button
                  variant="danger"
                  disabled={busy}
                  onClick={() => run(() => interviewsApi.removeQuestion(interview.id, iq.id))}
                >
                  Remove
                </Button>
              </div>
            </li>
          ))}
        </ul>
      )}

      <div className="flex gap-2 max-w-lg">
        <TextInput
          placeholder="Add a one-off question"
          value={adhocText}
          onChange={(e) => setAdhocText(e.target.value)}
        />
        <Button
          variant="secondary"
          disabled={busy || !adhocText.trim()}
          onClick={() =>
            run(() =>
              interviewsApi.addQuestion(interview.id, { adhoc_text: adhocText }).then(() => {
                setAdhocText("");
              }),
            )
          }
        >
          Add
        </Button>
      </div>
    </div>
  );
}
