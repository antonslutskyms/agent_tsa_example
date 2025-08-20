import os
from typing import List, Any

from ..compat import AzureAIAgent, DefaultAzureCredential


class AzureAgentFactory:
    def __init__(self) -> None:
        self._client = None
        self._created: List[AzureAIAgent] = []

    async def get_client(self):
        if self._client is None:
            endpoint = os.environ.get("PROJECT_ENDPOINT")
            cred = DefaultAzureCredential()
            self._client = AzureAIAgent.create_client(credential=cred, endpoint=endpoint)
        return self._client

    async def create_agent(self, name: str, instructions: str, plugins: List[Any]):
        client = await self.get_client()
        model = os.environ.get("MODEL_DEPLOYMENT_NAME")
        definition = await client.agents.create_agent(model=model, name=name, instructions=instructions, description=name)
        agent = AzureAIAgent(client=client, definition=definition, plugins=plugins)
        self._created.append(agent)
        return agent

    async def cleanup(self):
        if self._client is None:
            return
        for agent in list(self._created):
            try:
                await self._client.agents.delete_agent(agent.id)
            except Exception:
                pass
        self._created.clear()


__all__ = ["AzureAgentFactory"]
