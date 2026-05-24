"""Unified chat orchestration with optional RAG tool routing."""

import json
from typing import Any, Dict, List, Optional

from langchain_core.documents import Document
from langchain_core.retrievers import BaseRetriever
from openai import OpenAI

from src.config.config import settings
from src.services.chat.image_extractor import extract_images_from_documents
from src.services.chat.prompts import ORCHESTRATOR_SYSTEM_PROMPT
from src.services.chat.rag_utils import (
    format_context_for_prompt,
    gather_context_chunks,
    sanitize_model_json_answer,
    substitute_rag_system_instructions,
    build_shared_retriever
)
from src.services.chat.tools_config import RAG_TOOL, RAG_TOOL_NAME

_ARGUMENT_QUESTION_KEY = "question"
_CONTENT_KEY = "content"
_DEFAULT_K = 8
_DEFAULT_SEARCH_TYPE = "similarity"
_IMAGES_KEY = "images"
_MAX_MESSAGES_COUNT = 20
_MESSAGES_KEY = "messages"
_MODEL_KEY = "model"
_ROLE_ASSISTANT = "assistant"
_ROLE_KEY = "role"
_ROLE_SYSTEM = "system"
_ROLE_USER = "user"
_TEMPERATURE_ARGUMENT = "temperature"
_TEMPLATE_KEY = "template"
_TOOL_CHOICE_AUTO = "auto"
_TOOL_CHOICE_KEY = "tool_choice"
_TOOLS_KEY = "tools"


