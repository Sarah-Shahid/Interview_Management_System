import { useEffect, useState } from "react";
import { feedbackApi } from "@/api/feedback";
import type { Feedback, InterviewDetail } from "@/api/types";
import { ApiError } from "@/api/client";
import { Button } from "@/components/Button";
import { FormField, TextArea } from "@/components/FormField";
import { LoadingState } from "@/components/States";

export function FeedbackView({ interview }: { interview: InterviewDetail }) {
  const [feedback, setFeedback] = useState<Feedback | null>(null);
  const [strengthsText, setStrengthsText] = useState("");
  const [gapsText, setGapsText] = useState("");
  const [finalText, setFinalText] = useState("");
  const [overallRating, setOverallRating] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [savedOnce, setSavedOnce] = useState(false);

  function load() {
    feedbackApi.get(interview.id).then((data) => {
      setFeedback(data);
      setStrengthsText(data.strengths.join("\n"));
      setGapsText(data.gaps.join("\n"));
      setFinalText(data.final_text ?? "");
      setOverallRating(data.overall_rating);
      setSavedOnce(data.overall_rating !== null);
    });
  }

  useEffect(load, [interview.id]);

  async function save() {
    if (overallRating === null) {
      setError("Choose an overall rating before saving.");
      return;
    }
    setSaving(true);
    setError(null);
    try {
      await feedbackApi.save(interview.id, {
        strengths: strengthsText.split("\n").map((s) => s.trim()).filter(Boolean),
        gaps: gapsText.split("\n").map((s) => s.trim()).filter(Boolean),
        overall_rating: overallRating,
        final_text: finalText,
        ai_assisted: false,
      });
      setSavedOnce(true);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save the feedback report.");
    } finally {
      setSaving(false);
    }
  }

  if (!feedback) return <LoadingState label="Loading feedback report..." />;

  return (
    <div>
      <div className="bg-surface border border-border rounded-md p-4 mb-4">
        <h2 className="text-sm font-semibold mb-2">Skill ratings</h2>
        <ul className="text-sm text-text-secondary">
          {Object.entries(feedback.skill_ratings).map(([skill, rating]) => (
            <li key={skill}>
              {skill}: {rating}
            </li>
          ))}
        </ul>
      </div>

      <FormField label="Strengths (one per line)">
        <TextArea value={strengthsText} onChange={(e) => setStrengthsText(e.target.value)} />
      </FormField>
      <FormField label="Gaps (one per line)">
        <TextArea value={gapsText} onChange={(e) => setGapsText(e.target.value)} />
      </FormField>
      <FormField label="Report text">
        <TextArea
          rows={8}
          value={finalText}
          onChange={(e) => setFinalText(e.target.value)}
        />
      </FormField>

      <div className="flex gap-2 mb-4">
        {[1, 2, 3, 4, 5].map((n) => (
          <Button
            key={n}
            variant={overallRating === n ? "primary" : "secondary"}
            onClick={() => setOverallRating(n)}
          >
            {n}
          </Button>
        ))}
      </div>

      {error && <p className="text-sm text-danger mb-3">{error}</p>}

      <div className="flex gap-2">
        <Button variant="primary" disabled={saving} onClick={save}>
          {saving ? "Saving..." : "Save as final"}
        </Button>
        {savedOnce && (
          <a href={feedbackApi.pdfUrl(interview.id)} target="_blank" rel="noreferrer">
            <Button variant="secondary">Export PDF</Button>
          </a>
        )}
      </div>
    </div>
  );
}
