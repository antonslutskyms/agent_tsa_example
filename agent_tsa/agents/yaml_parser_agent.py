from typing import Optional

from ..compat import AzureAIAgent
from ..plugins.yaml_parser_plugin import YAMLParserPlugin


class YAMLParserAgent:
    def __init__(self, factory: "_AzureAgentFactory"):
        self._factory = factory
        self._agent: Optional[AzureAIAgent] = None

    async def _ensure(self):
        if self._agent is None:
            plugin = YAMLParserPlugin()
            self._agent = await self._factory.create_agent(
                name="yaml-parser-agent",
                instructions=(
                    "You parse the provided YAML using your parse function and return a compact JSON with keys "
                    "resources and connections. Reply with JSON only."
                ),
                plugins=[plugin],
            )

    async def parse(self, yaml_text: str) -> str:
        await self._ensure()
        prompt = "Call the parse function with the YAML below and return only the resulting JSON.\nYAML:\n" + yaml_text
        thread = None
        last = None
        async for response in self._agent.invoke(messages=prompt, thread=thread):
            last = str(response)
            thread = response.thread
        if thread:
            await thread.delete()
        return last or "{}"


__all__ = ["YAMLParserAgent"]
