import json
from typing import List, Dict, Tuple, Any

from ..compat import kernel_function
from ..models import Resource


class LayoutPlugin:
    @kernel_function(
        name="auto_layout",
        description=(
            "Given JSON with resources as returned by the YAML parser, compute positions and containers "
            "for a draw.io diagram. Input: JSON string with key 'resources'. Output: JSON string with keys "
            "positions (map name->{x,y,w,h}), containers (list of container nodes), parent_map (child->parent)."
        ),
    )
    def auto_layout(self, resources_json: str) -> str:
        data = json.loads(resources_json)
        resources = [
            Resource(
                name=r.get("name", ""),
                type=r.get("type", "Unknown"),
                label=r.get("label", r.get("name", "")),
                container=r.get("container", ""),
            )
            for r in data.get("resources", [])
        ]
        connections = data.get("connections", [])
        neighbors: Dict[str, set] = {}
        for c in connections:
            a = c.get("from") or c.get("from_name")
            b = c.get("to") or c.get("to_name")
            if not a or not b:
                continue
            neighbors.setdefault(a, set()).add(b)
            neighbors.setdefault(b, set()).add(a)
        type_order = [
            "Load Balancer",
            "Virtual Machine",
            "Private Endpoint",
            "Key Vault",
            "SQL Database",
            "Storage Account",
            "Azure Files",
        ]
        by_type: Dict[str, List[Resource]] = {t: [] for t in type_order}
        others: List[Resource] = []
        for r in resources:
            if r.type in by_type:
                by_type[r.type].append(r)
            else:
                others.append(r)
        if others:
            by_type["Other"] = others
            type_order.append("Other")
        x_start = 80
        y_start = 100
        x_gap = 260
        y_gap = 140
        width = 200
        height = 80
        max_rows_per_col = 8

        def degree(name: str) -> int:
            return len(neighbors.get(name, ()))

        for t in list(by_type.keys()):
            by_type[t].sort(key=lambda r: degree(r.name), reverse=True)

        row_for: Dict[str, int] = {}
        col_for: Dict[str, int] = {}
        used_rows: Dict[Tuple[str, int], set] = {}
        cols_used: Dict[str, int] = {t: 0 for t in by_type.keys()}

        from collections import Counter
        def pick_row_for(name: str, t: str) -> Tuple[int, int]:
            pref_rows = []
            for nb in neighbors.get(name, ()):
                if nb in row_for:
                    pref_rows.append(row_for[nb])
            if pref_rows:
                preferred = [r for r, _ in Counter(pref_rows).most_common()]
            else:
                preferred = list(range(max_rows_per_col))
            max_cols = cols_used[t]
            for row in preferred:
                for col in range(max_cols):
                    used = used_rows.setdefault((t, col), set())
                    if len(used) < max_rows_per_col and row not in used:
                        return row, col
            new_col = cols_used[t]
            cols_used[t] = new_col + 1
            used_rows.setdefault((t, new_col), set())
            for row in preferred:
                if row < max_rows_per_col:
                    return row, new_col
            return 0, new_col

        for t in type_order:
            for r in by_type.get(t, []):
                row, col = pick_row_for(r.name, t)
                row_for[r.name] = row
                col_for[r.name] = col
                used_rows[(t, col)].add(row)

        type_col_offset: Dict[str, int] = {}
        acc = 0
        for t in type_order:
            type_col_offset[t] = acc
            acc += max(cols_used.get(t, 0), 1 if by_type.get(t) else 0)

        positions: Dict[str, Dict[str, int]] = {}
        for t in type_order:
            for r in by_type.get(t, []):
                col = col_for[r.name]
                row = row_for[r.name]
                abs_col = type_col_offset[t] + col
                positions[r.name] = {
                    "x": x_start + abs_col * x_gap,
                    "y": y_start + row * y_gap,
                    "w": width,
                    "h": height,
                }
        rg_name = None
        rg_candidates: Dict[str, int] = {}
        for r in resources:
            c = r.container or ""
            if c.startswith("rg-"):
                rg_candidates[c] = rg_candidates.get(c, 0) + 1
        if rg_candidates:
            rg_name = max(rg_candidates.items(), key=lambda kv: kv[1])[0]
        else:
            rg_name = "Resource Group"
        containers: List[Dict[str, Any]] = []
        parent_map: Dict[str, str] = {}
        pe_names = [r.name for r in resources if r.type == "Private Endpoint" and r.name in positions]
        padding = 40

        def bbox(names: List[str]):
            xs: List[int] = []
            ys: List[int] = []
            ws: List[int] = []
            hs: List[int] = []
            for n in names:
                p = positions.get(n)
                if not p:
                    continue
                xs.append(p["x"])
                ys.append(p["y"])
                ws.append(p["w"])
                hs.append(p["h"])
            if not xs:
                return None
            min_x = min(xs) - padding
            min_y = min(ys) - padding
            max_x = max(x + w for x, w in zip(xs, ws)) + padding
            max_y = max(y + h for y, h in zip(ys, hs)) + padding
            return (min_x, min_y, max_x - min_x, max_y - min_y)

        name_to_container: Dict[str, str] = {r.name: (r.container or "") for r in resources}
        distinct_containers = sorted({c for c in name_to_container.values() if c and not c.startswith("rg-")})
        for cont_name in distinct_containers:
            child_names = [n for n, c in name_to_container.items() if c == cont_name and n in positions]
            cont_bb = bbox(child_names)
            if cont_bb is None:
                continue
            cid = f"ctr:{cont_name}"
            containers.append({
                "id": cid,
                "label": cont_name,
                "x": cont_bb[0],
                "y": cont_bb[1],
                "w": cont_bb[2],
                "h": cont_bb[3],
                "parent": None,
                "style": "swimlane;whiteSpace=wrap;html=1;rounded=1;fillColor=#eaf2ff;strokeColor=#7ea6e0;",
            })
            for n in child_names:
                parent_map[n] = cid
        pv_id = None
        pv_bbox = bbox(pe_names)
        if pv_bbox is not None:
            pv_id = "pvnet:private"
            containers.append({
                "id": pv_id,
                "label": "Private VNet",
                "x": pv_bbox[0],
                "y": pv_bbox[1],
                "w": pv_bbox[2],
                "h": pv_bbox[3],
                "parent": None,
                "style": "swimlane;whiteSpace=wrap;html=1;rounded=1;fillColor=#fff2cc;strokeColor=#d6b656;",
            })
            for n in pe_names:
                parent_map.setdefault(n, pv_id)

        rg_children = list(positions.keys())
        bb_all = bbox(rg_children)
        if bb_all is None:
            bb_all = (20, 20, 1200, 800)
        rg_id = f"rg:{rg_name}"
        containers.append({
            "id": rg_id,
            "label": rg_name,
            "x": bb_all[0] - 40,
            "y": bb_all[1] - 60,
            "w": bb_all[2] + 80,
            "h": bb_all[3] + 100,
            "parent": None,
            "style": "swimlane;whiteSpace=wrap;html=1;rounded=1;fillColor=#dae8fc;strokeColor=#6c8ebf;",
        })

        sub_id = "sub:Subscription"
        sub_pad = 60
        rg_cont = None
        for c in containers:
            if c["id"] == rg_id:
                rg_cont = c
                break
        if rg_cont is not None:
            sub_cont = {
                "id": sub_id,
                "label": "Subscription",
                "x": rg_cont["x"] - sub_pad,
                "y": rg_cont["y"] - sub_pad,
                "w": rg_cont["w"] + 2 * sub_pad,
                "h": rg_cont["h"] + 2 * sub_pad,
                "parent": None,
                "style": "swimlane;whiteSpace=wrap;html=1;rounded=1;fillColor=#f5f5f5;strokeColor=#666666;",
            }
            containers.insert(0, sub_cont)
            rg_cont["parent"] = sub_id

        for c in containers:
            if c["id"] != rg_id and c.get("parent") is None:
                if c["id"] != sub_id:
                    c["parent"] = rg_id
        for n in positions.keys():
            parent_map.setdefault(n, rg_id)

        cont_coords_abs = {c["id"]: (c["x"], c["y"]) for c in containers}
        for c in containers:
            pid = c.get("parent")
            if pid and pid in cont_coords_abs:
                px, py = cont_coords_abs[pid]
                c["x"] -= px
                c["y"] -= py
        for name, pos in positions.items():
            pid = parent_map.get(name)
            if pid and pid in cont_coords_abs:
                px, py = cont_coords_abs[pid]
                pos["x"] -= px
                pos["y"] -= py

        layout = {"positions": positions, "containers": containers, "parent_map": parent_map}
        print(layout)
        return json.dumps(layout)


__all__ = ["LayoutPlugin"]
