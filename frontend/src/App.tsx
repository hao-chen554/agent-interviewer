import {
    useEffect,
    useState,
} from "react";

import CreateInterviewForm from "./components/CreateInterviewForm";
import type {InterviewSession} from "./types/interview";
import InterviewSessionPanel from "./components/InterviewSessionPanel";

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
                        <span className="status__indicator"/>
                        {statusText}
                    </div>
                </div>

                {createdSession ? (
                    <InterviewSessionPanel
                        session={createdSession}
                        disabled={backendStatus !== "online"}
                        onSessionChange={setCreatedSession}
                        onCreateAnother={() => {
                            setCreatedSession(null);
                        }}
                    />
                ) : (
                    <CreateInterviewForm
                        disabled={backendStatus !== "online"}
                        onCreated={setCreatedSession}
                    />
                )}
            </section>
        </main>
    );
}

export default App;