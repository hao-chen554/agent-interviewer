import {
  useEffect,
  useRef,
  useState,
  type FormEvent,
} from "react";

import { streamInterviewAnswer } from "../api/interviews";

import type {
  InterviewSession,
  InterviewStreamEvent,
} from "../types/interview";

import "./InterviewAnswerForm.css";

interface InterviewAnswerFormProps {
  session: InterviewSession;
  disabled?: boolean;
  onSessionChange: (
    session: InterviewSession,
  ) => void;
}

const nodeLabels: Record<string, string> = {
  decide_next_action: "Agent 已判断下一步操作",
  evaluate_answer: "AI 已完成回答评分",
  generate_question: "AI 已生成下一道题",
};

function InterviewAnswerForm({
  session,
  disabled = false,
  onSessionChange,
}: InterviewAnswerFormProps) {
  const [answer, setAnswer] = useState("");
  const [isSubmitting, setIsSubmitting] =
    useState(false);

  const [error, setError] =
    useState<string | null>(null);

  const [
    progressMessages,
    setProgressMessages,
  ] = useState<string[]>([]);

  const controllerRef =
    useRef<AbortController | null>(null);

  useEffect(() => {
    return () => {
      controllerRef.current?.abort();
    };
  }, []);

  function handleStreamEvent(
    streamEvent: InterviewStreamEvent,
  ) {
    switch (streamEvent.event) {
      case "workflow_started":
        setProgressMessages([
          streamEvent.data.message,
        ]);
        break;

      case "node_completed":
        setProgressMessages((current) => [
          ...current,
          nodeLabels[streamEvent.data.node] ??
            `节点 ${streamEvent.data.node} 已完成`,
        ]);
        break;

      case "workflow_completed":
        setProgressMessages((current) => [
          ...current,
          "本轮回答处理完成",
        ]);

        setAnswer("");

        onSessionChange(
          streamEvent.data.session,
        );
        break;

      case "workflow_error":
        setError(streamEvent.data.detail);
        break;
    }
  }

  async function handleSubmit(
    event: FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault();

    const normalizedAnswer = answer.trim();

    if (!normalizedAnswer) {
      setError("请输入你的回答");
      return;
    }

    const controller =
      new AbortController();

    controllerRef.current = controller;

    setIsSubmitting(true);
    setError(null);
    setProgressMessages([]);

    try {
      await streamInterviewAnswer(
        session.session_id,
        normalizedAnswer,
        handleStreamEvent,
        controller.signal,
      );
    } catch (requestError) {
      if (
        requestError instanceof DOMException &&
        requestError.name === "AbortError"
      ) {
        return;
      }

      setError(
        requestError instanceof Error
          ? requestError.message
          : "提交回答失败",
      );
    } finally {
      if (
        controllerRef.current === controller
      ) {
        controllerRef.current = null;
      }

      setIsSubmitting(false);
    }
  }

  return (
    <form
      className="answer-form"
      onSubmit={handleSubmit}
    >
      <label htmlFor="interview-answer">
        你的回答
      </label>

      <textarea
        id="interview-answer"
        value={answer}
        minLength={1}
        maxLength={5000}
        rows={7}
        disabled={disabled || isSubmitting}
        placeholder="请尽可能完整地说明你的思路、原理和实际项目经验……"
        onChange={(event) => {
          setAnswer(event.target.value);
        }}
        required
      />

      <div className="answer-form__footer">
        <span>
          {answer.length} / 5000
        </span>

        <button
          type="submit"
          disabled={
            disabled ||
            isSubmitting ||
            !answer.trim()
          }
        >
          {isSubmitting
            ? "AI 正在分析回答..."
            : "提交回答"}
        </button>
      </div>

      {progressMessages.length > 0 && (
        <ol
          className="workflow-progress"
          aria-live="polite"
        >
          {progressMessages.map(
            (message, index) => (
              <li key={`${index}-${message}`}>
                <span />
                {message}
              </li>
            ),
          )}
        </ol>
      )}

      {error && (
        <p
          className="answer-error"
          role="alert"
        >
          {error}
        </p>
      )}
    </form>
  );
}

export default InterviewAnswerForm;