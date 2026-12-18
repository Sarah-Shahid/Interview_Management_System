import { useState } from "react";
import { questionsApi } from "@/api/questions";
import type { CsvImportResult } from "@/api/types";
import { ApiError } from "@/api/client";
import { Modal } from "@/components/Modal";
import { Button } from "@/components/Button";

export function CsvImportDialog({
  onClose,
  onImported,
}: {
  onClose: () => void;
  onImported: () => void;
}) {
  const [file, setFile] = useState<File | null>(null);
  const [result, setResult] = useState<CsvImportResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [importing, setImporting] = useState(false);

  async function doImport() {
    if (!file) return;
    setImporting(true);
    setError(null);
    try {
      const outcome = await questionsApi.importCsv(file);
      setResult(outcome);
      if (outcome.rejected.length === 0) onImported();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not import the file.");
    } finally {
      setImporting(false);
    }
  }

  return (
    <Modal title="Import questions from CSV" onClose={onClose}>
      <p className="text-sm text-text-secondary mb-3">
        Header row: text,category,difficulty,min_yoe,max_yoe,tags,expected_points,follow_ups,estimated_minutes
      </p>
      <input
        type="file"
        accept=".csv"
        onChange={(e) => setFile(e.target.files?.[0] ?? null)}
        className="mb-4 text-sm"
      />
      {error && <p className="text-sm text-danger mb-3">{error}</p>}
      {result && (
        <div className="mb-4 text-sm">
          <p className="text-success mb-2">Imported {result.imported} question(s).</p>
          {result.rejected.length > 0 && (
            <ul className="list-disc pl-5 text-danger">
              {result.rejected.map((row) => (
                <li key={row.row}>
                  Row {row.row}: {row.reason}
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
      <div className="flex justify-end gap-2">
        <Button variant="secondary" onClick={result ? onImported : onClose}>
          {result ? "Done" : "Cancel"}
        </Button>
        {!result && (
          <Button variant="primary" onClick={doImport} disabled={!file || importing}>
            {importing ? "Importing..." : "Import"}
          </Button>
        )}
      </div>
    </Modal>
  );
}
