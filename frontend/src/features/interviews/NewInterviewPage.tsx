import { useEffect, useState, type FormEvent } from "react";
import { useNavigate, useSearchParams } from "react-router";
import { interviewsApi } from "@/api/interviews";
import { candidatesApi } from "@/api/candidates";
import type { CandidateSummary } from "@/api/types";
import { ApiError } from "@/api/client";
import { PageHeader } from "@/components/PageHeader";
import { Button } from "@/components/Button";
import { FormField, Select, TextInput } from "@/components/FormField";

export function NewInterviewPage() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const [candidates, setCandidates] = useState<CandidateSummary[]>([]);
  const [candidateId, setCandidateId] = useState(params.get("candidate_id") ?? "");
  const [role, setRole] = useState("");
  const [tagsText, setTagsText] = useState("");
  const [length, setLength] = useState(60);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    candidatesApi.list().then((page) => setCandidates(page.items));
  }, []);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setSaving(true);
    setError(null);
    try {
      const interview = await interviewsApi.create({
        candidate_id: Number(candidateId),
        role,
        tech_stacks: tagsText.split(",").map((t) => t.trim()).filter(Boolean),
        length_minutes: length,
      });
      navigate(`/interviews/${interview.id}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not create the interview.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div>
      <PageHeader title="New interview" />
      <form onSubmit={onSubmit} className="max-w-md">
        <FormField label="Candidate">
          <Select value={candidateId} onChange={(e) => setCandidateId(e.target.value)} required>
            <option value="">Select a candidate</option>
            {candidates.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name} ({c.yoe} YOE)
              </option>
            ))}
          </Select>
        </FormField>
        <FormField label="Role">
          <TextInput value={role} onChange={(e) => setRole(e.target.value)} required />
        </FormField>
        <FormField label="Tech stacks (comma separated)">
          <TextInput value={tagsText} onChange={(e) => setTagsText(e.target.value)} required />
        </FormField>
        <FormField label="Interview length (minutes)">
          <TextInput
            type="number"
            min={1}
            value={length}
            onChange={(e) => setLength(Number(e.target.value))}
            required
          />
        </FormField>
        {error && <p className="text-sm text-danger mb-3">{error}</p>}
        <Button type="submit" variant="primary" disabled={saving}>
          {saving ? "Creating..." : "Create interview"}
        </Button>
      </form>
    </div>
  );
}
