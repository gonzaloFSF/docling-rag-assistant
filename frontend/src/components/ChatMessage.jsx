/**
 * ChatMessage component - Displays individual chat messages
 */

import React from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { MESSAGE_TYPES } from "../constants/config";
import ChatImage from "./ChatImage";
import "./ChatMessage.css";

const ChatMessage = ({ message, type, parts }) => {
  const isUser = type === MESSAGE_TYPES.USER;

  const renderContent = () => {
    if (parts && parts.length > 0) {
      return parts.map((part, index) => {
        if (part.type === "image") {
          return <ChatImage key={part.key || index} base64={part.content} />;
        }
        return (
          <div key={index} className="chat-message__text">
            {isUser ? (
              part.content
            ) : (
              <ReactMarkdown remarkPlugins={[remarkGfm]}>{part.content}</ReactMarkdown>
            )}
          </div>
        );
      });
    }
    return (
      <div className="chat-message__text">
        {isUser ? message : <ReactMarkdown remarkPlugins={[remarkGfm]}>{message}</ReactMarkdown>}
      </div>
    );
  };

  return (
    <div
      className={`chat-message ${
        isUser ? "chat-message--user" : "chat-message--assistant"
      }`}
    >
      <div className="chat-message__content">
        <div className="chat-message__avatar">
          {isUser ? (
            <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor">
              <path d="M12 12c2.21 0 4-1.79 4-4s-1.79-4-4-4-4 1.79-4 4 1.79 4 4 4zm0 2c-2.67 0-8 1.34-8 4v2h16v-2c0-2.66-5.33-4-8-4z" />
            </svg>
          ) : (
            <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor">
              <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-2 15l-5-5 1.41-1.41L10 14.17l7.59-7.59L19 8l-9 9z" />
            </svg>
          )}
        </div>
        <div className="chat-message__body">{renderContent()}</div>
      </div>
    </div>
  );
};

export default ChatMessage;
