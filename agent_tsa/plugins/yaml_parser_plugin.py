import json
from typing import List, Dict, Optional

from ..compat import kernel_function
from ..models import Resource, Connection


class YAMLParserPlugin:
    def _strip_quotes(self, s: str) -> str:
        s = s.strip()
        if len(s) >= 2 and ((s[0] == s[-1] == '"') or (s[0] == s[-1] == "'")):
            return s[1:-1]
        return s

    @kernel_function(
        name="parse",
        description=(
            "Parse a constrained YAML text describing resources and connections. "
            "Return a JSON string with shape {resources:[{name,type,label,container}], connections:[{from,to,style,label}]}"
        ),
    )
    def parse(self, yaml_text: str) -> str:
        resources: List[Resource] = []
        connections: List[Connection] = []
        lines = yaml_text.splitlines()
        path: List[str] = []
        in_resources = False
        in_connections = False
        current_res: Optional[Dict[str, str]] = None
        res_level: Optional[int] = None
        current_conn: Optional[Dict[str, str]] = None
        conn_level: Optional[int] = None

        def level_from_indent(indent: int) -> int:
            return indent // 2

        def add_kv_to(d: Dict[str, str], kv: str) -> None:
            if ":" in kv:
                k, v = kv.split(":", 1)
                d[k.strip()] = self._strip_quotes(v.strip())

        for raw in lines:
            if not raw.strip() or raw.strip().startswith("#"):
                continue
            indent = len(raw) - len(raw.lstrip(" "))
            lvl = level_from_indent(indent)
            content = raw.strip()

            while len(path) > lvl:
                popped = path.pop()
                if popped == "resources" and in_resources:
                    if current_res:
                        resources.append(
                            Resource(
                                name=current_res.get("name", ""),
                                type=current_res.get("type", "Unknown"),
                                label=current_res.get("label", current_res.get("name", "")),
                                container=current_res.get("container", ""),
                            )
                        )
                    in_resources = False
                    current_res = None
                    res_level = None
                if popped == "connections" and in_connections:
                    if current_conn:
                        connections.append(
                            Connection(
                                from_name=current_conn.get("from", ""),
                                to_name=current_conn.get("to", ""),
                                style=current_conn.get("style", ""),
                                label=current_conn.get("label", ""),
                            )
                        )
                    in_connections = False
                    current_conn = None
                    conn_level = None

            if content.endswith(":") and not content.startswith("- "):
                key = content[:-1].strip()
                if len(path) == lvl:
                    path.append(key)
                else:
                    if len(path) > lvl:
                        path = path[:lvl]
                    path.append(key)
                in_resources = key == "resources" or in_resources
                in_connections = key == "connections" or in_connections
                continue

            if content.startswith("- "):
                after_dash = content[2:].strip()
                if path and path[-1] == "resources":
                    if current_res:
                        resources.append(
                            Resource(
                                name=current_res.get("name", ""),
                                type=current_res.get("type", "Unknown"),
                                label=current_res.get("label", current_res.get("name", "")),
                                container=current_res.get("container", ""),
                            )
                        )
                    current_res = {}
                    res_level = lvl
                    if after_dash:
                        add_kv_to(current_res, after_dash)
                    in_resources = True
                    continue
                if path and path[-1] == "connections":
                    if current_conn:
                        connections.append(
                            Connection(
                                from_name=current_conn.get("from", ""),
                                to_name=current_conn.get("to", ""),
                                style=current_conn.get("style", ""),
                                label=current_conn.get("label", ""),
                            )
                        )
                    current_conn = {}
                    conn_level = lvl
                    if after_dash:
                        add_kv_to(current_conn, after_dash)
                    in_connections = True
                    continue

            if ":" in content:
                if in_resources and current_res is not None and (res_level is not None) and lvl > res_level:
                    add_kv_to(current_res, content)
                    continue
                if in_connections and current_conn is not None and (conn_level is not None) and lvl > conn_level:
                    add_kv_to(current_conn, content)
                    continue

        if current_res:
            resources.append(
                Resource(
                    name=current_res.get("name", ""),
                    type=current_res.get("type", "Unknown"),
                    label=current_res.get("label", current_res.get("name", "")),
                    container=current_res.get("container", ""),
                )
            )
        if current_conn:
            connections.append(
                Connection(
                    from_name=current_conn.get("from", ""),
                    to_name=current_conn.get("to", ""),
                    style=current_conn.get("style", ""),
                    label=current_conn.get("label", ""),
                )
            )

        seen: Dict[str, Resource] = {}
        for r in resources:
            if r.name:
                seen[r.name] = r
        resources = list(seen.values())
        out = {
            "resources": [
                {"name": r.name, "type": r.type, "label": r.label, "container": r.container}
                for r in resources
            ],
            "connections": [
                {"from": c.from_name, "to": c.to_name, "style": c.style, "label": c.label}
                for c in connections
            ],
        }
        return json.dumps(out)


__all__ = ["YAMLParserPlugin"]
