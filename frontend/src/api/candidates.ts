import { api } from "./client";
import type { Candidate, CandidateDetail, CandidateSummary, Page } from "./types";

export interface CandidateInput {
  name: string;
  yoe: number;
  notes?: string | null;
  resume_text?: string | null;
}

export const candidatesApi = {
  list: (search = "", page = 1, pageSize = 20) =>
    api.get<Page<CandidateSummary>>(
      `/candidates?search=${encodeURIComponent(search)}&page=${page}&page_size=${pageSize}`,
    ),
  get: (id: number) => api.get<CandidateDetail>(`/candidates/${id}`),
  create: (data: CandidateInput) => api.post<Candidate>("/candidates", data),
  update: (id: number, data: Partial<CandidateInput>) =>
    api.patch<Candidate>(`/candidates/${id}`, data),
};
