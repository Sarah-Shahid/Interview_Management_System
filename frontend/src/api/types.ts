export type Role = "Interviewer" | "Admin";

export interface User {
  id: number;
  name: string;
  email: string;
  role: Role;
  active: boolean;
}

export interface Me extends User {
  ai_enabled: boolean;
}

export interface CandidateSummary {
  id: number;
  name: string;
  yoe: number;
}

export interface Candidate {
  id: number;
  name: string;
  yoe: number;
  notes: string | null;
  resume_text: string | null;
}

export interface CandidateDetail extends Candidate {
  interviews: Interview[];
}

export type QuestionCategory = "Warm-up" | "Core Technical" | "Problem Solving" | "Wrap-up";
export type Difficulty = "Easy" | "Medium" | "Hard";

export interface Question {
  id: number;
  text: string;
  category: QuestionCategory;
  difficulty: Difficulty;
  min_yoe: number | null;
  max_yoe: number | null;
  expected_points: string | null;
  follow_ups: string | null;
  estimated_minutes: number;
  active: boolean;
  tags: string[];
  last_used_at: string | null;
}

export interface RecommendationReasons {
  matched_tags: string[];
  difficulty: Difficulty;
  estimated_minutes: number;
  freshness: number;
}

export type IqStatus = "Pending" | "Asked" | "Skipped";

export interface InterviewQuestion {
  id: number;
  interview_id: number;
  question_id: number | null;
  adhoc_text: string | null;
  order_no: number;
  status: IqStatus;
  rating: number | null;
  notes: string | null;
  question: Question | null;
  reasons: RecommendationReasons | null;
}

export type InterviewStatus = "Scheduled" | "In Progress" | "Completed" | "Cancelled";

export interface Interview {
  id: number;
  candidate_id: number;
  interviewer_id: number;
  role: string;
  tech_stacks: string[];
  length_minutes: number;
  status: InterviewStatus;
  start_time: string | null;
  end_time: string | null;
  candidate_name: string;
  interviewer_name: string;
}

export interface InterviewDetail extends Interview {
  questions: InterviewQuestion[];
  total_minutes: number;
}

export interface RecommendationResult {
  interview: InterviewDetail;
  scores: Record<number, number>;
  shortage: boolean;
}

export interface Feedback {
  id: number;
  interview_id: number;
  skill_ratings: Record<string, number>;
  strengths: string[];
  gaps: string[];
  overall_rating: number | null;
  final_text: string | null;
  ai_assisted: boolean;
}

export interface ScoreWeights {
  skill: number;
  difficulty: number;
  freshness: number;
}

export interface Settings {
  score_weights: ScoreWeights;
  freshness_window_days: number;
  ai_enabled: boolean;
}

export interface Page<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}

export interface RejectedRow {
  row: number;
  reason: string;
}

export interface CsvImportResult {
  imported: number;
  rejected: RejectedRow[];
}