class Chat:
    """Coordinates routing LLM prompts, optional retrieval, and realtime UI hooks."""

    def __init__(
        self,
        client: OpenAI,
        model_name: str,
        temperature: float,
        ws_handler: Any,
    ) -> None:

        self.client = client
        self.model_name = model_name
        self.temperature = temperature
        self.ws_handler = ws_handler
        self.orchestrator_tools = [RAG_TOOL]
        self.conversation_messages: List[Dict[str, Any]] = []
        self.documents_cache: Dict[Any, Any] = {}
        self.max_context_chars = settings.PIPELINE.CHAT.MAX_CONTEXT_CHARS
        self.retriever = build_shared_retriever()

    def _complete(
        self,
        message_stack: List[Dict[str, Any]],
        *,
        tools_payload: Optional[List[Dict[str, Any]]] = None,
        tool_choice_marker: Optional[str] = None,
    ) -> Any:

        outbound_inference_arguments = {
            _MODEL_KEY: self.model_name,
            _TEMPERATURE_ARGUMENT: self.temperature,
            _MESSAGES_KEY: message_stack,
        }

        if tools_payload is not None:
            outbound_inference_arguments[_TOOLS_KEY] = tools_payload

        if tool_choice_marker is not None:
            outbound_inference_arguments[_TOOL_CHOICE_KEY] = tool_choice_marker

        return self.client.chat.completions.create(**outbound_inference_arguments)

    async def _emit_llm_followup_notice(self, optional_spoken_text: Optional[str]) -> None:

        await self.ws_handler.send_llm_response(optional_spoken_text or "")

    def _read_first_choice_message_shell(self, exchange_record: Any) -> Any:

        return exchange_record.choices[0].message

    def _wrap_plain_terminal_shape(self, assistant_message_piece: Any) -> Dict[str, Any]:

        return {
            _TEMPLATE_KEY: assistant_message_piece.content or "",
            _IMAGES_KEY: {},
        }

    async def _emit_terminal_payload_through_socket(self, terminal_mapping: Dict[str, Any]) -> None:

        await self.ws_handler.send_final_response(terminal_mapping)

    async def _run_router_completion_phase(
        self,
        router_bundle: List[Dict[str, Any]],
    ) -> Any:

        exchange_bundle = self._complete(
            router_bundle,
            tools_payload=self.orchestrator_tools,
            tool_choice_marker=_TOOL_CHOICE_AUTO,
        )

        assistant_message_piece = self._read_first_choice_message_shell(exchange_bundle)

        flattened_spoken_text = assistant_message_piece.content or ""

        await self._emit_llm_followup_notice(flattened_spoken_text)

        return assistant_message_piece

    def _locate_optional_rag_argument_mapping(
        self,
        routed_tool_inventory: Optional[List[Any]],
    ) -> Optional[Dict[str, Any]]:

        if routed_tool_inventory is None:
            return None

        for routed_tool_piece in routed_tool_inventory:
            function_label = routed_tool_piece.function.name

            if function_label != RAG_TOOL_NAME:
                continue

            deserialized_arguments_piece = json.loads(routed_tool_piece.function.arguments)

            return deserialized_arguments_piece

        return None

    def _generate_grounded_response_mapping(
        self,
        grounding_question_piece: str,
        retrieved_documents: List[Document],
    ) -> Dict[str, Any]:

        structured_context_slices = gather_context_chunks(retrieved_documents, self.max_context_chars)
        plaintext_context_sheet = format_context_for_prompt(structured_context_slices)
        prepared_system_instructions = substitute_rag_system_instructions(
            plaintext_context_sheet,
            grounding_question_piece,
        )
        grounding_message_stack = [
            {_ROLE_KEY: _ROLE_SYSTEM, _CONTENT_KEY: prepared_system_instructions},
            {_ROLE_KEY: _ROLE_USER, _CONTENT_KEY: grounding_question_piece},
        ]

        synthesis_exchange = self._complete(grounding_message_stack)

        synthesized_text_body = synthesis_exchange.choices[0].message.content
        sanitized_surface_text = (synthesized_text_body or "").strip()
        sanitized_json_surface = sanitize_model_json_answer(sanitized_surface_text)

        reconstructed_payload = json.loads(sanitized_json_surface)
        discovered_image_bundle = extract_images_from_documents(
            retrieved_documents,
            self.documents_cache,
        )

        reconstructed_payload[_IMAGES_KEY] = discovered_image_bundle

        return reconstructed_payload

    async def _try_emit_rag_branch(
        self,
        routed_tool_inventory: Optional[List[Any]],
    ) -> Optional[Dict[str, Any]]:

        argument_bundle = self._locate_optional_rag_argument_mapping(routed_tool_inventory)

        if argument_bundle is None:
            return None

        clarified_question_piece = argument_bundle[_ARGUMENT_QUESTION_KEY]

        await self.ws_handler.send_tool_call(RAG_TOOL_NAME, argument_bundle)

        matched_documents_bundle = self.retriever.invoke(clarified_question_piece)

        return self._generate_grounded_response_mapping(
            clarified_question_piece,
            matched_documents_bundle,
        )

    def _stamp_assistant_transcript_turn(self, terminal_payload_piece: Dict[str, Any]) -> None:

        assistant_spoken_roll = {_ROLE_KEY: _ROLE_ASSISTANT, _CONTENT_KEY: terminal_payload_piece[_TEMPLATE_KEY]}

        self.conversation_messages.append(assistant_spoken_roll)

    def _enforce_transcript_turn_cap(self) -> None:

        if len(self.conversation_messages) <= _MAX_MESSAGES_COUNT:
            return

        self.conversation_messages = self.conversation_messages[-_MAX_MESSAGES_COUNT:]

    async def _resolve_router_roll_into_delivery_mapping(
        self,
        flattened_router_turn: List[Dict[str, Any]],
    ) -> Dict[str, Any]:

        assistant_message_shell = await self._run_router_completion_phase(flattened_router_turn)

        if not assistant_message_shell.tool_calls:
            return self._wrap_plain_terminal_shape(assistant_message_shell)

        retrieved_mapping_optional = await self._try_emit_rag_branch(assistant_message_shell.tool_calls)

        if retrieved_mapping_optional is not None:
            return retrieved_mapping_optional

        return self._wrap_plain_terminal_shape(assistant_message_shell)

    async def generate_response(self, user_prompt: str) -> dict:
        """Run one orchestration turn while mutating conversational history internally.

        Args:
            user_prompt: Raw conversational text issued by the realtime transport layer before routing.

        Returns:
            dict: Payload mirroring frontend expectations containing ``template`` plus ``images`` metadata.

        Raises:
            AttributeError: When downstream chat completions omit standard choice envelopes.
            json.JSONDecodeError: When RAG completions bypass the mandated JSON scaffolding.
            KeyError: When vector metadata lacks expected Docling page descriptors during context shaping.

        """

        user_roll_payload = {_ROLE_KEY: _ROLE_USER, _CONTENT_KEY: user_prompt}

        orchestration_system_roll = {_ROLE_KEY: _ROLE_SYSTEM, _CONTENT_KEY: ORCHESTRATOR_SYSTEM_PROMPT}

        self.conversation_messages.append(user_roll_payload)

        merged_router_roll = [*self.conversation_messages, orchestration_system_roll]

        boxed_terminal_piece = await self._resolve_router_roll_into_delivery_mapping(
            merged_router_roll,
        )

        await self._emit_terminal_payload_through_socket(boxed_terminal_piece)

        self._stamp_assistant_transcript_turn(boxed_terminal_piece)

        self._enforce_transcript_turn_cap()

        return boxed_terminal_piece

