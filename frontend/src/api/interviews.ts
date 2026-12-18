import { api } from "./client";
import type {
  InterviewDetail,
  InterviewQuestion,
  InterviewStatus,
  IqStatus,
  Page,
  RecommendationResult,
} from "./types";

export interface InterviewInput {
  candidate_id: number;
  role: string;
  tech_stacks: string[];
  length_minutes: number;
}

export interface InterviewFilters {
  status?: InterviewStatus;
  candidate_id?: number;
  page?: number;
  page_size?: number;
}

export const interviewsApi = {
  list: (filters: InterviewFilters = {}) => {
    const params = new URLSearchParams();
    Object.entries(filters).forEach(([key, value]) => {
      if (value !== undefined) params.set(key, String(value));
    });
    return api.get<Page<InterviewDetail>>(`/interviews?${params.toString()}`);
  },
  get: (id: number) => api.get<InterviewDetail>(`/interviews/${id}`),
  create: (data: InterviewInput) => api.post<InterviewDetail>("/interviews", data),
  update: (id: number, data: Partial<InterviewInput>) =>
    api.patch<InterviewDetail>(`/interviews/${id}`, data),
  recommend: (id: number) => api.post<RecommendationResult>(`/interviews/${id}/recommendations`),
  start: (id: number) => api.post<InterviewDetail>(`/interviews/${id}/start`),
  end: (id: number) => api.post<InterviewDetail>(`/interviews/${id}/end`),
  cancel: (id: number) => api.post<InterviewDetail>(`/interviews/${id}/cancel`),

  addQuestion: (id: number, data: { question_id?: number; adhoc_text?: string }) =>
    api.post<InterviewQuestion>(`/interviews/${id}/questions`, data),
  updateQuestion: (
    id: number,
    iqId: number,
    data: { status?: IqStatus; rating?: number | null; notes?: string | null },
    options?: { keepalive?: boolean },
  ) => api.patch<InterviewQuestion>(`/interviews/${id}/questions/${iqId}`, data, options),
  replaceQuestion: (id: number, iqId: number, questionId: number) =>
    api.put<InterviewQuestion>(`/interviews/${id}/questions/${iqId}/replacement`, {
      question_id: questionId,
    }),
  removeQuestion: (id: number, iqId: number) =>
    api.delete<void>(`/interviews/${id}/questions/${iqId}`),
  reorderQuestions: (id: number, ids: number[]) =>
    api.put<InterviewDetail>(`/interviews/${id}/questions/order`, { ids }),
};
