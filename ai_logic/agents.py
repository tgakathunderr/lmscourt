from .ollama_client import client
import asyncio

class Agent:
    def __init__(self, name, role, system_prompt):
        self.name = name
        self.role = role
        self.system_prompt = system_prompt

    async def act(self, input_text):
        response = await client.generate_response(input_text, system_prompt=self.system_prompt)
        return response

class LawyerAgent(Agent):
    def __init__(self, name, team, system_prompt):
        role = f"{team} Lawyer"
        super().__init__(name, role, system_prompt)
        self.team = team

class JudgeAgent(Agent):
    def __init__(self, name, system_prompt):
        super().__init__(name, "Judge", system_prompt)
