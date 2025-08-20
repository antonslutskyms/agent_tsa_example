import os
import sys
import asyncio
from typing import List

if __package__ in (None, ""):
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from agent_tsa.agents.supervisor import Supervisor  # type: ignore
else:
    from .agents.supervisor import Supervisor


async def _amain(argv: List[str]) -> int:
    base_dir = os.path.dirname(os.path.abspath(__file__))
    default_yaml = os.path.join(base_dir, "data", "4402 TSA YAML full.yaml")
    yaml_path = argv[1] if len(argv) > 1 else default_yaml
    import datetime
    base_name = os.path.splitext(os.path.basename(yaml_path))[0]
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    out_dir = os.path.dirname(yaml_path) or base_dir
    out_path = os.path.join(out_dir, f"{base_name}_{ts}.drawio")
    sup = Supervisor()
    await sup.run(yaml_path, out_path)
    print(f"Generated draw.io diagram: {out_path}")
    return 0


def main(argv: List[str]) -> int:
    try:
        return asyncio.run(_amain(argv))
    except RuntimeError:
        loop = asyncio.get_event_loop()
        return loop.run_until_complete(_amain(argv))


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
