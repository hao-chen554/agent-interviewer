export type InterviewDifficulty =
  | "easy"
  | "medium"
  | "hard";

export type InterviewStatus =
  | "created"
  | "in_progress"
  | "completed";

export type EvaluationDecision =
  | "follow_up"
  | "next_topic"
  | "complete";

export interface Evaluation {
  score: number;
  strengths: string[];
  weaknesses: string[];
  suggestion: string;
  decision: EvaluationDecision;
  decision_reason: string;
  missing_points: string[];
}

export interface InterviewQuestion {
  question_id: string;
  competency_id: string | null;
  content: string;
  topic: string;
}

export interface InterviewTurn {
  question: InterviewQuestion;
  answer: string;
  evaluation: Evaluation;
  routing_decision: EvaluationDecision;
  routing_reason: string;
}

export interface InterviewSession {
  session_id: string;
  target_position: string;
  difficulty: InterviewDifficulty;
  question_count: number;
  status: InterviewStatus;
  current_question: InterviewQuestion | null;
  turns: InterviewTurn[];
  plan: InterviewPlan | null;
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
  competency_id: string | null;
  question: string;
  topic: string;
  answer: string;
  score: number;
  strengths: string[];
  weaknesses: string[];
  suggestion: string;
  model_decision: EvaluationDecision;
  model_decision_reason: string;
  routing_decision: EvaluationDecision;
  routing_reason: string;
  missing_points: string[];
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

export interface InterviewCompetency {
  competency_id: string;
  name: string;
  description: string;
  focus_points: string[];
  priority: number;
  target_questions: number;
  completed_questions: number;
  average_score: number | null;
  confidence: number;
}

export interface InterviewPlan {
  strategy: string;
  competencies: InterviewCompetency[];
  current_competency_id: string | null;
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