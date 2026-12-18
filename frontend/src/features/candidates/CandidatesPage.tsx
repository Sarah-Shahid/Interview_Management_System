import { useEffect, useState } from "react";
import { Link } from "react-router";
import { candidatesApi } from "@/api/candidates";
import type { CandidateSummary } from "@/api/types";
import { ApiError } from "@/api/client";
import { PageHeader } from "@/components/PageHeader";
import { Button } from "@/components/Button";
import { TextInput } from "@/components/FormField";
import { EmptyState, ErrorState, LoadingState } from "@/components/States";
import { CandidateForm } from "./CandidateForm";

export function CandidatesPage() {
  const [search, setSearch] = useState("");
  const [items, setItems] = useState<CandidateSummary[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [showForm, setShowForm] = useState(false);

  function load() {
    setError(null);
    candidatesApi
      .list(search)
      .then((page) => setItems(page.items))
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not load candidates."));
  }

  useEffect(load, [search]);

  return (
    <div>
      <PageHeader
        title="Candidates"
        action={
          <Button variant="primary" onClick={() => setShowForm(true)}>
            Add candidate
          </Button>
        }
      />
      <TextInput
        placeholder="Search candidates"
        value={search}
        onChange={(e) => setSearch(e.target.value)}
        className="mb-4 max-w-sm"
      />

      {error && <ErrorState message={error} onRetry={load} />}
      {!error && items === null && <LoadingState />}
      {!error && items?.length === 0 && <EmptyState message="No candidates yet." />}
      {!error && items && items.length > 0 && (
        <table className="w-full text-sm border border-border rounded-md overflow-hidden">
          <thead className="bg-page text-left">
            <tr>
              <th className="p-2">Name</th>
              <th className="p-2">Years of experience</th>
            </tr>
          </thead>
          <tbody>
            {items.map((c) => (
              <tr key={c.id} className="border-t border-border">
                <td className="p-2">
                  <Link to={`/candidates/${c.id}`} className="text-primary hover:underline">
                    {c.name}
                  </Link>
                </td>
                <td className="p-2">{c.yoe}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      {showForm && (
        <CandidateForm
          onClose={() => setShowForm(false)}
          onSaved={() => {
            setShowForm(false);
            load();
          }}
        />
      )}
    </div>
  );
}
