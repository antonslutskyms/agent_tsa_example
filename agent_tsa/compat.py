
try:
    from azure.identity.aio import DefaultAzureCredential  # type: ignore
    from semantic_kernel.functions import kernel_function  # type: ignore
    try:
        from semantic_kernel.agents import AzureAIAgent  # type: ignore
        from semantic_kernel.agents import AgentGroupChat  # type: ignore
    except Exception:
        try:
            from semantic_kernel.agents.open_ai import AzureAIAgent  # type: ignore
            from semantic_kernel.agents.group_chat import AgentGroupChat  # type: ignore
        except Exception:
            from semantic_kernel.agents.open_ai import AzureAIAgent  # type: ignore
            AgentGroupChat = None  # type: ignore
    # Optional Magentic imports (available in recent Semantic Kernel versions)
    try:
        from semantic_kernel.agents import (  # type: ignore
            MagenticOrchestration,
            StandardMagenticManager,
        )
        from semantic_kernel.agents.runtime import InProcessRuntime  # type: ignore
        from semantic_kernel.connectors.ai.open_ai import AzureChatCompletion  # type: ignore
        from semantic_kernel.contents import ChatMessageContent, AuthorRole  # type: ignore
    except Exception:
        MagenticOrchestration = None  # type: ignore
        StandardMagenticManager = None  # type: ignore
        InProcessRuntime = None  # type: ignore
        AzureChatCompletion = None  # type: ignore
        ChatMessageContent = None  # type: ignore
        AuthorRole = None  # type: ignore
except Exception:
    def kernel_function(*args, **kwargs):  # type: ignore
        def deco(fn):
            return fn
        return deco
    AzureAIAgent = object  # type: ignore
    DefaultAzureCredential = object  # type: ignore
    MagenticOrchestration = None  # type: ignore
    StandardMagenticManager = None  # type: ignore
    InProcessRuntime = None  # type: ignore
    AzureChatCompletion = None  # type: ignore
    ChatMessageContent = None  # type: ignore
    AuthorRole = None  # type: ignore

__all__ = [
    "DefaultAzureCredential",
    "kernel_function",
    "AzureAIAgent",
    "MagenticOrchestration",
    "StandardMagenticManager",
    "InProcessRuntime",
    "AzureChatCompletion",
    "ChatMessageContent",
    "AuthorRole",
]
