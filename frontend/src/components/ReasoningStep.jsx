import React from "react";
import { sanitizeBrokenMarkdown } from "../utils/messageParser";
import "./ReasoningStep.css";

const formatToolCall = (toolName, toolArgs) => {
  return `Calling tool: ${toolName}${toolArgs ? ` with ${JSON.stringify(toolArgs)}` : ""}`;
};

const formatToolResult = (toolName, toolResult) => {
  return `Tool ${toolName} completed`;
};

const formatLlmResponse = (content) => {
  const cleaned = sanitizeBrokenMarkdown(content || "");
  return cleaned || "Thinking...";
};

const getStepClassName = (type) => {
  if (type === "tool_call") return "reasoning-step--tool-call";
  if (type === "tool_result") return "reasoning-step--tool-result";
  if (type === "llm_response") return "reasoning-step--llm-response";
  return "";
};

const getStepText = (type, data) => {
  if (type === "tool_call") return formatToolCall(data.tool_name, data.tool_args);
  if (type === "tool_result") return formatToolResult(data.tool_name, data.tool_result);
  if (type === "llm_response") return formatLlmResponse(data.content);
  return "";
};

export const ReasoningStep = ({ type, data }) => {
  return (
    <div className={`reasoning-step ${getStepClassName(type)}`}>
      {getStepText(type, data)}
    </div>
  );
};

export const ReasoningStepsContainer = ({ reasoningSteps }) => {
  if (!reasoningSteps || reasoningSteps.length === 0) {
    return null;
  }

  return (
    <div className="reasoning-steps-container">
      <div className="reasoning-steps-container__content">
        <div className="reasoning-steps-container__avatar">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor">
            <path d="M19.14 12.94c-.04-.3-.06-.61-.06-.94 0-.32.02-.64.06-.94l2.03-1.58c.18-.14.23-.41.12-.61l-1.92-3.32c-.12-.22-.37-.29-.59-.22l-2.39.96c-.5-.38-1.03-.7-1.62-.94L14.4 2.81c-.04-.24-.24-.41-.48-.41h-3.84c-.24 0-.43.17-.47.41l-.36 2.54c-.59.24-1.13.57-1.62.94l-2.39-.96c-.22-.08-.47 0-.59.22L2.74 8.87c-.12.21-.08.47.12.61l2.03 1.58c-.04.3-.07.63-.07.94s.02.64.07.94l-2.03 1.58c-.18.14-.23.41-.12.61l1.92 3.32c.12.22.37.29.59.22l2.39-.96c.5.38 1.03.7 1.62.94l.36 2.54c.05.24.24.41.48.41h3.84c.24 0 .44-.17.47-.41l.36-2.54c.59-.24 1.13-.56 1.62-.94l2.39.96c.22.08.47 0 .59-.22l1.92-3.32c.12-.22.07-.47-.12-.61l-2.01-1.58zM12 15.6c-1.98 0-3.6-1.62-3.6-3.6s1.62-3.6 3.6-3.6 3.6 1.62 3.6 3.6-1.62 3.6-3.6 3.6z" />
          </svg>
        </div>
        <div className="reasoning-steps-container__body">
          {reasoningSteps.map((step) => (
            <ReasoningStep key={step.id} type={step.type} data={step.data} />
          ))}
        </div>
      </div>
    </div>
  );
};

