import { useEffect, useState } from "react";
import { settingsApi } from "@/api/settings";
import type { Settings } from "@/api/types";
import { ApiError } from "@/api/client";
import { PageHeader } from "@/components/PageHeader";
import { Button } from "@/components/Button";
import { FormField, TextInput } from "@/components/FormField";
import { LoadingState } from "@/components/States";

export function SettingsPage() {
  const [settings, setSettings] = useState<Settings | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    settingsApi.get().then(setSettings);
  }, []);

  async function save() {
    if (!settings) return;
    setSaving(true);
    setError(null);
    try {
      const updated = await settingsApi.update({
        score_weights: settings.score_weights,
        freshness_window_days: settings.freshness_window_days,
      });
      setSettings(updated);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save settings.");
    } finally {
      setSaving(false);
    }
  }

  if (!settings) return <LoadingState />;

  const weightsSum =
    settings.score_weights.skill + settings.score_weights.difficulty + settings.score_weights.freshness;

  return (
    <div>
      <PageHeader title="Settings" />
      <div className="max-w-md">
        <h2 className="text-sm font-semibold mb-3">Recommendation score weights</h2>
        <div className="grid grid-cols-3 gap-3 mb-2">
          <FormField label="Skill">
            <TextInput
              type="number"
              step={0.05}
              value={settings.score_weights.skill}
              onChange={(e) =>
                setSettings({
                  ...settings,
                  score_weights: { ...settings.score_weights, skill: Number(e.target.value) },
                })
              }
            />
          </FormField>
          <FormField label="Difficulty">
            <TextInput
              type="number"
              step={0.05}
              value={settings.score_weights.difficulty}
              onChange={(e) =>
                setSettings({
                  ...settings,
                  score_weights: { ...settings.score_weights, difficulty: Number(e.target.value) },
                })
              }
            />
          </FormField>
          <FormField label="Freshness">
            <TextInput
              type="number"
              step={0.05}
              value={settings.score_weights.freshness}
              onChange={(e) =>
                setSettings({
                  ...settings,
                  score_weights: { ...settings.score_weights, freshness: Number(e.target.value) },
                })
              }
            />
          </FormField>
        </div>
        <p className={`text-sm mb-4 ${Math.round(weightsSum * 100) === 100 ? "text-text-secondary" : "text-danger"}`}>
          Sum: {weightsSum.toFixed(2)} (must equal 1.00)
        </p>

        <FormField label="Freshness window (days)">
          <TextInput
            type="number"
            min={0}
            value={settings.freshness_window_days}
            onChange={(e) => setSettings({ ...settings, freshness_window_days: Number(e.target.value) })}
          />
        </FormField>

        {error && <p className="text-sm text-danger mb-3">{error}</p>}
        <Button variant="primary" disabled={saving} onClick={save}>
          {saving ? "Saving..." : "Save settings"}
        </Button>
      </div>
    </div>
  );
}
