import { useState } from "react";

import {
  getInterviewReport,
  startInterview,
} from "../api/interviews";

import InterviewAnswerForm from "./InterviewAnswerForm";
import InterviewPlanPanel from "./InterviewPlanPanel";
import InterviewReportPanel from "./InterviewReportPanel";
import WorkflowTracePanel from "./WorkflowTracePanel";
import InterviewDecisionPanel from "./InterviewDecisionPanel";

import type {
  InterviewDifficulty,
  InterviewReport,
  InterviewSession,
  InterviewStatus,
} from "../types/interview";

import "./InterviewSessionPanel.css";

interface InterviewSessionPanelProps {
  session: InterviewSession;
  disabled?: boolean;
  onSessionChange: (
    session: InterviewSession,
  ) => void;
  onCreateAnother: () => void;
}

const difficultyLabels: Record<
  InterviewDifficulty,
  string
> = {
  easy: "简单",
  medium: "中等",
  hard: "困难",
};

const statusLabels: Record<
  InterviewStatus,
  string
> = {
  created: "等待开始",
  in_progress: "面试进行中",
  completed: "已经完成",
};

function InterviewSessionPanel({
  session,
  disabled = false,
  onSessionChange,
  onCreateAnother,
}: InterviewSessionPanelProps) {
  const [isStarting, setIsStarting] =
    useState(false);

  const [startError, setStartError] =
    useState<string | null>(null);

  const [report, setReport] =
    useState<InterviewReport | null>(null);

  const [isLoadingReport, setIsLoadingReport] =
    useState(false);

  const [reportError, setReportError] =
    useState<string | null>(null);

  const [isTraceVisible, setIsTraceVisible] =
  useState(false);

  const [isPlanVisible, setIsPlanVisible] =
  useState(true);

  async function handleStart() {
    setIsStarting(true);
    setStartError(null);

    try {
      const updatedSession =
        await startInterview(session.session_id);

      onSessionChange(updatedSession);
    } catch (requestError) {
      setStartError(
        requestError instanceof Error
          ? requestError.message
          : "开始面试失败",
      );
    } finally {
      setIsStarting(false);
    }
  }

  async function handleLoadReport() {
    setIsLoadingReport(true);
    setReportError(null);

    try {
      const loadedReport =
        await getInterviewReport(
          session.session_id,
        );

      setReport(loadedReport);
    } catch (requestError) {
      setReportError(
        requestError instanceof Error
          ? requestError.message
          : "加载面试报告失败",
      );
    } finally {
      setIsLoadingReport(false);
    }
  }

  const currentNumber = Math.min(
    session.turns.length + 1,
    session.question_count,
  );

  const latestTurn =
  session.turns.length > 0
    ? session.turns[
        session.turns.length - 1
      ]
    : null;

  return (
    <section className="session-panel">
      <div className="session-panel__header">
        <div>
          <p className="session-panel__eyebrow">
            当前面试
          </p>

          <h2>{session.target_position}</h2>
        </div>

        <span
          className={
            `session-badge session-badge--${session.status}`
          }
        >
          {statusLabels[session.status]}
        </span>
      </div>

      <dl className="session-meta">
        <div>
          <dt>难度</dt>
          <dd>
            {difficultyLabels[session.difficulty]}
          </dd>
        </div>

        <div>
          <dt>题目数量</dt>
          <dd>{session.question_count}</dd>
        </div>

        <div>
          <dt>已经回答</dt>
          <dd>{session.turns.length}</dd>
        </div>
      </dl>

      {session.plan && (
  <>
    <div className="plan-toggle-section">
      <div>
        <h3>面试能力规划</h3>

        <p>
          Agent 会根据能力优先级、回答表现和
          评估可信度调整后续问题。
        </p>
      </div>

      <button
        className="plan-toggle-button"
        type="button"
        aria-expanded={isPlanVisible}
        aria-controls={
          `interview-plan-${session.session_id}`
        }
        onClick={() => {
          setIsPlanVisible(
            (currentValue) => !currentValue,
          );
        }}
      >
        {isPlanVisible
          ? "收起面试计划"
          : "查看面试计划"}
      </button>
    </div>

    {isPlanVisible && (
      <div
        id={
          `interview-plan-${session.session_id}`
        }
      >
        <InterviewPlanPanel
          plan={session.plan}
        />
      </div>
    )}
  </>
)}
      {latestTurn && (
  <InterviewDecisionPanel
    key={latestTurn.question.question_id}
    turn={latestTurn}
    turnNumber={session.turns.length}
  />
)}

      {session.status === "created" && (
        <div className="start-section">
          <p>
            面试已经创建。点击开始后，AI
            面试官会根据岗位和难度生成第一道题。
          </p>

          {startError && (
            <p
              className="panel-error"
              role="alert"
            >
              {startError}
            </p>
          )}

          <div className="panel-actions">
            <button
              className="start-button"
              type="button"
              disabled={disabled || isStarting}
              onClick={() => {
                void handleStart();
              }}
            >
              {isStarting
                ? "AI 正在生成第一道题..."
                : "开始面试"}
            </button>

            <button
              className="secondary-button"
              type="button"
              disabled={isStarting}
              onClick={onCreateAnother}
            >
              重新创建
            </button>
          </div>
        </div>
      )}

      {session.status === "in_progress" && (
        <div className="question-section">
          <div className="question-progress">
            <span>
              第 {currentNumber} /{" "}
              {session.question_count} 题
            </span>

            <span>
              已完成 {session.turns.length} 题
            </span>
          </div>

          {session.current_question ? (
            <>
              <article className="question-card">
                <p className="question-topic">
                  {session.current_question.topic}
                </p>

                <h3>
                  {session.current_question.content}
                </h3>
              </article>

              <InterviewAnswerForm
                key={
                  session.current_question.question_id
                }
                session={session}
                disabled={disabled}
                onSessionChange={onSessionChange}
              />
            </>
          ) : (
            <p className="question-placeholder">
              AI 面试官正在准备下一道题……
            </p>
          )}
        </div>
      )}

      {session.status === "completed" && (
        <>
          <div className="completed-section">
            <p className="completed-section__icon">
              ✓
            </p>

            <h3>本次模拟面试已经完成</h3>

            <p className="completed-section__description">
              你已经回答全部{" "}
              {session.turns.length} 道题，可以查看
              本次面试的综合报告与逐题反馈。
            </p>

            {reportError && (
              <p
                className="panel-error"
                role="alert"
              >
                {reportError}
              </p>
            )}

            <div className="panel-actions panel-actions--centered">
              <button
                className="report-button"
                type="button"
                disabled={
                  disabled || isLoadingReport
                }
                onClick={() => {
                  void handleLoadReport();
                }}
              >
                {isLoadingReport
                  ? "正在加载报告..."
                  : report
                    ? "刷新报告"
                    : "查看面试报告"}
              </button>

              <button
                className="secondary-button"
                type="button"
                disabled={isLoadingReport}
                onClick={onCreateAnother}
              >
                创建新面试
              </button>
            </div>
          </div>

          {report && (
            <InterviewReportPanel
              report={report}
            />
          )}
        </>
      )}

      <div className="trace-toggle-section">
  <div>
    <h3>Agent 执行详情</h3>

    <p>
      查看 LangGraph checkpoint、状态变化和下一执行节点。
    </p>
  </div>

  <button
    className="trace-toggle-button"
    type="button"
    aria-expanded={isTraceVisible}
    aria-controls={
      `workflow-trace-${session.session_id}`
    }
    onClick={() => {
      setIsTraceVisible(
        (currentValue) => !currentValue,
      );
    }}
  >
    {isTraceVisible
      ? "收起工作流轨迹"
      : "查看工作流轨迹"}
  </button>
</div>

{isTraceVisible && (
  <div
    id={
      `workflow-trace-${session.session_id}`
    }
  >
    <WorkflowTracePanel
      key={
        `${session.status}-${session.turns.length}-${session.current_question?.question_id ?? "none"}`
      }
      sessionId={session.session_id}
    />
  </div>
)}

      <p className="session-identifier">
        Session ID：
        <code>{session.session_id}</code>
      </p>
    </section>
  );
}

export default InterviewSessionPanel;