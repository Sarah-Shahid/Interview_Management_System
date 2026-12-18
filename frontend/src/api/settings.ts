import { api } from "./client";
import type { ScoreWeights, Settings } from "./types";

export interface SettingsInput {
  score_weights?: ScoreWeights;
  freshness_window_days?: number;
  ai_enabled?: boolean;
}

export const settingsApi = {
  get: () => api.get<Settings>("/settings"),
  update: (data: SettingsInput) => api.patch<Settings>("/settings", data),
};
