export type InterviewDifficulty =
  | "easy"
  | "medium"
  | "hard";

export type InterviewStatus =
  | "created"
  | "in_progress"
  | "completed";

export interface Evaluation {
  score: number;
  strengths: string[];
  weaknesses: string[];
  suggestion: string;
}

export interface InterviewQuestion {
  question_id: string;
  content: string;
  topic: string;
}

export interface InterviewTurn {
  question: InterviewQuestion;
  answer: string;
  evaluation: Evaluation;
}

export interface InterviewSession {
  session_id: string;
  target_position: string;
  difficulty: InterviewDifficulty;
  question_count: number;
  status: InterviewStatus;
  current_question: InterviewQuestion | null;
  turns: InterviewTurn[];
  created_at: string;
}

export interface CreateInterviewInput {
  target_position: string;
  difficulty: InterviewDifficulty;
  question_count: number;
}

export type InterviewStreamEvent =
  | {
      event: "workflow_started";
      data: {
        session_id: string;
        message: string;
      };
    }
  | {
      event: "node_completed";
      data: {
        node: string;
        next_action: string | null;
        interview_status: InterviewStatus;
        completed_questions: number;
      };
    }
  | {
      event: "workflow_completed";
      data: {
        session: InterviewSession;
      };
    }
  | {
      event: "workflow_error";
      data: {
        detail: string;
      };
    };

export interface InterviewTurnReport {
  question_id: string;
  question: string;
  topic: string;
  answer: string;
  score: number;
  strengths: string[];
  weaknesses: string[];
  suggestion: string;
}

export interface InterviewReport {
  session_id: string;
  target_position: string;
  difficulty: InterviewDifficulty;
  overall_score: number;
  planned_questions: number;
  completed_questions: number;
  strengths: string[];
  weaknesses: string[];
  suggestions: string[];
  turns: InterviewTurnReport[];
}

export interface WorkflowCheckpoint {
  checkpoint_id: string;
  created_at: string | null;
  source: string | null;
  step: number | null;
  next_nodes: string[];
  interview_status: InterviewStatus | null;
  completed_questions: number;
}

export interface InterviewWorkflowState {
  session_id: string;
  latest: WorkflowCheckpoint | null;
  history: WorkflowCheckpoint[];
}