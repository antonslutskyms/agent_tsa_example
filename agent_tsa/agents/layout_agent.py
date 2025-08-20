from typing import Optional

from ..compat import AzureAIAgent
from ..plugins.layout_plugin import LayoutPlugin


class LayoutAgent:
    def __init__(self, factory: "_AzureAgentFactory"):
        self._factory = factory
        self._agent: Optional[AzureAIAgent] = None

    async def _ensure(self):
        if self._agent is None:
            plugin = LayoutPlugin()
            self._agent = await self._factory.create_agent(
                name="layout-agent",
                instructions=(
                    "You compute auto-layout for resources using your auto_layout function. Always return the JSON "
                    "string produced by the function without modification."
                ),
                plugins=[plugin],
            )

    async def auto_layout(self, parsed_json: str) -> str:
        await self._ensure()
        prompt = "Use auto_layout on the following JSON (with 'resources') and return only the resulting JSON.\nJSON:\n" + parsed_json
        thread = None
        last = None
        async for response in self._agent.invoke(messages=prompt, thread=thread):
            last = str(response)
            thread = response.thread
        if thread:
            await thread.delete()
        return last or "{}"


__all__ = ["LayoutAgent"]
