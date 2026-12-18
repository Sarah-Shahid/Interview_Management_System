import { api } from "./client";
import type { Feedback } from "./types";

export interface FeedbackInput {
  strengths: string[];
  gaps: string[];
  overall_rating: number;
  final_text: string;
  ai_assisted: boolean;
}

export const feedbackApi = {
  get: (interviewId: number) => api.get<Feedback>(`/interviews/${interviewId}/feedback`),
  save: (interviewId: number, data: FeedbackInput) =>
    api.put<Feedback>(`/interviews/${interviewId}/feedback`, data),
  pdfUrl: (interviewId: number) => `/api/v1/interviews/${interviewId}/feedback/pdf`,
};
