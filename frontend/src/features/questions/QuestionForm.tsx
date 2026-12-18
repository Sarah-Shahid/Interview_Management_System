import { useState, type FormEvent } from "react";
import { questionsApi, type QuestionInput } from "@/api/questions";
import { ApiError } from "@/api/client";
import { Modal } from "@/components/Modal";
import { Button } from "@/components/Button";
import { FormField, Select, TextArea, TextInput } from "@/components/FormField";

const EMPTY: QuestionInput = {
  text: "",
  category: "Core Technical",
  difficulty: "Medium",
  min_yoe: 0,
  max_yoe: 10,
  tags: [],
  expected_points: "",
  follow_ups: "",
  estimated_minutes: 10,
};

export function QuestionForm({ onClose, onSaved }: { onClose: () => void; onSaved: () => void }) {
  const [form, setForm] = useState<QuestionInput>(EMPTY);
  const [tagsText, setTagsText] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setSaving(true);
    setError(null);
    try {
      const tags = tagsText
        .split(",")
        .map((t) => t.trim())
        .filter(Boolean);
      await questionsApi.create({ ...form, tags });
      onSaved();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save the question.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <Modal title="Add question" onClose={onClose}>
      <form onSubmit={onSubmit}>
        <FormField label="Question text">
          <TextArea
            value={form.text}
            onChange={(e) => setForm({ ...form, text: e.target.value })}
            required
          />
        </FormField>
        <div className="grid grid-cols-2 gap-4">
          <FormField label="Category">
            <Select
              value={form.category}
              onChange={(e) => setForm({ ...form, category: e.target.value as QuestionInput["category"] })}
            >
              <option>Warm-up</option>
              <option>Core Technical</option>
              <option>Problem Solving</option>
              <option>Wrap-up</option>
            </Select>
          </FormField>
          <FormField label="Difficulty">
            <Select
              value={form.difficulty}
              onChange={(e) => setForm({ ...form, difficulty: e.target.value as QuestionInput["difficulty"] })}
            >
              <option>Easy</option>
              <option>Medium</option>
              <option>Hard</option>
            </Select>
          </FormField>
          <FormField label="Minimum YOE">
            <TextInput
              type="number"
              value={form.min_yoe}
              onChange={(e) => setForm({ ...form, min_yoe: Number(e.target.value) })}
            />
          </FormField>
          <FormField label="Maximum YOE">
            <TextInput
              type="number"
              value={form.max_yoe}
              onChange={(e) => setForm({ ...form, max_yoe: Number(e.target.value) })}
            />
          </FormField>
          <FormField label="Estimated minutes">
            <TextInput
              type="number"
              value={form.estimated_minutes}
              onChange={(e) => setForm({ ...form, estimated_minutes: Number(e.target.value) })}
            />
          </FormField>
          <FormField label="Tags (comma separated, blank for generic)">
            <TextInput value={tagsText} onChange={(e) => setTagsText(e.target.value)} />
          </FormField>
        </div>
        <FormField label="Expected answer points">
          <TextArea
            value={form.expected_points ?? ""}
            onChange={(e) => setForm({ ...form, expected_points: e.target.value })}
          />
        </FormField>
        <FormField label="Follow-up questions">
          <TextArea
            value={form.follow_ups ?? ""}
            onChange={(e) => setForm({ ...form, follow_ups: e.target.value })}
          />
        </FormField>
        {error && <p className="text-sm text-danger mb-3">{error}</p>}
        <div className="flex justify-end gap-2">
          <Button type="button" variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" variant="primary" disabled={saving}>
            {saving ? "Saving..." : "Save question"}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
