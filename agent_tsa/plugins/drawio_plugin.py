import json
import uuid
from typing import List, Dict, Any

from ..compat import kernel_function
from ..models import Resource, Connection


class DrawioPlugin:
    @kernel_function(
        name="build_drawio",
        description=(
            "Build a draw.io XML from parsed TSA JSON and layout JSON. "
            "Inputs: parsed_json (from YAML parser) and layout_json (from layout). Output: draw.io XML string."
        ),
    )
    def build_drawio(self, parsed_json: str, layout_json: str) -> str:
        parsed = json.loads(parsed_json)
        layout = json.loads(layout_json)
        resources = [
            Resource(
                name=r.get("name", ""),
                type=r.get("type", "Unknown"),
                label=r.get("label", r.get("name", "")),
                container=r.get("container", ""),
            )
            for r in parsed.get("resources", [])
        ]
        connections = [
            Connection(
                from_name=c.get("from", ""),
                to_name=c.get("to", ""),
                style=c.get("style", ""),
                label=c.get("label", ""),
            )
            for c in parsed.get("connections", [])
        ]
        positions: Dict[str, Dict[str, int]] = layout.get("positions", {})
        containers: List[Dict[str, Any]] = layout.get("containers", [])
        parent_map: Dict[str, str] = layout.get("parent_map", {})

        def mxcell_edge(
            cell_id: str,
            source: str,
            target: str,
            label: str = "",
            style: str = "endArrow=block;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;",
        ) -> str:
            esc_label = (
                label.replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
                .replace('"', "&quot;")
            )
            label_attr = f' value="{esc_label}"' if esc_label else ""
            return (
                f'<mxCell id="{cell_id}"{label_attr} style="{style}" edge="1" parent="1" source="{source}" target="{target}">'
                f"<mxGeometry relative=\"1\" as=\"geometry\"/></mxCell>"
            )

        nodes_xml: List[str] = []
        for cont in containers:
            cid = cont["id"]
            parent = cont.get("parent") or "1"
            style = cont.get("style", "swimlane;whiteSpace=wrap;html=1;")
            val = cont.get("label", cid)
            nodes_xml.append(
                f'<mxCell id="{cid}" value="{val}" style="{style}" vertex="1" parent="{parent}"><mxGeometry x="{cont["x"]}" y="{cont["y"]}" width="{cont["w"]}" height="{cont["h"]}" as="geometry"/></mxCell>'
            )

        type_styles = {
            "Load Balancer": "shape=process;rounded=1;whiteSpace=wrap;html=1;fillColor=#dae8fc;strokeColor=#6c8ebf;",
            "Virtual Machine": "shape=process;rounded=1;whiteSpace=wrap;html=1;fillColor=#d5e8d4;strokeColor=#82b366;",
            "Private Endpoint": "shape=process;rounded=1;whiteSpace=wrap;html=1;fillColor=#fff2cc;strokeColor=#d6b656;",
            "Key Vault": "shape=process;rounded=1;whiteSpace=wrap;html=1;fillColor=#ffe6cc;strokeColor=#d79b00;",
            "SQL Database": "shape=process;rounded=1;whiteSpace=wrap;html=1;fillColor=#e1d5e7;strokeColor=#9673a6;",
            "Storage Account": "shape=process;rounded=1;whiteSpace=wrap;html=1;fillColor=#f8cecc;strokeColor=#b85450;",
            "Azure Files": "shape=process;rounded=1;whiteSpace=wrap;html=1;fillColor=#f5f5f5;strokeColor=#666666;",
        }

        for r in resources:
            pos = positions.get(r.name, {"x": 40, "y": 40, "w": 200, "h": 80})
            cell_id = r.name
            parent = parent_map.get(r.name, "1")
            esc_val = (
                f"{r.label}\n({r.type})".replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
                .replace('"', "&quot;")
            )
            style = type_styles.get(r.type, "rounded=1;whiteSpace=wrap;html=1;")
            nodes_xml.append(
                f'<mxCell id="{cell_id}" value="{esc_val}" style="{style}" vertex="1" parent="{parent}"><mxGeometry x="{pos["x"]}" y="{pos["y"]}" width="{pos["w"]}" height="{pos["h"]}" as="geometry"/></mxCell>'
            )

        edges_xml: List[str] = []
        for idx, c in enumerate(connections, start=1):
            eid = f"e{idx}"
            style = "endArrow=block;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;"
            if "Private Link" in c.style:
                style += "strokeColor=#00A1F1;dashed=1;"
            edges_xml.append(
                mxcell_edge(cell_id=eid, source=c.from_name, target=c.to_name, label=c.label or "", style=style)
            )

        diagram_id = str(uuid.uuid4())
        xml_parts = [
            "<mxfile host=\"app.diagrams.net\">",
            f"<diagram id=\"{diagram_id}\" name=\"TSA\">",
            "<mxGraphModel>",
            "<root>",
            "<mxCell id=\"0\"/>",
            "<mxCell id=\"1\" parent=\"0\"/>",
            *nodes_xml,
            *edges_xml,
            "</root>",
            "</mxGraphModel>",
            "</diagram>",
            "</mxfile>",
        ]
        return "".join(xml_parts)


    @kernel_function(
        name="build_containers",
        description=(
            "Build draw.io container cells from layout JSON only. Returns a concatenated XML string of <mxCell> nodes."
        ),
    )
    def build_containers(self, layout_json: str) -> str:
        layout = json.loads(layout_json)
        containers = layout.get("containers", [])
        nodes_xml: List[str] = []
        for cont in containers:
            cid = cont["id"]
            parent = cont.get("parent") or "1"
            style = cont.get("style", "swimlane;whiteSpace=wrap;html=1;")
            val = cont.get("label", cid)
            nodes_xml.append(
                f'<mxCell id="{cid}" value="{val}" style="{style}" vertex="1" parent="{parent}"><mxGeometry x="{cont["x"]}" y="{cont["y"]}" width="{cont["w"]}" height="{cont["h"]}" as="geometry"/></mxCell>'
            )
        return "".join(nodes_xml)

    @kernel_function(
        name="build_nodes_for_types",
        description=(
            "Build draw.io nodes for a subset of resource types. Inputs: parsed_json, layout_json, types_json (JSON list of types). "
            "Returns concatenated XML string of <mxCell> nodes for matching resources."
        ),
    )
    def build_nodes_for_types(self, parsed_json: str, layout_json: str, types_json: str) -> str:
        parsed = json.loads(parsed_json)
        layout = json.loads(layout_json)
        want_types = set(json.loads(types_json) or [])
        resources = [
            Resource(
                name=r.get("name", ""),
                type=r.get("type", "Unknown"),
                label=r.get("label", r.get("name", "")),
                container=r.get("container", ""),
            )
            for r in parsed.get("resources", [])
            if (r.get("type") in want_types)
        ]
        positions: Dict[str, Dict[str, int]] = layout.get("positions", {})
        parent_map: Dict[str, str] = layout.get("parent_map", {})

        type_styles = {
            "Load Balancer": "shape=process;rounded=1;whiteSpace=wrap;html=1;fillColor=#dae8fc;strokeColor=#6c8ebf;",
            "Virtual Machine": "shape=process;rounded=1;whiteSpace=wrap;html=1;fillColor=#d5e8d4;strokeColor=#82b366;",
            "Private Endpoint": "shape=process;rounded=1;whiteSpace=wrap;html=1;fillColor=#fff2cc;strokeColor=#d6b656;",
            "Key Vault": "shape=process;rounded=1;whiteSpace=wrap;html=1;fillColor=#ffe6cc;strokeColor=#d79b00;",
            "SQL Database": "shape=process;rounded=1;whiteSpace=wrap;html=1;fillColor=#e1d5e7;strokeColor=#9673a6;",
            "Storage Account": "shape=process;rounded=1;whiteSpace=wrap;html=1;fillColor=#f8cecc;strokeColor=#b85450;",
            "Azure Files": "shape=process;rounded=1;whiteSpace=wrap;html=1;fillColor=#f5f5f5;strokeColor=#666666;",
        }

        nodes_xml: List[str] = []
        for r in resources:
            pos = positions.get(r.name, {"x": 40, "y": 40, "w": 200, "h": 80})
            cell_id = r.name
            parent = parent_map.get(r.name, "1")
            esc_val = (
                f"{r.label}\n({r.type})".replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
                .replace('"', "&quot;")
            )
            style = type_styles.get(r.type, "rounded=1;whiteSpace=wrap;html=1;")
            nodes_xml.append(
                f'<mxCell id="{cell_id}" value="{esc_val}" style="{style}" vertex="1" parent="{parent}"><mxGeometry x="{pos["x"]}" y="{pos["y"]}" width="{pos["w"]}" height="{pos["h"]}" as="geometry"/></mxCell>'
            )
        return "".join(nodes_xml)

    @kernel_function(
        name="build_edges",
        description=(
            "Build draw.io edges for all connections in parsed_json. Returns concatenated XML string of edge <mxCell> elements."
        ),
    )
    def build_edges(self, parsed_json: str) -> str:
        parsed = json.loads(parsed_json)
        connections = [
            Connection(
                from_name=c.get("from", ""),
                to_name=c.get("to", ""),
                style=c.get("style", ""),
                label=c.get("label", ""),
            )
            for c in parsed.get("connections", [])
        ]

        def mxcell_edge(
            cell_id: str,
            source: str,
            target: str,
            label: str = "",
            style: str = "endArrow=block;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;",
        ) -> str:
            esc_label = (
                label.replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
                .replace('"', "&quot;")
            )
            label_attr = f' value="{esc_label}"' if esc_label else ""
            return (
                f'<mxCell id="{cell_id}"{label_attr} style="{style}" edge="1" parent="1" source="{source}" target="{target}">'
                f"<mxGeometry relative=\"1\" as=\"geometry\"/></mxCell>"
            )

        edges_xml: List[str] = []
        for idx, c in enumerate(connections, start=1):
            eid = f"e{idx}"
            style = "endArrow=block;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;"
            if "Private Link" in c.style:
                style += "strokeColor=#00A1F1;dashed=1;"
            edges_xml.append(
                mxcell_edge(cell_id=eid, source=c.from_name, target=c.to_name, label=c.label or "", style=style)
            )
        return "".join(edges_xml)


    @kernel_function(
        name="assemble_drawio",
        description=(
            "Assemble a full draw.io XML from prebuilt containers, nodes, and edges XML fragments. "
            "Inputs: containers_xml, nodes_xml, edges_xml, and optional diagram_name. Output: full draw.io XML string."
        ),
    )
    def assemble_drawio(self, containers_xml: str, nodes_xml: str, edges_xml: str, diagram_name: str = "TSA") -> str:
        diagram_id = str(uuid.uuid4())
        xml_parts = [
            "<mxfile host=\"app.diagrams.net\">",
            f"<diagram id=\"{diagram_id}\" name=\"{diagram_name}\">",
            "<mxGraphModel>",
            "<root>",
            "<mxCell id=\"0\"/>",
            "<mxCell id=\"1\" parent=\"0\"/>",
            containers_xml,
            nodes_xml,
            edges_xml,
            "</root>",
            "</mxGraphModel>",
            "</diagram>",
            "</mxfile>",
        ]
        return "".join(xml_parts)


__all__ = ["DrawioPlugin"]
