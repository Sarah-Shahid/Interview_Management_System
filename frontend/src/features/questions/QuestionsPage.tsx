import { useEffect, useState } from "react";
import { questionsApi } from "@/api/questions";
import type { Question } from "@/api/types";
import { ApiError } from "@/api/client";
import { PageHeader } from "@/components/PageHeader";
import { Button } from "@/components/Button";
import { TextInput } from "@/components/FormField";
import { EmptyState, ErrorState, LoadingState } from "@/components/States";
import { useAuth } from "@/features/auth/AuthContext";
import { QuestionForm } from "./QuestionForm";
import { CsvImportDialog } from "./CsvImportDialog";

export function QuestionsPage() {
  const { user } = useAuth();
  const [search, setSearch] = useState("");
  const [items, setItems] = useState<Question[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [showForm, setShowForm] = useState(false);
  const [showImport, setShowImport] = useState(false);

  function load() {
    setError(null);
    questionsApi
      .list({ search, page_size: 1000 })
      .then((page) => setItems(page.items))
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not load questions."));
  }

  useEffect(load, [search]);

  return (
    <div>
      <PageHeader
        title="Question bank"
        action={
          <div className="flex gap-2">
            {user?.role === "Admin" && (
              <Button variant="secondary" onClick={() => setShowImport(true)}>
                Import CSV
              </Button>
            )}
            <Button variant="primary" onClick={() => setShowForm(true)}>
              Add question
            </Button>
          </div>
        }
      />
      <TextInput
        placeholder="Search questions"
        value={search}
        onChange={(e) => setSearch(e.target.value)}
        className="mb-4 max-w-sm"
      />

      {error && <ErrorState message={error} onRetry={load} />}
      {!error && items === null && <LoadingState />}
      {!error && items?.length === 0 && <EmptyState message="No questions match your filters." />}
      {!error && items && items.length > 0 && (
        <table className="w-full text-sm border border-border rounded-md overflow-hidden">
          <thead className="bg-page text-left">
            <tr>
              <th className="p-2">Text</th>
              <th className="p-2">Category</th>
              <th className="p-2">Difficulty</th>
              <th className="p-2">Tags</th>
              <th className="p-2">Minutes</th>
              <th className="p-2">Active</th>
            </tr>
          </thead>
          <tbody>
            {items.map((q) => (
              <tr key={q.id} className="border-t border-border">
                <td className="p-2 max-w-md truncate">{q.text}</td>
                <td className="p-2">{q.category}</td>
                <td className="p-2">{q.difficulty}</td>
                <td className="p-2">{q.tags.join(", ") || "Generic"}</td>
                <td className="p-2">{q.estimated_minutes}</td>
                <td className="p-2">{q.active ? "Yes" : "No"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      {showForm && (
        <QuestionForm
          onClose={() => setShowForm(false)}
          onSaved={() => {
            setShowForm(false);
            load();
          }}
        />
      )}
      {showImport && (
        <CsvImportDialog
          onClose={() => setShowImport(false)}
          onImported={() => {
            setShowImport(false);
            load();
          }}
        />
      )}
    </div>
  );
}
