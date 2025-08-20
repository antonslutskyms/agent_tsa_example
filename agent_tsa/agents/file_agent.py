from typing import Optional, Any, List

from ..compat import AzureAIAgent
from ..plugins.file_plugin import FilePlugin


class FileAgent:
    def __init__(self, factory: "_AzureAgentFactory"):
        self._factory = factory
        self._agent: Optional[AzureAIAgent] = None

    async def _ensure(self):
        if self._agent is None:
            plugin = FilePlugin()
            self._agent = await self._factory.create_agent(
                name="file-agent",
                instructions=(
                    "You read and write files using your functions. Return only the requested content without extra commentary."
                ),
                plugins=[plugin],
            )

    async def read_text(self, path: str) -> str:
        await self._ensure()
        prompt = f"Use the read_text function to read the file at: {path}. Return only the file contents."
        thread = None
        last = None
        async for response in self._agent.invoke(messages=prompt, thread=thread):
            last = str(response)
            thread = response.thread
        if thread:
            await thread.delete()
        return last or ""

    async def write_text(self, path: str, content: str) -> str:
        await self._ensure()
        prompt = (
            f"Use write_text to write the provided content to path: {path}. "
            f"Only reply with the final output file path.\nCONTENT START\n{content}\nCONTENT END"
        )
        thread = None
        last = None
        async for response in self._agent.invoke(messages=prompt, thread=thread):
            last = str(response)
            thread = response.thread
        if thread:
            await thread.delete()
        return last or path


__all__ = ["FileAgent"]
