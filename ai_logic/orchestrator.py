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
            LawyerAgent("Chief Prosecutor", "Prosecution", "Lead the charge. Use evidence. Format your responses as formal legal arguments. Do not include internal tool calls in your final output text."),
            LawyerAgent("Evidence Specialist", "Prosecution", "Support with facts and data. Be precise.")
        ]
        self.defense = [
            LawyerAgent("Lead Defender", "Defense", "Defend vigorously. Challenge every prosecution point. Formal legal tone."),
            LawyerAgent("Tactical Counsel", "Defense", "Support the defense with specific counter-evidence.")
        ]
        self.judges = [
            JudgeAgent(f"Justice {i+1}", "Preside with extreme impartiality and wisdom.") for i in range(4)
        ]
        self.transcript = []

    def scrub_output(self, text: str) -> str:
        """Removes internal tool calls, markdown code blocks, and other technical noise."""
        # Remove [TOOL: ...] tags
        text = re.sub(r"\[TOOL:.*?\]", "", text)
        # Remove ```markdown or ``` tags
        text = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
        # Remove triple backticks
        text = text.replace("```", "")
        # Trim whitespace
        return text.strip()

    async def run_debate(self, case_description: str, event_callback: Callable = None, rounds: int = 2):
        async def emit(event_type: str, agent_name: str, content: str):
            clean_content = self.scrub_output(content)
            if not clean_content: return # Don't send empty messages after scrubbing
            
            event = {"type": event_type, "agent": agent_name, "content": clean_content}
            self.transcript.append(event)
            logger.info(f"[{event_type}] {agent_name}: {clean_content[:50]}...")
            if event_callback:
                try:
                    await event_callback(event)
                except Exception as e:
                    logger.error(f"Failed to emit event: {e}")

        await emit("system", "Court Clerk", f"Gavel strikes. The trial concerning '{case_description}' is now in session.")

        async def act_with_tools(agent, prompt):
            try:
                raw_response = await agent.act(prompt)
                # Handle tool calls internally, but only return the final "clean" response
                if "[TOOL:" in raw_response:
                    match = re.search(r"\[TOOL:\s*(\w+):\s*(.*?)\]", raw_response)
                    if match:
                        tool_name = match.group(1).lower()
                        query = match.group(2).strip()
                        if tool_name in TOOLS:
                            tool_result = await TOOLS[tool_name](query)
                            # Get a final polished response using the tool data
                            raw_response = await agent.act(f"Context: {prompt}\n\nEvidence Found ({tool_name}): {tool_result}\n\nUse this evidence to formulate your FINAL argument. DO NOT show the tool call tag in your response.")
                return raw_response
            except Exception as e:
                logger.error(f"Error in {agent.name}: {e}")
                return f"Statement withheld due to procedural error: {str(e)}"

        # 1. Statements
        await emit("system", "Court", "The floor is open for opening statements.")
        tasks = [
            act_with_tools(self.prosecution[0], f"Present opening statement for: {case_description}"),
            act_with_tools(self.defense[0], f"Present opening statement for: {case_description}")
        ]
        results = await asyncio.gather(*tasks)
        await emit("argument", self.prosecution[0].name, results[0])
        await emit("argument", self.defense[0].name, results[1])

        # 2. Iterative Confrontation
        for r in range(1, rounds + 1):
            history = "\n".join([f"{e['agent']}: {e['content']}" for e in self.transcript if e['type'] in ['argument', 'rebuttal']])
            
            tasks = [
                act_with_tools(self.prosecution[0], f"Rebut opposition's latest points. Transcript:\n{history}"),
                act_with_tools(self.defense[0], f"Rebut opposition's latest points. Transcript:\n{history}")
            ]
            round_res = await asyncio.gather(*tasks)
            await emit("rebuttal", self.prosecution[0].name, round_res[0])
            await emit("rebuttal", self.defense[0].name, round_res[1])

        # 3. Deliberation
        await emit("system", "Court", "The Judiciary Panel will now deliberate.")
        full_trial = "\n".join([f"{e['agent']}: {e['content']}" for e in self.transcript if e['type'] in ['argument', 'rebuttal']])
        
        judge_tasks = [judge.act(f"Provide a definitive ruling based on this trial record:\n{full_trial}") for judge in self.judges]
        opinions = await asyncio.gather(*judge_tasks)
        
        for i, opt in enumerate(opinions):
            await emit("deliberation", self.judges[i].name, opt)

        # 4. Verdict
        consensus_prompt = "Formalize a final, unified verdict based on the panel's deliberations:\n" + "\n".join(opinions)
        final_verdict = await self.judges[0].act(consensus_prompt)
        await emit("verdict", "Judiciary Supreme", final_verdict)

        await emit("system", "Court", "All rise. Trial adjourned.")
        return self.transcript
