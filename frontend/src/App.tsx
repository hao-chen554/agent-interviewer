import {
  useEffect,
  useState,
} from "react";

import CreateInterviewForm from "./components/CreateInterviewForm";

import type { InterviewSession } from "./types/interview";

import "./App.css";

type BackendStatus =
  | "checking"
  | "online"
  | "offline";

function App() {
  const [backendStatus, setBackendStatus] =
    useState<BackendStatus>("checking");

  const [createdSession, setCreatedSession] =
    useState<InterviewSession | null>(null);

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

  const statusText = {
    checking: "正在连接后端",
    online: "后端服务已连接",
    offline: "无法连接后端服务",
  }[backendStatus];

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

        <CreateInterviewForm
          disabled={backendStatus !== "online"}
          onCreated={setCreatedSession}
        />

        {createdSession && (
          <section className="created-session">
            <p className="created-session__label">
              面试创建成功
            </p>

            <h2>
              {createdSession.target_position}
            </h2>

            <dl className="session-details">
              <div>
                <dt>难度</dt>
                <dd>
                  {createdSession.difficulty}
                </dd>
              </div>

              <div>
                <dt>题目数量</dt>
                <dd>
                  {createdSession.question_count}
                </dd>
              </div>

              <div>
                <dt>状态</dt>
                <dd>{createdSession.status}</dd>
              </div>
            </dl>

            <p className="session-id">
              Session ID：
              <code>
                {createdSession.session_id}
              </code>
            </p>
          </section>
        )}
      </section>
    </main>
  );
}

export default App;