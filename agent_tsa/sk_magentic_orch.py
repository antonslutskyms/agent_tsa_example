import os
import sys
import asyncio
from typing import List

if __package__ in (None, ""):
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from agent_tsa.agents.supervisor import Supervisor
    from agent_tsa.compat import (
        MagenticOrchestration,
        StandardMagenticManager,
        InProcessRuntime,
        AzureChatCompletion,
        ChatMessageContent,
        AuthorRole,
    )
else:
    from .agents.supervisor import Supervisor
    from .compat import (
        MagenticOrchestration,
        StandardMagenticManager,
        InProcessRuntime,
        AzureChatCompletion,
        ChatMessageContent,
        AuthorRole,
    )


async def _amain(argv: List[str]) -> int:
    base_dir = os.path.dirname(os.path.abspath(__file__))
    default_yaml = os.path.join(base_dir, "data", "4402 TSA YAML full.yaml")
    yaml_path = argv[1] if len(argv) > 1 else default_yaml
    import datetime
    base_name = os.path.splitext(os.path.basename(yaml_path))[0]
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    out_dir = os.path.dirname(yaml_path) or base_dir
    out_path = os.path.join(out_dir, f"{base_name}_{ts}.drawio")
    print("[magentic] Starting TSA orchestration")
    print(f"[magentic] YAML input: {yaml_path}")
    print(f"[magentic] Output draw.io: {out_path}")

    if MagenticOrchestration is None or StandardMagenticManager is None:
        print("Magentic orchestration is not available in the installed Semantic Kernel.")
        return 2
    if InProcessRuntime is None or AzureChatCompletion is None:
        print("Semantic Kernel runtime or AzureChatCompletion not available.")
        return 2

    print("[magentic] Creating supervisor and agents")
    sup = Supervisor()
    file_agent = sup.file_agent
    yaml_agent = sup.yaml_agent
    layout_agent = sup.layout_agent
    drawio_agent = sup.drawio_agent

    print("[magentic] Creating manager chat completion service")
    manager_chat = AzureChatCompletion()

    print("[magentic] Ensuring underlying Azure agents exist")
    await file_agent._ensure()
    await yaml_agent._ensure()
    await layout_agent._ensure()
    await drawio_agent._ensure()

    members = [
        file_agent._agent,
        yaml_agent._agent,
        layout_agent._agent,
        drawio_agent._agent,
    ]
    try:
        member_names = [getattr(m, 'name', None) or getattr(getattr(m, 'definition', None), 'name', '<unnamed>') for m in members]
    except Exception:
        member_names = ['<agent>'] * len(members)
    print(f"[magentic] Members ready ({len(members)}): {', '.join(member_names)}")


    print('[magentic] Creating orchestration')
    orchestration = MagenticOrchestration(
        members=members,
        manager=StandardMagenticManager(
            chat_completion_service=manager_chat,
        ),
    )

    print('[magentic] Starting runtime')
    runtime = InProcessRuntime()
    runtime.start()

    task = (
        "You are a multi-agent system that transforms a TSA YAML into a draw.io diagram. "
        "Process: 1) File agent reads YAML path provided. 2) YAML parser parses to JSON. "
        "3) Layout agent computes layout JSON. 4) Drawio agent builds XML and file agent writes it to the output path. "
        f"YAML path: {yaml_path}. Output path: {out_path}. Return only a short status when complete."
    )

    print('[magentic] Invoking orchestration task')
    result = await orchestration.invoke(task=task, runtime=runtime)
    print('[magentic] Waiting for result')
    await result.get()
    print('[magentic] Orchestration finished')

    # Stop runtime to avoid lingering sessions
    try:
        runtime.stop()
    except Exception:
        pass

    created = os.path.exists(out_path) and os.path.getsize(out_path) > 0
    if not created:
        print('[magentic] Expected output file not found after orchestration. Falling back to local plugin pipeline...')
        try:
            with open(yaml_path, 'r', encoding='utf-8') as f:
                yaml_text = f.read()
            try:
                if __package__ in (None, ''):
                    from agent_tsa.plugins.yaml_parser_plugin import YAMLParserPlugin
                    from agent_tsa.plugins.layout_plugin import LayoutPlugin
                    from agent_tsa.plugins.drawio_plugin import DrawioPlugin
                else:
                    from .plugins.yaml_parser_plugin import YAMLParserPlugin
                    from .plugins.layout_plugin import LayoutPlugin
                    from .plugins.drawio_plugin import DrawioPlugin
            except Exception:
                from agent_tsa.plugins.yaml_parser_plugin import YAMLParserPlugin
                from agent_tsa.plugins.layout_plugin import LayoutPlugin
                from agent_tsa.plugins.drawio_plugin import DrawioPlugin
            parsed_json = YAMLParserPlugin().parse(yaml_text)
            layout_json = LayoutPlugin().auto_layout(parsed_json)
            xml = DrawioPlugin().build_drawio(parsed_json, layout_json)
            os.makedirs(os.path.dirname(out_path) or '.', exist_ok=True)
            with open(out_path, 'w', encoding='utf-8') as f:
                f.write(xml)
            created = os.path.exists(out_path) and os.path.getsize(out_path) > 0
        except Exception as e:
            print(f'[magentic] Local fallback failed: {e}')

    await sup.factory.cleanup()
    print('[magentic] Cleaned up remote agents')
    if created:
        print(f"Generated draw.io diagram: {out_path}")
        return 0
    else:
        print(f"[magentic] Failed to generate draw.io at: {out_path}")
        return 1


def main(argv: List[str]) -> int:
    try:
        return asyncio.run(_amain(argv))
    except RuntimeError:
        loop = asyncio.get_event_loop()
        return loop.run_until_complete(_amain(argv))


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
