import {
  useState,
  type FormEvent,
} from "react";

import { createInterview } from "../api/interviews";

import type {
  InterviewDifficulty,
  InterviewSession,
} from "../types/interview";

import "./CreateInterviewForm.css";

interface CreateInterviewFormProps {
  disabled?: boolean;
  onCreated: (session: InterviewSession) => void;
}

function CreateInterviewForm({
  disabled = false,
  onCreated,
}: CreateInterviewFormProps) {
  const [targetPosition, setTargetPosition] =
    useState("Python Agent 开发实习生");

  const [difficulty, setDifficulty] =
    useState<InterviewDifficulty>("medium");

  const [questionCount, setQuestionCount] =
    useState(5);

  const [isSubmitting, setIsSubmitting] =
    useState(false);

  const [error, setError] =
    useState<string | null>(null);

  async function handleSubmit(
    event: FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault();

    const normalizedPosition =
      targetPosition.trim();

    if (!normalizedPosition) {
      setError("请输入目标岗位");
      return;
    }

    setIsSubmitting(true);
    setError(null);

    try {
      const session = await createInterview({
        target_position: normalizedPosition,
        difficulty,
        question_count: questionCount,
      });

      onCreated(session);
    } catch (requestError) {
      setError(
        requestError instanceof Error
          ? requestError.message
          : "创建面试失败",
      );
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <form
      className="interview-form"
      onSubmit={handleSubmit}
    >
      <div className="field">
        <label htmlFor="target-position">
          目标岗位
        </label>

        <input
          id="target-position"
          type="text"
          value={targetPosition}
          maxLength={100}
          disabled={disabled || isSubmitting}
          onChange={(event) => {
            setTargetPosition(event.target.value);
          }}
          placeholder="例如：Python Agent 开发实习生"
          required
        />
      </div>

      <div className="form-grid">
        <div className="field">
          <label htmlFor="difficulty">
            面试难度
          </label>

          <select
            id="difficulty"
            value={difficulty}
            disabled={disabled || isSubmitting}
            onChange={(event) => {
              setDifficulty(
                event.target
                  .value as InterviewDifficulty,
              );
            }}
          >
            <option value="easy">简单</option>
            <option value="medium">中等</option>
            <option value="hard">困难</option>
          </select>
        </div>

        <div className="field">
          <label htmlFor="question-count">
            题目数量
          </label>

          <input
            id="question-count"
            type="number"
            value={questionCount}
            min={1}
            max={10}
            disabled={disabled || isSubmitting}
            onChange={(event) => {
              setQuestionCount(
                Number(event.target.value),
              );
            }}
            required
          />
        </div>
      </div>

      {error && (
        <p className="form-error" role="alert">
          {error}
        </p>
      )}

      <button
        className="primary-button"
        type="submit"
        disabled={disabled || isSubmitting}
      >
        {isSubmitting
          ? "正在创建..."
          : "创建模拟面试"}
      </button>
    </form>
  );
}

export default CreateInterviewForm;