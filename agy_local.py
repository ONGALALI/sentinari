import asyncio
from google.antigravity import Agent, LocalOpenAIAgentConfig

async def main() -> None:
    config = LocalOpenAIAgentConfig(
        model= "gemma-4-26B_q4_0-it",
        base_url="http://127.0.0:8101/v1",
        api_key="local-no-key",
        workspaces=["."],
    ).lightweight()

    async with Agent(config) as agent:
        while True:
            prompt = input("\nAsk Antigravity (or type 'exit' to quit): ")
            if prompt.strip().lower() in ("exit", "quit"):
                break
            response = await agent.chat(prompt)
            print("\n--- Antigravity Response ---\n")
            async for token in response:
                print(token, end="", flush=True)
            print()

if __name__ == "__main__":
    asyncio.run(main())
