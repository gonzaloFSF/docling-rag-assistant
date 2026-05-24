"""JSON WebSocket payloads for incremental chat UI feedback."""

from typing import Dict

from fastapi import WebSocket

_TYPE_KEY = "type"
_TOOL_CALL_KEY = "tool_call"
_LLM_RESPONSE_KEY = "llm_response"
_FINAL_RESPONSE_KEY = "final_response"


class WebSocketHandler:

    def __init__(self, websocket: WebSocket):

        self.websocket = websocket

    async def send_tool_call(self, tool_name: str, tool_args: Dict):

        await self.websocket.send_json({
            _TYPE_KEY: _TOOL_CALL_KEY,
            "tool_name": tool_name,
            "tool_args": tool_args,
        })

    async def send_llm_response(self, content: str):

        await self.websocket.send_json({
            _TYPE_KEY: _LLM_RESPONSE_KEY,
            "content": content,
        })

    async def send_final_response(self, response: Dict):

        await self.websocket.send_json({
            _TYPE_KEY: _FINAL_RESPONSE_KEY,
            "response": response,
        })

    async def send_initialization(self, message: str):

        await self.websocket.send_json({
            _TYPE_KEY: _LLM_RESPONSE_KEY,
            "content": message,
        })
