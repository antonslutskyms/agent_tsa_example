from typing import Optional

from ..compat import AzureAIAgent
from ..plugins.drawio_plugin import DrawioPlugin


class DrawioAgent:
    def __init__(self, factory: "_AzureAgentFactory"):
        self._factory = factory
        self._agent: Optional[AzureAIAgent] = None

    async def _ensure(self):
        if self._agent is None:
            plugin = DrawioPlugin()
            self._agent = await self._factory.create_agent(
                name="drawio-agent",
                instructions=(
                    "You build a draw.io XML using your build_drawio function. Return only the XML string."
                ),
                plugins=[plugin],
            )

    async def build_drawio(self, parsed_json: str, layout_json: str) -> str:
        await self._ensure()
        prompt = (
            "Call build_drawio with the provided parsed_json and layout_json. Return only the XML.\n"
            f"parsed_json:\n{parsed_json}\nlayout_json:\n{layout_json}"
        )
        thread = None
        last = None
        async for response in self._agent.invoke(messages=prompt, thread=thread):
            last = str(response)
            thread = response.thread
        if thread:
            await thread.delete()
        return last or ""


__all__ = ["DrawioAgent"]
