/**
 * Application constants and configuration surfaced to the React shell.
 */

/// <reference types="vite/client" />

export function resolvePublicApiBaseUrl() {
  const injectedBaseUrl = import.meta.env.VITE_API_URL;

  if (injectedBaseUrl) {
    return injectedBaseUrl;
  }

  if (import.meta.env.DEV) {
    return "http://localhost:8000";
  }

  if (typeof window !== "undefined" && window.location?.origin) {
    return window.location.origin;
  }

  return "http://localhost:8000";
}

export const API_CONFIG = {
  BASE_URL: resolvePublicApiBaseUrl(),
  CHAT_ENDPOINT: "/chat",
};

export const UI_CONFIG = {
  MAX_MESSAGE_LENGTH: 2000,
  PLACEHOLDER_TEXT: "Ask a question grounded in your indexed manuals...",
  SEND_BUTTON_TEXT: "Send",
  LOADING_TEXT: "Processing your request...",
  ERROR_MESSAGE: "An error occurred. Please try again.",
};

export const BRANDING = {
  LOGO_MARK: "DR",
  COMPANY_NAME: "Docling RAG Assistant",
  CHAT_TITLE: "Knowledge Copilot",
  CHAT_SUBTITLE: "Milvus-backed semantic retrieval playground",
  WELCOME_MESSAGE:
    "Welcome! Ask documentation questions—the assistant will cite retrieved snippets when possible.",
};

export const MESSAGE_TYPES = {
  USER: "user",
  ASSISTANT: "assistant",
};
