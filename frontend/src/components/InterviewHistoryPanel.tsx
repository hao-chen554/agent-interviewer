import {
  useEffect,
  useState,
} from "react";

import { listInterviews } from "../api/interviews";

import type {
  InterviewDifficulty,
  InterviewSession,
  InterviewStatus,
} from "../types/interview";

import "./InterviewHistoryPanel.css";

interface InterviewHistoryPanelProps {
  onSelect: (
    session: InterviewSession,
  ) => void;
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
  in_progress: "进行中",
  completed: "已完成",
};

const HISTORY_PAGE_SIZE = 5;

function formatCreatedAt(
  createdAt: string,
): string {
  return new Intl.DateTimeFormat(
    "zh-CN",
    {
      dateStyle: "medium",
      timeStyle: "short",
    },
  ).format(new Date(createdAt));
}

function InterviewHistoryPanel({
  onSelect,
}: InterviewHistoryPanelProps) {
  const [sessions, setSessions] =
    useState<InterviewSession[]>([]);

  const [isLoading, setIsLoading] =
    useState(true);

  const [isLoadingMore, setIsLoadingMore] =
  useState(false);

  const [hasMore, setHasMore] =
    useState(false);

  const [loadMoreError, setLoadMoreError] =
    useState<string | null>(null);

  const [error, setError] =
    useState<string | null>(null);

  const [reloadKey, setReloadKey] =
    useState(0);

  useEffect(() => {
    let active = true;

    async function loadHistory() {
      setIsLoading(true);
      setError(null);
      setLoadMoreError(null);

      try {
        const loadedSessions =
          await listInterviews(
            HISTORY_PAGE_SIZE + 1,
            0,
          );

        if (active) {
          setSessions(
            loadedSessions.slice(
              0,
              HISTORY_PAGE_SIZE,
            ),
          );

          setHasMore(
            loadedSessions.length >
              HISTORY_PAGE_SIZE,
          );
        }
      } catch (requestError) {
        if (active) {
          setError(
            requestError instanceof Error
              ? requestError.message
              : "加载历史面试失败",
          );
        }
      } finally {
        if (active) {
          setIsLoading(false);
        }
      }
    }

    void loadHistory();

    return () => {
      active = false;
    };
  }, [reloadKey]);

  async function handleLoadMore() {
    setIsLoadingMore(true);
    setLoadMoreError(null);

    try {
      const loadedSessions =
        await listInterviews(
          HISTORY_PAGE_SIZE + 1,
          sessions.length,
        );

      const nextSessions =
        loadedSessions.slice(
          0,
          HISTORY_PAGE_SIZE,
        );

      setSessions(
        (currentSessions) => [
          ...currentSessions,
          ...nextSessions,
        ],
      );

      setHasMore(
        loadedSessions.length >
          HISTORY_PAGE_SIZE,
      );
    } catch (requestError) {
      setLoadMoreError(
        requestError instanceof Error
          ? requestError.message
          : "加载更多历史面试失败",
      );
    } finally {
      setIsLoadingMore(false);
    }
  }

  return (
    <section className="history-panel">
      <div className="history-panel__header">
        <div>
          <p className="history-panel__eyebrow">
            Interview History
          </p>

          <h2>历史面试</h2>
        </div>

        <button
          className="history-refresh-button"
          type="button"
          disabled={isLoading || isLoadingMore}
          onClick={() => {
            setReloadKey(
              (currentKey) => currentKey + 1,
            );
          }}
        >
          {isLoading ? "加载中..." : "刷新"}
        </button>
      </div>

      {error && (
        <div
          className="history-message history-message--error"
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
        <p className="history-message">
          正在加载历史面试……
        </p>
      )}

      {!error &&
        !isLoading &&
        sessions.length === 0 && (
          <p className="history-message">
            还没有历史面试，先创建一场吧。
          </p>
        )}

      {!error &&
        !isLoading &&
        sessions.length > 0 && (
          <div className="history-list">
            {sessions.map((session) => (
              <article
                className="history-item"
                key={session.session_id}
              >
                <div className="history-item__content">
                  <div className="history-item__title">
                    <h3>
                      {session.target_position}
                    </h3>

                    <span
                      className={
                        `history-status history-status--${session.status}`
                      }
                    >
                      {statusLabels[session.status]}
                    </span>
                  </div>

                  <p className="history-item__meta">
                    <span>
                      {
                        difficultyLabels[
                          session.difficulty
                        ]
                      }
                    </span>

                    <span>
                      已回答 {session.turns.length} /{" "}
                      {session.question_count} 题
                    </span>

                    <span>
                      {formatCreatedAt(
                        session.created_at,
                      )}
                    </span>
                  </p>
                </div>

                <button
                  className="history-open-button"
                  type="button"
                  onClick={() => {
                    onSelect(session);
                  }}
                >
                  {session.status === "created"
                    ? "开始"
                    : session.status === "in_progress"
                      ? "继续"
                      : "查看"}
                </button>
              </article>
            ))}
            {loadMoreError && (
  <p
    className="history-load-more-error"
    role="alert"
  >
    {loadMoreError}
  </p>
)}

{hasMore ? (
  <button
    className="history-load-more-button"
    type="button"
    disabled={isLoadingMore}
    onClick={() => {
      void handleLoadMore();
    }}
  >
    {isLoadingMore
      ? "正在加载..."
      : "加载更多"}
  </button>
) : (
  <p className="history-list__end">
    已经显示全部历史面试
  </p>
)}
          </div>
        )}
    </section>
  );
}

export default InterviewHistoryPanel;