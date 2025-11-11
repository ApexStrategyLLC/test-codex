# Copyright 2025. Ronald K. Matte, II; Apex Strategy, LLC, apexstrategyconsulting@gmail.com; https://apexstrategy.online

"""memvid_tool.chat_interface
=============================

Chat interface built on top of the retrieval pipeline.

This module exposes :class:`ChatAgent`, a high-level wrapper around the
:class:`memvid_tool.retriever.Retriever`. It maintains a conversational history,
formats prompts for a language model, and surfaces a simple interactive loop for
exploring knowledge videos. The agent defers semantic search to the retriever
and can optionally call an external LLM (e.g., OpenAI Chat Completions) to
produce natural-language answers using the retrieved context.
"""
from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Optional

from .retriever import ChatResponse, ChatTurn, Retriever

LOGGER = logging.getLogger(__name__)

try:  # pragma: no cover - optional dependency
    import openai  # type: ignore
except ImportError:  # pragma: no cover - optional dependency
    openai = None  # type: ignore


@dataclass
class ChatAgentConfig:
    """Configuration parameters for :class:`ChatAgent`."""

    video_path: Path | str
    index_path: Path | str
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    default_top_k: int = 5
    llm_model: str = "gpt-3.5-turbo"
    openai_api_key: Optional[str] = None


class ChatAgent:
    """Conversational interface for knowledge video retrieval.

    The agent wraps :class:`Retriever`, keeps track of the conversation history,
    and optionally invokes an LLM to transform retrieved chunks into a
    human-friendly response.
    """

    def __init__(
        self,
        config: ChatAgentConfig,
        *,
        retriever: Optional[Retriever] = None,
    ) -> None:
        self.config = config
        self._retriever = (
            retriever
            if retriever is not None
            else Retriever(
                config.video_path,
                config.index_path,
                embedding_model=config.embedding_model,
                default_top_k=config.default_top_k,
            )
        )
        self._history: List[ChatTurn] = []
        self._llm_available = openai is not None
        if self._llm_available:
            api_key = config.openai_api_key or os.getenv("OPENAI_API_KEY")
            if api_key:
                openai.api_key = api_key  # type: ignore[attr-defined]
            else:
                LOGGER.warning(
                    "OpenAI client available but API key missing. Falling back to retriever stubbed responses."
                )
                self._llm_available = False

        LOGGER.debug(
            "ChatAgent initialized with video=%s index=%s model=%s",
            config.video_path,
            config.index_path,
            config.embedding_model,
        )

    # ------------------------------------------------------------------
    # Conversation management
    # ------------------------------------------------------------------
    @property
    def history(self) -> List[ChatTurn]:
        """Return the current conversation history."""

        return list(self._history)

    def reset_history(self) -> None:
        """Clear the conversation history."""

        self._history.clear()

    def load(self) -> None:
        """Load underlying retriever resources."""

        self._retriever.load_resources()

    def close(self) -> None:
        """Release resources held by the retriever."""

        self._retriever.close()

    # ------------------------------------------------------------------
    # Core interaction
    # ------------------------------------------------------------------
    def start_session(self) -> None:
        """Prepare the chat session by loading resources and clearing history."""

        LOGGER.info("Starting chat session")
        self.load()
        self.reset_history()

    def step(self, query: str, *, top_k: Optional[int] = None) -> ChatResponse:
        """Process a single user query and return the chat response."""

        if not query:
            raise ValueError("Query must be a non-empty string")

        LOGGER.debug("Processing chat step for query: %s", query)
        response = self._retriever.chat(query, history=self._history, top_k=top_k)

        if self._llm_available:
            try:
                response = self._invoke_llm(response)
            except Exception as exc:  # pragma: no cover - external call
                LOGGER.exception("LLM invocation failed: %s", exc)

        self._history.append(ChatTurn(role="user", content=query))
        self._history.append(ChatTurn(role="assistant", content=response.answer))
        return response

    def display_response(self, response: ChatResponse) -> None:
        """Pretty-print a chat response to stdout."""

        print("\nAssistant:\n" + response.answer)
        if response.retrieved_chunks:
            print("\nContext chunks:")
            for chunk in response.retrieved_chunks:
                snippet = chunk.text[:80].replace("\n", " ")
                print(
                    f"- Chunk {chunk.chunk_id} (frame {chunk.frame_number}, score {chunk.score:.3f}): {snippet}"
                )

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _invoke_llm(self, response: ChatResponse) -> ChatResponse:
        """Call the external LLM if configured and return an updated response."""

        assert openai is not None  # noqa: S101 - guarded by _llm_available
        LOGGER.debug("Invoking OpenAI ChatCompletion with model %s", self.config.llm_model)
        completion = openai.ChatCompletion.create(  # type: ignore[attr-defined]
            model=self.config.llm_model,
            messages=[{"role": "system", "content": response.prompt}],
            temperature=0.2,
        )
        message = completion["choices"][0]["message"]["content"].strip()
        return ChatResponse(answer=message, retrieved_chunks=response.retrieved_chunks, prompt=response.prompt)

    def run_dialogue(self, queries: Iterable[str]) -> List[ChatResponse]:
        """Execute multiple queries sequentially and return their responses."""

        responses: List[ChatResponse] = []
        for query in queries:
            responses.append(self.step(query))
        return responses


def _configure_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")


if __name__ == "__main__":
    _configure_logging()

    config = ChatAgentConfig(
        video_path=Path("demo_outputs/demo_video.mp4"),
        index_path=Path("demo_outputs/demo_index.json"),
        openai_api_key=os.getenv("OPENAI_API_KEY"),
    )
    agent = ChatAgent(config)

    try:
        agent.start_session()
        print("Type 'exit' to end the conversation.")
        while True:
            try:
                user_query = input("You: ")
            except EOFError:
                break
            if user_query.strip().lower() in {"exit", "quit"}:
                break
            try:
                chat_response = agent.step(user_query)
            except ValueError as exc:
                print(f"Error: {exc}")
                continue
            agent.display_response(chat_response)
    finally:
        agent.close()
        print("Session ended.")
