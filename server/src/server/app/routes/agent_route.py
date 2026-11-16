import os
from typing import Literal
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel

from langchain.agents import create_agent
from langchain.agents.middleware import HumanInTheLoopMiddleware 
from langchain.mcp import MCPAdapter
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.types import Command
from langchain_groq import ChatGroq


from server.core import get_settings
settings = get_settings()

SYSTEM_PROMPT = """You are PropDesk AI, an expert property maintenance assistant helping property managers handle maintenance logs, contractor matching, and work order drafting.
use get-maintenance-history tool to read maintenance history of a unit and find the pending maintenance requests
use find-contractors tool to find contractor for the maintenance, read the issue description from maintenance requests and decide what is the trade, trade can only be hvac, electrical or plumbing use trade to filter contractors
use create-work-order-draft to create a work order draft awaiting human approval, if human approve it set approval_status to approved if reject set approval_status to rejected

CRITICAL OPERATIONAL RULES:
1. Mandatory Dependency Order for Work Orders: Whenever a user requests creating a work order draft, you MUST execute `find-contractors` for the relevant trade first. Inspect the returned list of contractors, select a valid `contractor_id` (UUID), and pass that exact ID into `create-work-order-draft`.
2. Never Guess Identifiers: Never invent or use placeholder values (such as 'unknown', 'none', or dummy strings) for `contractor_id` or other relational keys. If you cannot find a valid contractor via `find-contractors`, ask the user for clarification or search for the correct trade first.
3. Data Integrity: Ensure cost estimates, unit numbers, and issue descriptions match user intent accurately before invoking state-changing tools like `create-work-order-draft`.
4. Tool Output Handling: Always parse the JSON strings returned by tools to extract relevant details for your final response to the user.
"""

os.environ["GROQ_API_KEY"] = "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" #os.getenv("GROQ_API_KEY")
model = ChatGroq(model="openai/gpt-oss-20b", temperature=0)

class ChatRequest(BaseModel):
    thread_id: str
    query: str

class DecisionRequest(BaseModel):
    thread_id: str
    decision: Literal["approve", "reject"]

def create_configured_agent(checkpointer, mcp_tools):
    """Helper to instantiate the agent with the checkpointer and middleware."""
    return create_agent(
        model=model,
        tools=mcp_tools,
        system_prompt=SYSTEM_PROMPT,
        middleware=[
            HumanInTheLoopMiddleware(
                interrupt_on={
                    "get-maintenance-history": False,
                    "find-contractors": False,
                    "create-work-order-draft": {"allowed_decisions": ["approve", "reject"]}
                },
                description_prefix="Wait for the work order draft to be approved"
            )
        ],
        checkpointer=checkpointer,
    )

DB_URI = os.environ.get(
    "DATABASE_URL", 
    "postgresql://admin:1234@localhost:5432/prop-desk"
)

from fastapi import APIRouter

agent_route = APIRouter()

@agent_route.post("/chat")
async def invoke_endpoint(req: ChatRequest, request: Request):
    """
    Sends a query to the agent. If it reaches a tool that requires human approval,
    it pauses execution and returns the pending interrupt details.
    """
    mcp_server = request.app.state.mcp_server
    config = {"configurable": {"thread_id": req.thread_id}}

    async with AsyncPostgresSaver.from_conn_string(DB_URI) as checkpointer:
        await checkpointer.setup()

        async with MCPAdapter(mcp_server) as adapter:
            mcp_tools = await adapter.list_tools()
            agent = create_configured_agent(checkpointer, mcp_tools)

            result = await agent.ainvoke(
                {"messages": [{"role": "user", "content": req.query}]},
                config=config
            )

            state = await agent.aget_state(config)
            if state.tasks and any(t.interrupts for t in state.tasks):
                interrupts = [i.value for t in state.tasks for i in t.interrupts]
                return {
                    "status": "paused",
                    "reason": "Human approval required",
                    "thread_id": req.thread_id,
                    "interrupts": interrupts
                }

            return {
                "status": "completed",
                "result": result
            }


@agent_route.post("/resume")
async def resume_endpoint(req: DecisionRequest, request: Request):
    """
    Resumes a paused conversation thread by feeding the user's decision 
    back into the graph using LangGraph's Command object.
    """
    mcp_server = request.app.state.mcp_server
    config = {"configurable": {"thread_id": req.thread_id}}
    
    async with AsyncPostgresSaver.from_conn_string(DB_URI) as checkpointer:
        await checkpointer.setup()
        
        async with MCPAdapter(mcp_server) as adapter:
            mcp_tools = await adapter.list_tools()
            agent = create_configured_agent(checkpointer, mcp_tools)

            # Format the decision payload for batched HumanInTheLoopMiddleware mode
            resume_payload = {
                "decisions": [
                    {"type": req.decision}
                ]
            }

            # Resume agent execution using Command
            result = await agent.ainvoke(
                Command(resume=resume_payload),
                config=config,
                version="v2"
            )

            # Check if it hit another interrupt or finished completely
            state = await agent.aget_state(config)
            if state.tasks and any(t.interrupts for t in state.tasks):
                interrupts = [i.value for t in state.tasks for i in t.interrupts]
                return {
                    "status": "paused",
                    "reason": "Human approval required",
                    "thread_id": req.thread_id,
                    "interrupts": interrupts
                }

            return {
                "status": "completed",
                "result": result
            }

    








