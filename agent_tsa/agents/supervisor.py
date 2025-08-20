from .factory import AzureAgentFactory
from .file_agent import FileAgent
from .yaml_parser_agent import YAMLParserAgent
from .layout_agent import LayoutAgent
from .drawio_agent import DrawioAgent
from .drawio_specialists import (
    ContainerDrawAgent,
    NodeDrawAgent,
    EdgeDrawAgent,
    DrawAssemblerAgent,
)


class Supervisor:
    def __init__(self):
        self.factory = AzureAgentFactory()
        self.file_agent = FileAgent(self.factory)
        self.yaml_agent = YAMLParserAgent(self.factory)
        self.layout_agent = LayoutAgent(self.factory)
        self.drawio_agent = DrawioAgent(self.factory)
        self.draw_containers = ContainerDrawAgent(self.factory)
        self.draw_nodes_lb = NodeDrawAgent(self.factory, ["Load Balancer"], suffix="lb")
        self.draw_nodes_vm = NodeDrawAgent(self.factory, ["Virtual Machine"], suffix="vm")
        self.draw_nodes_db = NodeDrawAgent(self.factory, ["SQL Database"], suffix="db")
        self.draw_nodes_kv = NodeDrawAgent(self.factory, ["Key Vault"], suffix="kv")
        self.draw_nodes_pe = NodeDrawAgent(self.factory, ["Private Endpoint"], suffix="pe")
        self.draw_edges = EdgeDrawAgent(self.factory)
        self.draw_assembler = DrawAssemblerAgent(self.factory)

    async def run(self, yaml_path: str, out_drawio_path: str) -> None:
        yaml_text = await self.file_agent.read_text(yaml_path)
        parsed_json = await self.yaml_agent.parse(yaml_text)
        layout_json = await self.layout_agent.auto_layout(parsed_json)
        containers_xml = await self.draw_containers.build(layout_json)
        nodes_xml_parts = [
            await self.draw_nodes_lb.build(parsed_json, layout_json),
            await self.draw_nodes_vm.build(parsed_json, layout_json),
            await self.draw_nodes_db.build(parsed_json, layout_json),
            await self.draw_nodes_kv.build(parsed_json, layout_json),
            await self.draw_nodes_pe.build(parsed_json, layout_json),
        ]
        nodes_xml = "".join([p for p in nodes_xml_parts if p])
        edges_xml = await self.draw_edges.build(parsed_json)
        drawio_xml = await self.draw_assembler.assemble(containers_xml, nodes_xml, edges_xml, diagram_name="TSA")
        await self.file_agent.write_text(out_drawio_path, drawio_xml)
        await self.factory.cleanup()


__all__ = ["Supervisor"]
