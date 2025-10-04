"""Example LangChain agent that calls the DuckDB FastMCP server using Gemini."""

from __future__ import annotations

import asyncio
import os
from pathlib import Path
from typing import Any

from fastmcp import Client
from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.tools import BaseTool
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field
from dotenv import load_dotenv


def serialize_tool_response(response: Any) -> str:
    parts: list[str] = []
    for part in getattr(response, "content", []):
        text = getattr(part, "text", None)
        if text:
            parts.append(text)
        data = getattr(part, "data", None)
        if data is not None:
            parts.append(str(data))
    return "\n\n".join(parts) if parts else str(response)


class DuckDBSearchInput(BaseModel):
    customer: str | None = Field(
        default=None, description="Customer name to filter by (case insensitive)."
    )
    status: str | None = Field(
        default=None,
        description="Order status to filter by (e.g. shipped, processing, cancelled).",
    )
    limit: int = Field(
        default=5, ge=1, le=50, description="Maximum number of rows to return."
    )


class DuckDBSearchTool(BaseTool):
    """LangChain tool that fetches orders using structured filters."""

    name: str = "duckdb_search_orders"
    description: str = "Fetch orders from the DuckDB dataset using optional customer/status filters and a limit."
    args_schema: type[DuckDBSearchInput] = DuckDBSearchInput

    def __init__(self, client: Client) -> None:
        super().__init__()
        self._client = client

    async def _call(self, **kwargs: Any) -> str:
        result = await self._client.call_tool("duckdb_search_orders", kwargs)
        return serialize_tool_response(result)

    async def _arun(  # type: ignore[override]
        self,
        run_manager: Any | None = None,
        **kwargs: Any,
    ) -> str:
        return await self._call(**kwargs)

    def _run(self, run_manager: Any | None = None, **kwargs: Any) -> str:  # type: ignore[override]
        return asyncio.run(self._call(**kwargs))


class DuckDBStatusSummaryTool(BaseTool):
    """LangChain tool that retrieves order counts by status."""

    name: str = "duckdb_status_summary"
    description: str = "Get the number of orders grouped by status."

    def __init__(self, client: Client) -> None:
        super().__init__()
        self._client = client

    async def _arun(  # type: ignore[override]
        self,
        run_manager: Any | None = None,
        **kwargs: Any,
    ) -> str:
        del kwargs
        result = await self._client.call_tool("duckdb_status_summary", {})
        return serialize_tool_response(result)

    def _run(self, run_manager: Any | None = None, **kwargs: Any) -> str:  # type: ignore[override]
        del kwargs
        result = asyncio.run(self._client.call_tool("duckdb_status_summary", {}))
        return serialize_tool_response(result)


async def amain() -> None:
    load_dotenv()

    api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "Set the GOOGLE_API_KEY (or GEMINI_API_KEY) environment variable before running this script."
        )
    if not os.getenv("GOOGLE_API_KEY"):
        os.environ["GOOGLE_API_KEY"] = api_key

    project_root = Path(__file__).resolve().parents[1]
    src_dir = project_root / "src"
    pythonpath = os.getenv("PYTHONPATH")
    if pythonpath:
        new_pythonpath = os.pathsep.join([pythonpath, str(src_dir)])
    else:
        new_pythonpath = str(src_dir)
    server_env = dict(os.environ)
    server_env["PYTHONPATH"] = new_pythonpath

    config = {
        "mcpServers": {
            "duckdb": {
                "command": "python",
                "args": ["-m", "duckdb_mcp.server"],
                "env": server_env,
                "cwd": str(project_root),
            }
        }
    }

    model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

    async with Client(config) as client:
        tools = [DuckDBSearchTool(client), DuckDBStatusSummaryTool(client)]

        prompt = ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    "You are a data analyst with access to structured tools for querying orders."
                    " Use the provided tools to filter orders or retrieve status summaries before"
                    " answering.",
                ),
                MessagesPlaceholder("chat_history"),
                ("human", "{input}"),
                MessagesPlaceholder("agent_scratchpad"),
            ]
        )

        llm = ChatGoogleGenerativeAI(model=model_name, temperature=0)
        agent = create_tool_calling_agent(llm, tools, prompt)
        executor = AgentExecutor(agent=agent, tools=tools, verbose=True)

        result = await executor.ainvoke(
            {
                "input": "How many shipped orders are in the dataset?",
                "chat_history": [],
            }
        )

        print("\nFinal answer:\n", result.get("output"))


if __name__ == "__main__":
    asyncio.run(amain())
