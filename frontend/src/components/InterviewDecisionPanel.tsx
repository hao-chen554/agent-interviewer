import type {
  EvaluationDecision,
  InterviewTurn,
} from "../types/interview";

import "./InterviewDecisionPanel.css";

interface InterviewDecisionPanelProps {
  turn: InterviewTurn;
  turnNumber: number;
}

const decisionLabels: Record<
  EvaluationDecision,
  string
> = {
  follow_up: "继续追问",
  next_topic: "切换能力主题",
  complete: "结束面试",
};

function InterviewDecisionPanel({
  turn,
  turnNumber,
}: InterviewDecisionPanelProps) {
  const wasOverridden =
    turn.evaluation.decision !==
    turn.routing_decision;

  return (
    <section className="decision-panel">
      <div className="decision-panel__header">
        <div>
          <p className="decision-panel__eyebrow">
            Agent Decision
          </p>

          <h3>
            第 {turnNumber} 题决策说明
          </h3>
        </div>

        <span className="decision-score">
          {turn.evaluation.score} / 5
        </span>
      </div>

      <div className="decision-comparison">
        <article className="decision-card">
          <span>模型建议</span>

          <strong
            className={
              `decision-label decision-label--${turn.evaluation.decision}`
            }
          >
            {
              decisionLabels[
                turn.evaluation.decision
              ]
            }
          </strong>

          <p>
            {turn.evaluation.decision_reason ||
              "旧评价没有保存模型决策原因"}
          </p>
        </article>

        <article className="decision-card decision-card--system">
          <span>系统最终决定</span>

          <strong
            className={
              `decision-label decision-label--${turn.routing_decision}`
            }
          >
            {
              decisionLabels[
                turn.routing_decision
              ]
            }
          </strong>

          <p>
            {turn.routing_reason ||
              "旧评价没有保存系统决策原因"}
          </p>
        </article>
      </div>

      {wasOverridden && (
        <p className="decision-override">
          系统没有直接采用模型建议，而是根据题目
          上限、能力覆盖和追问规则进行了覆盖。
        </p>
      )}

      {turn.evaluation.missing_points.length >
        0 && (
        <div className="decision-missing">
          <strong>本轮发现的关键遗漏</strong>

          <ul>
            {turn.evaluation.missing_points.map(
              (missingPoint) => (
                <li key={missingPoint}>
                  {missingPoint}
                </li>
              ),
            )}
          </ul>
        </div>
      )}

      <div className="decision-suggestion">
        <strong>改进建议</strong>
        <p>{turn.evaluation.suggestion}</p>
      </div>
    </section>
  );
}

export default InterviewDecisionPanel;