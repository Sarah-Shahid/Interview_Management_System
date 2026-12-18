import { useState, type FormEvent } from "react";
import { candidatesApi, type CandidateInput } from "@/api/candidates";
import { ApiError } from "@/api/client";
import { Modal } from "@/components/Modal";
import { Button } from "@/components/Button";
import { FormField, TextArea, TextInput } from "@/components/FormField";

export function CandidateForm({ onClose, onSaved }: { onClose: () => void; onSaved: () => void }) {
  const [form, setForm] = useState<CandidateInput>({ name: "", yoe: 0, notes: "", resume_text: "" });
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await candidatesApi.create(form);
      onSaved();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save the candidate.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <Modal title="Add candidate" onClose={onClose}>
      <form onSubmit={onSubmit}>
        <FormField label="Name">
          <TextInput value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required />
        </FormField>
        <FormField label="Years of experience">
          <TextInput
            type="number"
            min={0}
            value={form.yoe}
            onChange={(e) => setForm({ ...form, yoe: Number(e.target.value) })}
            required
          />
        </FormField>
        <FormField label="Notes">
          <TextArea value={form.notes ?? ""} onChange={(e) => setForm({ ...form, notes: e.target.value })} />
        </FormField>
        <FormField label="Resume text (optional)">
          <TextArea
            value={form.resume_text ?? ""}
            onChange={(e) => setForm({ ...form, resume_text: e.target.value })}
          />
        </FormField>
        {error && <p className="text-sm text-danger mb-3">{error}</p>}
        <div className="flex justify-end gap-2">
          <Button type="button" variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" variant="primary" disabled={saving}>
            {saving ? "Saving..." : "Save candidate"}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
