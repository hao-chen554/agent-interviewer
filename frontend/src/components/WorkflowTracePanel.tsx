import {
  useEffect,
  useState,
} from "react";

import {
  getInterviewWorkflowState,
} from "../api/interviews";

import type {
  InterviewStatus,
  InterviewWorkflowState,
} from "../types/interview";

import "./WorkflowTracePanel.css";

interface WorkflowTracePanelProps {
  sessionId: string;
}

const statusLabels: Record<
  InterviewStatus,
  string
> = {
  created: "等待开始",
  in_progress: "面试进行中",
  completed: "面试已完成",
};

const nodeLabels: Record<string, string> = {
  decide_next_action: "判断下一步动作",
  generate_question: "生成面试问题",
  evaluate_answer: "评价用户回答",
  __start__: "工作流开始",
  __end__: "工作流结束",
};

const sourceLabels: Record<string, string> = {
  input: "输入",
  loop: "工作流执行",
  update: "状态更新",
  fork: "状态分支",
};

function formatNodeName(
  nodeName: string,
): string {
  return nodeLabels[nodeName] ?? nodeName;
}

function formatSource(
  source: string | null,
): string {
  if (!source) {
    return "未知来源";
  }

  return sourceLabels[source] ?? source;
}

function formatCheckpointTime(
  createdAt: string | null,
): string {
  if (!createdAt) {
    return "时间未知";
  }

  const date = new Date(createdAt);

  if (Number.isNaN(date.getTime())) {
    return createdAt;
  }

  return new Intl.DateTimeFormat(
    "zh-CN",
    {
      dateStyle: "short",
      timeStyle: "medium",
    },
  ).format(date);
}

function WorkflowTracePanel({
  sessionId,
}: WorkflowTracePanelProps) {
  const [workflowState, setWorkflowState] =
    useState<InterviewWorkflowState | null>(
      null,
    );

  const [isLoading, setIsLoading] =
    useState(true);

  const [error, setError] =
    useState<string | null>(null);

  const [reloadKey, setReloadKey] =
    useState(0);

  useEffect(() => {
    let active = true;

    async function loadWorkflowState() {
      setIsLoading(true);
      setError(null);

      try {
        const loadedState =
          await getInterviewWorkflowState(
            sessionId,
            30,
          );

        if (active) {
          setWorkflowState(loadedState);
        }
      } catch (requestError) {
        if (active) {
          setError(
            requestError instanceof Error
              ? requestError.message
              : "加载工作流轨迹失败",
          );
        }
      } finally {
        if (active) {
          setIsLoading(false);
        }
      }
    }

    void loadWorkflowState();

    return () => {
      active = false;
    };
  }, [sessionId, reloadKey]);

  const checkpoints =
    workflowState?.history ?? [];

  return (
    <section className="trace-panel">
      <div className="trace-panel__header">
        <div>
          <p className="trace-panel__eyebrow">
            Agent Observability
          </p>

          <h2>Agent 工作流轨迹</h2>

          <p className="trace-panel__description">
            查看 LangGraph 的状态变化和节点执行记录。
          </p>
        </div>

        <button
          className="trace-refresh-button"
          type="button"
          disabled={isLoading}
          onClick={() => {
            setReloadKey(
              (currentKey) => currentKey + 1,
            );
          }}
        >
          {isLoading ? "加载中..." : "刷新轨迹"}
        </button>
      </div>

      {error && (
        <div
          className="trace-message trace-message--error"
          role="alert"
        >
          <p>{error}</p>

          <button
            type="button"
            onClick={() => {
              setReloadKey(
                (currentKey) => currentKey + 1,
              );
            }}
          >
            重试
          </button>
        </div>
      )}

      {!error && isLoading && (
        <p className="trace-message">
          正在读取 LangGraph checkpoint……
        </p>
      )}

      {!error &&
        !isLoading &&
        checkpoints.length === 0 && (
          <p className="trace-message">
            当前面试还没有工作流执行记录。
          </p>
        )}

      {!error &&
        !isLoading &&
        checkpoints.length > 0 && (
          <ol className="trace-list">
            {checkpoints.map(
              (checkpoint, index) => (
                <li
                  className="trace-item"
                  key={checkpoint.checkpoint_id}
                >
                  <span
                    className={
                      index === 0
                        ? "trace-item__dot trace-item__dot--latest"
                        : "trace-item__dot"
                    }
                  />

                  <article className="trace-card">
                    <div className="trace-card__header">
                      <div>
                        <span className="trace-card__step">
                          {checkpoint.step === null
                            ? "初始化"
                            : `Step ${checkpoint.step}`}
                        </span>

                        {index === 0 && (
                          <span className="trace-card__latest">
                            最新状态
                          </span>
                        )}
                      </div>

                      <time>
                        {formatCheckpointTime(
                          checkpoint.created_at,
                        )}
                      </time>
                    </div>

                    <dl className="trace-details">
                      <div>
                        <dt>状态来源</dt>
                        <dd>
                          {formatSource(
                            checkpoint.source,
                          )}
                        </dd>
                      </div>

                      <div>
                        <dt>面试状态</dt>
                        <dd>
                          {checkpoint.interview_status
                            ? statusLabels[
                                checkpoint
                                  .interview_status
                              ]
                            : "未知"}
                        </dd>
                      </div>

                      <div>
                        <dt>已完成题目</dt>
                        <dd>
                          {
                            checkpoint.completed_questions
                          }
                        </dd>
                      </div>

                      <div>
                        <dt>下一执行节点</dt>
                        <dd>
                          {checkpoint.next_nodes.length >
                          0
                            ? checkpoint.next_nodes
                                .map(formatNodeName)
                                .join("、")
                            : "等待用户或流程结束"}
                        </dd>
                      </div>
                    </dl>

                    <p className="trace-card__id">
                      Checkpoint：
                      <code
                        title={
                          checkpoint.checkpoint_id
                        }
                      >
                        {checkpoint.checkpoint_id.slice(
                          0,
                          12,
                        )}
                        …
                      </code>
                    </p>
                  </article>
                </li>
              ),
            )}
          </ol>
        )}
    </section>
  );
}

export default WorkflowTracePanel;