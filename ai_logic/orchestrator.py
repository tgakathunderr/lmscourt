import asyncio
import logging
import re
from typing import List, Dict, Callable
from .agents import LawyerAgent, JudgeAgent
from .tools import TOOLS

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CourtOrchestrator:
    def __init__(self):
        self.prosecution = [
            LawyerAgent("Chief Prosecutor", "Prosecution", "Present formal arguments. Use standard markdown for emphasis (bold/italic) but avoid technical symbols like pipes or code blocks."),
            LawyerAgent("Evidence Specialist", "Prosecution", "Support with facts using clear, professional markdown.")
        ]
        self.defense = [
            LawyerAgent("Lead Defender", "Defense", "Defend vigorously using standard markdown for emphasis."),
            LawyerAgent("Tactical Counsel", "Defense", "Assist with clear, professional language.")
        ]
        self.judges = [
            JudgeAgent(f"Justice {i+1}", "Provide rulings in formal prose with markdown emphasis.") for i in range(4)
        ]
        self.transcript = []

    def scrub_output(self, text: str) -> str:
        """Removes technical noise but keeps semantic markdown like bold/italic."""
        # Remove [TOOL: ...] tags
        text = re.sub(r"\[TOOL:.*?\]", "", text)
        # Remove Markdown Tables (but keep simple bolding/italics)
        text = re.sub(r"\|.*\|", "", text) 
        text = re.sub(r"[-:]{3,}", "", text) 
        # Remove technical code blocks
        text = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
        # Trim whitespace
        return text.strip()

    async def run_debate(self, case_description: str, event_callback: Callable = None, rounds: int = 2):
        async def emit(event_type: str, agent_name: str, content: str):
            clean_content = self.scrub_output(content)
            if not clean_content: return
            
            event = {"type": event_type, "agent": agent_name, "content": clean_content}
            self.transcript.append(event)
            if event_callback:
                try:
                    await event_callback(event)
                except Exception as e:
                    logger.error(f"Failed to emit event: {e}")

        await emit("system", "Court Clerk", f"The legal proceedings for **{case_description}** have officially commenced.")

        async def act_with_tools(agent, prompt):
            try:
                raw_response = await agent.act(prompt)
                if "[TOOL:" in raw_response:
                    match = re.search(r"\[TOOL:\s*(\w+):\s*(.*?)\]", raw_response)
                    if match:
                        tool_name = match.group(1).lower()
                        query = match.group(2).strip()
                        if tool_name in TOOLS:
                            tool_result = await TOOLS[tool_name](query)
                            raw_response = await agent.act(f"Context: {prompt}\n\nEvidence Found: {tool_result}\n\nFormulate your FINAL statement with appropriate markdown emphasis.")
                return raw_response
            except Exception as e:
                logger.error(f"Error in {agent.name}: {e}")
                return f"Statement withheld due to procedural error."

        # 1. Opening Statements
        tasks = [
            act_with_tools(self.prosecution[0], f"Opening statement: {case_description}"),
            act_with_tools(self.defense[0], f"Opening statement: {case_description}")
        ]
        results = await asyncio.gather(*tasks)
        await emit("argument", self.prosecution[0].name, results[0])
        await emit("argument", self.defense[0].name, results[1])

        # 2. Debate
        for r in range(1, rounds + 1):
            history = "\n".join([f"{e['agent']}: {e['content']}" for e in self.transcript if e['type'] in ['argument', 'rebuttal']])
            tasks = [
                act_with_tools(self.prosecution[0], f"Rebut opposition. Transcript:\n{history}"),
                act_with_tools(self.defense[0], f"Rebut opposition. Transcript:\n{history}")
            ]
            round_res = await asyncio.gather(*tasks)
            await emit("rebuttal", self.prosecution[0].name, round_res[0])
            await emit("rebuttal", self.defense[0].name, round_res[1])

        # 3. Deliberation
        full_trial = "\n".join([f"{e['agent']}: {e['content']}" for e in self.transcript if e['type'] in ['argument', 'rebuttal']])
        judge_tasks = [judge.act(f"Judicial opinion:\n{full_trial}") for judge in self.judges]
        opinions = await asyncio.gather(*judge_tasks)
        for i, opt in enumerate(opinions):
            await emit("deliberation", self.judges[i].name, opt)

        # 4. Verdict
        consensus = await self.judges[0].act("Consensus verdict based on opinions:\n" + "\n".join(opinions))
        await emit("verdict", "The High Court", consensus)

        await emit("system", "Court", "Trial adjourned.")
        return self.transcript
