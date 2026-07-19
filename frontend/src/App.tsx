import {
  useEffect,
  useState,
} from "react";
import { getInterview } from "./api/interviews";
import { ApiError } from "./api/client";

import CreateInterviewForm from "./components/CreateInterviewForm";
import InterviewHistoryPanel from "./components/InterviewHistoryPanel";
import InterviewSessionPanel from "./components/InterviewSessionPanel";

import type { InterviewSession } from "./types/interview";

import "./App.css";

const SESSION_STORAGE_KEY =
  "agent-interviewer.session-id";

type BackendStatus =
  | "checking"
  | "online"
  | "offline";

function App() {
  const [backendStatus, setBackendStatus] =
    useState<BackendStatus>("checking");

  const [currentSession, setCurrentSession] =
    useState<InterviewSession | null>(null);

  const [isRestoring, setIsRestoring] =
    useState(
      () =>
        localStorage.getItem(
          SESSION_STORAGE_KEY,
        ) !== null,
    );

  const [restoreError, setRestoreError] =
    useState<string | null>(null);

  useEffect(() => {
    let active = true;

    async function checkBackend() {
      try {
        const response = await fetch("/health");

        if (!response.ok) {
          throw new Error(
            "Backend health check failed",
          );
        }

        if (active) {
          setBackendStatus("online");
        }
      } catch {
        if (active) {
          setBackendStatus("offline");
        }
      }
    }

    void checkBackend();

    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    const savedSessionId =
      localStorage.getItem(
        SESSION_STORAGE_KEY,
      );

    if (!savedSessionId) {
      setIsRestoring(false);
      return;
    }

    let active = true;

    async function restoreSession(
      sessionId: string,
    ) {
      try {
        const session =
          await getInterview(sessionId);

        if (active) {
          setCurrentSession(session);
          setRestoreError(null);
        }
      } catch (requestError) {
        if (!active) {
          return;
        }

        if (
          requestError instanceof ApiError &&
          requestError.status === 404
        ) {
          localStorage.removeItem(
            SESSION_STORAGE_KEY,
          );

          setRestoreError(
            "之前保存的面试已经不存在",
          );
        } else {
          setRestoreError(
            requestError instanceof Error
              ? requestError.message
              : "恢复面试失败",
          );
        }
      } finally {
        if (active) {
          setIsRestoring(false);
        }
      }
    }

    void restoreSession(savedSessionId);

    return () => {
      active = false;
    };
  }, []);

  function handleSessionChange(
    session: InterviewSession,
  ) {
    setCurrentSession(session);

    localStorage.setItem(
      SESSION_STORAGE_KEY,
      session.session_id,
    );

    setRestoreError(null);
  }

  function handleCreateAnother() {
    setCurrentSession(null);
    setRestoreError(null);

    localStorage.removeItem(
      SESSION_STORAGE_KEY,
    );
  }

  async function handleRetryRestore() {
    const savedSessionId =
      localStorage.getItem(
        SESSION_STORAGE_KEY,
      );

    if (!savedSessionId) {
      setRestoreError(null);
      return;
    }

    setIsRestoring(true);
    setRestoreError(null);

    try {
      const session =
        await getInterview(savedSessionId);

      handleSessionChange(session);
    } catch (requestError) {
      if (
        requestError instanceof ApiError &&
        requestError.status === 404
      ) {
        localStorage.removeItem(
          SESSION_STORAGE_KEY,
        );

        setRestoreError(
          "之前保存的面试已经不存在",
        );
      } else {
        setRestoreError(
          requestError instanceof Error
            ? requestError.message
            : "恢复面试失败",
        );
      }
    } finally {
      setIsRestoring(false);
    }
  }

  const statusText = {
    checking: "正在连接后端",
    online: "后端服务已连接",
    offline: "无法连接后端服务",
  }[backendStatus];

  const hasSavedSession =
    localStorage.getItem(
      SESSION_STORAGE_KEY,
    ) !== null;

  return (
    <main className="app-shell">
      <section className="hero">
        <div className="hero__header">
          <div>
            <p className="eyebrow">
              Agent Interviewer
            </p>

            <h1>AI 模拟面试官</h1>

            <p className="description">
              面向 Agent 开发岗位的智能模拟面试系统
            </p>
          </div>

          <div
            className={
              `status status--${backendStatus}`
            }
          >
            <span className="status__indicator" />
            {statusText}
          </div>
        </div>

        {isRestoring ? (
          <section
            className="restore-state"
            aria-live="polite"
          >
            <span className="restore-spinner" />

            <div>
              <h2>正在恢复上次面试</h2>
              <p>
                正在从 PostgreSQL 读取最新会话状态……
              </p>
            </div>
          </section>
        ) : currentSession ? (
          <InterviewSessionPanel
            session={currentSession}
            disabled={backendStatus !== "online"}
            onSessionChange={
              handleSessionChange
            }
            onCreateAnother={
              handleCreateAnother
            }
          />
        ) : (
          <>
            {restoreError && (
              <section
                className="restore-error"
                role="alert"
              >
                <div>
                  <strong>无法恢复上次面试</strong>
                  <p>{restoreError}</p>
                </div>

                {hasSavedSession && (
                  <button
                    type="button"
                    onClick={() => {
                      void handleRetryRestore();
                    }}
                  >
                    重试
                  </button>
                )}
              </section>
            )}

            <CreateInterviewForm
              disabled={
                backendStatus !== "online"
              }
              onCreated={
                handleSessionChange
              }
            />
            <InterviewHistoryPanel
              onSelect={handleSessionChange}
            />
          </>
        )}
      </section>
    </main>
  );
}

export default App;
