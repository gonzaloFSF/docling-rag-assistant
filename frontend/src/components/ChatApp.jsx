/**
 * ChatApp component - Main chat application component
 */

import React, { useState, useRef, useEffect } from "react";
import { MESSAGE_TYPES, BRANDING, API_CONFIG } from "../constants/config";
import { parseMessageTemplate } from "../utils/messageParser";
import { createWebSocketService, WS_MESSAGE_TYPES } from "../api/websocketService";
import { ReasoningStepsContainer } from "./ReasoningStep";
import ChatMessage from "./ChatMessage";
import ChatInput from "./ChatInput";
import "./ChatApp.css";

const ChatApp = () => {
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef(null);
  const wsServiceRef = useRef(null);
  const currentAssistantMessageIdRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const addReasoningStep = (type, data) => {
    if (!currentAssistantMessageIdRef.current) {
      const placeholderMessage = {
        id: Date.now(),
        text: "",
        type: MESSAGE_TYPES.ASSISTANT,
        parts: [],
        reasoningSteps: [],
      };
      currentAssistantMessageIdRef.current = placeholderMessage.id;
      setMessages((prev) => [...prev, placeholderMessage]);
    }

    setMessages((prev) =>
      prev.map((msg) =>
        msg.id === currentAssistantMessageIdRef.current
          ? {
              ...msg,
              reasoningSteps: [
                ...(msg.reasoningSteps || []),
                { id: Date.now(), type, data },
              ],
            }
          : msg
      )
    );
  };

  const handleWebSocketMessage = (data) => {
    if (data.type === WS_MESSAGE_TYPES.TOOL_CALL) {
      addReasoningStep("tool_call", data);
    } else if (data.type === WS_MESSAGE_TYPES.TOOL_RESULT) {
      addReasoningStep("tool_result", data);
    } else if (data.type === WS_MESSAGE_TYPES.LLM_RESPONSE) {
      addReasoningStep("llm_response", data);
    } else if (data.type === WS_MESSAGE_TYPES.FINAL_RESPONSE) {
      const parts = parseMessageTemplate(
        data.response.template,
        data.response.images || {}
      );


      const assistantMessage = {
        id: Date.now(),
        text: data.response.template,
        type: MESSAGE_TYPES.ASSISTANT,
        parts: parts,
        reasoningSteps: [],
      };
      setMessages((prev) => [...prev, assistantMessage]);

      currentAssistantMessageIdRef.current = null;
      setIsLoading(false);
    }
  };

  const handleWebSocketError = () => {
    setIsLoading(false);
    currentAssistantMessageIdRef.current = null;
  };

  const handleSendMessage = async (question) => {
    const userMessage = {
      id: Date.now(),
      text: question,
      type: MESSAGE_TYPES.USER,
    };

    setMessages((prev) => [...prev, userMessage]);
    setIsLoading(true);

    if (!wsServiceRef.current) {
      wsServiceRef.current = createWebSocketService(
        API_CONFIG.BASE_URL,
        handleWebSocketMessage,
        handleWebSocketError
      );
    }

    try {
      await wsServiceRef.current.connect();
      await wsServiceRef.current.send(question);
    } catch (error) {
      wsServiceRef.current.close();
      wsServiceRef.current = createWebSocketService(
        API_CONFIG.BASE_URL,
        handleWebSocketMessage,
        handleWebSocketError
      );
      await wsServiceRef.current.connect();
      await wsServiceRef.current.send(question);
    }
  };

  useEffect(() => {
    return () => {
      if (wsServiceRef.current) {
        wsServiceRef.current.close();
      }
    };
  }, []);

  return (
    <div className="chat-app">
      <div className="chat-app__header">
        <div className="chat-app__logo">
          <span className="chat-app__logo-text">{BRANDING.LOGO_MARK}</span>
        </div>
        <div className="chat-app__header-content">
          <h1 className="chat-app__title">{BRANDING.CHAT_TITLE}</h1>
          <p className="chat-app__subtitle">{BRANDING.CHAT_SUBTITLE}</p>
        </div>
      </div>

      <div className="chat-app__messages">
        {messages.length === 0 && (
          <div className="chat-app__empty">
            <p>{BRANDING.WELCOME_MESSAGE}</p>
          </div>
        )}

        {messages.map((message) => (
          <div key={message.id}>
            {message.reasoningSteps && message.reasoningSteps.length > 0 && (
              <ReasoningStepsContainer reasoningSteps={message.reasoningSteps} />
            )}
            {message.text && (
              <ChatMessage
                message={message.text}
                parts={message.parts}
                type={message.type}
              />
            )}
          </div>
        ))}

        <div ref={messagesEndRef} />
      </div>

      <ChatInput onSendMessage={handleSendMessage} isLoading={isLoading} />
    </div>
  );
};

export default ChatApp;
