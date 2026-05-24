import { API_CONFIG } from "../constants/config";

const WS_URL_KEY = "ws";
const WS_ENDPOINT = "/ws";
const QUESTION_KEY = "question";
const TYPE_KEY = "type";
const TOOL_CALL_KEY = "tool_call";
const TOOL_RESULT_KEY = "tool_result";
const LLM_RESPONSE_KEY = "llm_response";
const FINAL_RESPONSE_KEY = "final_response";

class WebSocketService {
  constructor(url, onMessage, onError) {
    this.url = url;
    this.onMessage = onMessage;
    this.onError = onError;
    this.ws = null;
    this.connectPromise = null;
  }

  connect() {
    if (this.connectPromise) {
      return this.connectPromise;
    }

    this.connectPromise = new Promise((resolve, reject) => {
      const wsUrl = this.url.replace("http", WS_URL_KEY) + WS_ENDPOINT;
      this.ws = new WebSocket(wsUrl);

      this.ws.onopen = () => {
        resolve();
      };

      this.ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        this.onMessage(data);
      };

      this.ws.onerror = (error) => {
        this._reconnect();
        this.onError(error);
        reject(error);
      };

      this.ws.onclose = () => {
        this.connectPromise = null;
      };
    });

    return this.connectPromise;
  }

  _reconnect() {
    if (this.ws) {
      this.ws.close();
      this.connectPromise = null;
    }
  }

  async send(question) {
    try {
      await this.connect();
      this.ws.send(JSON.stringify({ [QUESTION_KEY]: question }));
    } catch (error) {
      this._reconnect();
      await this.connect();
      this.ws.send(JSON.stringify({ [QUESTION_KEY]: question }));
    }
  }

  close() {
    if (this.ws) {
      this.ws.close();
      this.connectPromise = null;
    }
  }
}

export const createWebSocketService = (url, onMessage, onError) => {
  return new WebSocketService(url, onMessage, onError);
};

export const WS_MESSAGE_TYPES = {
  TOOL_CALL: TOOL_CALL_KEY,
  TOOL_RESULT: TOOL_RESULT_KEY,
  LLM_RESPONSE: LLM_RESPONSE_KEY,
  FINAL_RESPONSE: FINAL_RESPONSE_KEY,
};

