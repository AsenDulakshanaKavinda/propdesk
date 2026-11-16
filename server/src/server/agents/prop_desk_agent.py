import os
from langchain.agents import create_agent
from langchain.agents.middleware import HumanInTheLoopMiddleware 
from langchain.mcp import MCPAdapter
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

DB_URI = os.environ.get("ASYNC_DB_URL", "postgresql+asyncpg://admin:1234@localhost:5432/prop-desk")

async def run_agent(server, query: str) -> dict:
    async with AsyncPostgresSaver.from_conn_string(DB_URI) as checkpointer:
        await checkpointer.setup()  # creates checkpoint tables; safe to rerun
        
        async with MCPAdapter(server) as adapter:
            mcp_tools = await adapter.list_tools()
            agent = create_agent(
                model="mistral-large-latest",
                tools=mcp_tools,
                system_prompt="",
                middleware=[
                    HumanInTheLoopMiddleware(
                        interrupt_on={
                            "get-maintenance-history": False,
                            "find-contractors": False,
                            "create-work-order-draft": {"allowed_decisions": ["approve", "reject"]}
                        },
                        description_prefix="Wait for the work order draft to be approve"
                    )
                ],
                checkpointer=checkpointer,
            )

            return await agent.ainvoke(
                {
                    "messages": [
                        {"role": "user", "content": query}
                    ]
                },
                config={"configurable": {"thread_id": "1"}}
            )