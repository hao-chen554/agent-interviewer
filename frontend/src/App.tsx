import { useEffect, useState } from "react";

import "./App.css";

type BackendStatus = "checking" | "online" | "offline";

function App() {
  const [backendStatus, setBackendStatus] =
    useState<BackendStatus>("checking");

  useEffect(() => {
    let active = true;

    async function checkBackend() {
      try {
        const response = await fetch("/health");

        if (!response.ok) {
          throw new Error("Backend health check failed");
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
        <p className="eyebrow">Agent Interviewer</p>

        <h1>AI 模拟面试官</h1>

        <p className="description">
          面向 Agent 开发岗位的智能模拟面试系统
        </p>

        <div className={`status status--${backendStatus}`}>
          <span className="status__indicator" />
          {statusText}
        </div>
      </section>
    </main>
  );
}

export default App;