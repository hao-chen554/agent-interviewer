import type {
  InterviewPlan,
} from "../types/interview";

import "./InterviewPlanPanel.css";

interface InterviewPlanPanelProps {
  plan: InterviewPlan;
}

function InterviewPlanPanel({
  plan,
}: InterviewPlanPanelProps) {
  return (
    <section className="plan-panel">
      <div className="plan-panel__header">
        <div>
          <p className="plan-panel__eyebrow">
            Adaptive Interview Plan
          </p>

          <h3>自适应面试计划</h3>
        </div>

        <span className="plan-panel__count">
          {plan.competencies.length} 个能力维度
        </span>
      </div>

      <div className="plan-strategy">
        <strong>面试策略</strong>
        <p>{plan.strategy}</p>
      </div>

      <div className="competency-list">
        {plan.competencies.map(
          (competency) => {
            const isCurrent =
              plan.current_competency_id ===
              competency.competency_id;

            const progress = Math.min(
              (
                competency.completed_questions /
                competency.target_questions
              ) * 100,
              100,
            );

            const confidencePercent =
              Math.round(
                competency.confidence * 100,
              );

            return (
              <article
                className={
                  isCurrent
                    ? "competency-card competency-card--current"
                    : "competency-card"
                }
                key={competency.competency_id}
              >
                <div className="competency-card__header">
                  <div>
                    <div className="competency-card__title">
                      <h4>
                        {competency.name}
                      </h4>

                      {isCurrent && (
                        <span className="competency-current-badge">
                          当前考察
                        </span>
                      )}
                    </div>

                    <p>
                      {competency.description}
                    </p>
                  </div>

                  <span className="competency-priority">
                    优先级 {competency.priority}
                  </span>
                </div>

                <div className="competency-progress">
                  <div className="competency-progress__labels">
                    <span>
                      完成进度
                    </span>

                    <span>
                      {
                        competency.completed_questions
                      }{" "}
                      /{" "}
                      {
                        competency.target_questions
                      }{" "}
                      题
                    </span>
                  </div>

                  <div
                    className="competency-progress__track"
                    role="progressbar"
                    aria-label={
                      `${competency.name}完成进度`
                    }
                    aria-valuemin={0}
                    aria-valuemax={100}
                    aria-valuenow={progress}
                  >
                    <span
                      style={{
                        width: `${progress}%`,
                      }}
                    />
                  </div>
                </div>

                <dl className="competency-metrics">
                  <div>
                    <dt>平均得分</dt>
                    <dd>
                      {competency.average_score ===
                      null
                        ? "待评估"
                        : `${competency.average_score.toFixed(
                            1,
                          )} / 5`}
                    </dd>
                  </div>

                  <div>
                    <dt>评估可信度</dt>
                    <dd>
                      {confidencePercent}%
                    </dd>
                  </div>
                </dl>

                <div className="competency-focus">
                  <span>重点知识点</span>

                  <ul>
                    {competency.focus_points.map(
                      (focusPoint) => (
                        <li key={focusPoint}>
                          {focusPoint}
                        </li>
                      ),
                    )}
                  </ul>
                </div>
              </article>
            );
          },
        )}
      </div>
    </section>
  );
}

export default InterviewPlanPanel;