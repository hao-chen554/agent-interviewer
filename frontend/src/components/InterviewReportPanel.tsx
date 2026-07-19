import type {
  InterviewDifficulty,
  InterviewReport,
} from "../types/interview";

import "./InterviewReportPanel.css";

interface InterviewReportPanelProps {
  report: InterviewReport;
}

const difficultyLabels: Record<
  InterviewDifficulty,
  string
> = {
  easy: "简单",
  medium: "中等",
  hard: "困难",
};

function InterviewReportPanel({
  report,
}: InterviewReportPanelProps) {
  return (
    <section className="report-panel">
      <div className="report-summary">
        <div className="score-circle">
          <strong>
            {report.overall_score.toFixed(1)}
          </strong>
          <span>/ 5</span>
        </div>

        <div>
          <p className="report-eyebrow">
            Interview Report
          </p>

          <h2>面试综合报告</h2>

          <p>
            {report.target_position} ·{" "}
            {difficultyLabels[report.difficulty]}
          </p>

          <p className="report-completion">
            已完成 {report.completed_questions} /{" "}
            {report.planned_questions} 道题
          </p>
        </div>
      </div>

      <div className="report-feedback-grid">
        <section className="feedback-card feedback-card--positive">
          <h3>表现亮点</h3>

          <ul>
            {report.strengths.map(
              (strength, index) => (
                <li
                  key={`${strength}-${index}`}
                >
                  {strength}
                </li>
              ),
            )}
          </ul>
        </section>

        <section className="feedback-card feedback-card--warning">
          <h3>需要改进</h3>

          <ul>
            {report.weaknesses.map(
              (weakness, index) => (
                <li
                  key={`${weakness}-${index}`}
                >
                  {weakness}
                </li>
              ),
            )}
          </ul>
        </section>

        <section className="feedback-card feedback-card--suggestion">
          <h3>行动建议</h3>

          <ul>
            {report.suggestions.map(
              (suggestion, index) => (
                <li
                  key={`${suggestion}-${index}`}
                >
                  {suggestion}
                </li>
              ),
            )}
          </ul>
        </section>
      </div>

      <section className="turn-reports">
        <div className="turn-reports__heading">
          <p className="report-eyebrow">
            Question Breakdown
          </p>

          <h2>逐题分析</h2>
        </div>

        {report.turns.map((turn, index) => (
          <details
            className="turn-report"
            key={turn.question_id}
            open={index === 0}
          >
            <summary>
              <span>
                第 {index + 1} 题 · {turn.topic}
              </span>

              <strong>{turn.score} / 5</strong>
            </summary>

            <div className="turn-report__content">
              <section>
                <h4>面试问题</h4>
                <p>{turn.question}</p>
              </section>

              <section>
                <h4>你的回答</h4>
                <p>{turn.answer}</p>
              </section>

              <div className="turn-feedback">
                <section>
                  <h4>优点</h4>

                  <ul>
                    {turn.strengths.map(
                      (strength, strengthIndex) => (
                        <li
                          key={
                            `${strength}-${strengthIndex}`
                          }
                        >
                          {strength}
                        </li>
                      ),
                    )}
                  </ul>
                </section>

                <section>
                  <h4>不足</h4>

                  <ul>
                    {turn.weaknesses.map(
                      (weakness, weaknessIndex) => (
                        <li
                          key={
                            `${weakness}-${weaknessIndex}`
                          }
                        >
                          {weakness}
                        </li>
                      ),
                    )}
                  </ul>
                </section>
              </div>

              <section className="turn-suggestion">
                <h4>改进建议</h4>
                <p>{turn.suggestion}</p>
              </section>
            </div>
          </details>
        ))}
      </section>
    </section>
  );
}

export default InterviewReportPanel;