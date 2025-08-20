from typing import Optional, List

from ..compat import AzureAIAgent
from ..plugins.drawio_plugin import DrawioPlugin


class BaseDrawSpecialist:
    def __init__(self, factory: "_AzureAgentFactory", name: str, instructions: str):
        self._factory = factory
        self._name = name
        self._instructions = instructions
        self._agent: Optional[AzureAIAgent] = None
        self._plugin = DrawioPlugin()

    async def _ensure(self):
        if self._agent is None:
            self._agent = await self._factory.create_agent(
                name=self._name,
                instructions=self._instructions,
                plugins=[self._plugin],
            )


class ContainerDrawAgent(BaseDrawSpecialist):
    def __init__(self, factory: "_AzureAgentFactory"):
        super().__init__(
            factory,
            name="draw-containers-agent",
            instructions=(
                "You build draw.io container cells using the build_containers function. Return only the concatenated XML."
            ),
        )

    async def build(self, layout_json: str) -> str:
        await self._ensure()
        prompt = (
            "Call build_containers with the provided layout_json, and return only the concatenated XML of container <mxCell> elements.\n"
            f"layout_json:\n{layout_json}"
        )
        thread = None
        last = None
        async for response in self._agent.invoke(messages=prompt, thread=thread):
            last = str(response)
            thread = response.thread
        if thread:
            await thread.delete()
        return last or ""


class NodeDrawAgent(BaseDrawSpecialist):
    def __init__(self, factory: "_AzureAgentFactory", types: List[str], suffix: str):
        self._types = types
        super().__init__(
            factory,
            name=f"draw-nodes-{suffix}",
            instructions=(
                "You build draw.io nodes for specific resource types using build_nodes_for_types. "
                "Return only the concatenated XML nodes."
            ),
        )

    async def build(self, parsed_json: str, layout_json: str) -> str:
        await self._ensure()
        prompt = (
            "Call build_nodes_for_types with the provided parsed_json, layout_json and types_json (JSON array). "
            "Return only the concatenated XML nodes.\n"
            f"parsed_json:\n{parsed_json}\nlayout_json:\n{layout_json}\ntypes_json:\n{__import__('json').dumps(self._types)}"
        )
        thread = None
        last = None
        async for response in self._agent.invoke(messages=prompt, thread=thread):
            last = str(response)
            thread = response.thread
        if thread:
            await thread.delete()
        return last or ""


class EdgeDrawAgent(BaseDrawSpecialist):
    def __init__(self, factory: "_AzureAgentFactory"):
        super().__init__(
            factory,
            name="draw-edges-agent",
            instructions=(
                "You build draw.io edges for connections using build_edges. Return only the concatenated XML edges."
            ),
        )

    async def build(self, parsed_json: str) -> str:
        await self._ensure()
        prompt = (
            "Call build_edges with the provided parsed_json. Return only the concatenated XML edges.\n"
            f"parsed_json:\n{parsed_json}"
        )
        thread = None
        last = None
        async for response in self._agent.invoke(messages=prompt, thread=thread):
            last = str(response)
            thread = response.thread
        if thread:
            await thread.delete()
        return last or ""


class DrawAssemblerAgent(BaseDrawSpecialist):
    def __init__(self, factory: "_AzureAgentFactory"):
        super().__init__(
            factory,
            name="draw-assembler-agent",
            instructions=(
                "You assemble draw.io XML using assemble_drawio. Return only the full XML."
            ),
        )

    async def assemble(self, containers_xml: str, nodes_xml: str, edges_xml: str, diagram_name: str = "TSA") -> str:
        await self._ensure()
        prompt = (
            "Call assemble_drawio with the provided fragments. Return only the final XML.\n"
            f"containers_xml:\n{containers_xml}\nNODES_START\n{nodes_xml}\nNODES_END\nedges_xml:\n{edges_xml}\ndiagram_name:{diagram_name}"
        )
        thread = None
        last = None
        async for response in self._agent.invoke(messages=prompt, thread=thread):
            last = str(response)
            thread = response.thread
        if thread:
            await thread.delete()
        return last or ""


__all__ = [
    "ContainerDrawAgent",
    "NodeDrawAgent",
    "EdgeDrawAgent",
    "DrawAssemblerAgent",
]
