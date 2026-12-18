import { api } from "./client";
import type { CsvImportResult, Difficulty, Page, Question, QuestionCategory } from "./types";

export interface QuestionFilters {
  search?: string;
  tag?: string;
  category?: QuestionCategory;
  difficulty?: Difficulty;
  yoe?: number;
  active?: boolean;
  page?: number;
  page_size?: number;
}

export interface QuestionInput {
  text: string;
  category: QuestionCategory;
  difficulty: Difficulty;
  min_yoe: number;
  max_yoe: number;
  tags: string[];
  expected_points: string | null;
  follow_ups: string | null;
  estimated_minutes: number;
}

function toQuery(filters: QuestionFilters): string {
  const params = new URLSearchParams();
  Object.entries(filters).forEach(([key, value]) => {
    if (value !== undefined && value !== "") params.set(key, String(value));
  });
  return params.toString();
}

export const questionsApi = {
  list: (filters: QuestionFilters = {}) =>
    api.get<Page<Question>>(`/questions?${toQuery(filters)}`),
  get: (id: number) => api.get<Question>(`/questions/${id}`),
  create: (data: QuestionInput) => api.post<Question>("/questions", data),
  update: (id: number, data: Partial<QuestionInput> & { active?: boolean }) =>
    api.patch<Question>(`/questions/${id}`, data),
  importCsv: (file: File) => {
    const form = new FormData();
    form.set("file", file);
    return api.postForm<CsvImportResult>("/questions/import", form);
  },
};
