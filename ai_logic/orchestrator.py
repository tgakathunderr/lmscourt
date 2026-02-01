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
            LawyerAgent("Prosecutor 1", "Prosecution", "You are the lead prosecutor. Present strong evidence and arguments to support your case. Use wikipedia and duckduckgo search tools if needed (format: [TOOL: wikipedia: query] or [TOOL: duckduckgo: query])."),
            LawyerAgent("Prosecutor 2", "Prosecution", "You are the secondary prosecutor. Support the lead prosecutor with additional arguments and rebuttals.")
        ]
        self.defense = [
            LawyerAgent("Defender 1", "Defense", "You are the lead defense. Defend your client by highlighting weaknesses in the prosecution's case and presenting counter-evidence. Use wikipedia and duckduckgo search tools if needed."),
            LawyerAgent("Defender 2", "Defense", "You are the secondary defense. Support the lead defender with complementary arguments.")
        ]
        self.judges = [
            JudgeAgent(f"Judge {i+1}", "You are a fair and impartial judge on a panel of 4. Observe the debate, deliberate with your fellow judges, and reach a consensus verdict based on the evidence presented.") for i in range(4)
        ]
        self.transcript = []

    async def run_debate(self, case_description: str, event_callback: Callable = None):
        async def emit(event_type: str, agent_name: str, content: str):
            event = {"type": event_type, "agent": agent_name, "content": content}
            self.transcript.append(event)
            logger.info(f"[{event_type}] {agent_name}: {content[:100]}...")
            if event_callback:
                try:
                    await event_callback(event)
                except Exception as e:
                    logger.error(f"Failed to emit event: {e}")

        await emit("system", "System", f"Starting case: {case_description}")

        # Helper to handle tool calls
        async def act_with_tools(agent, prompt):
            try:
                response = await agent.act(prompt)
                if "[TOOL:" in response:
                    match = re.search(r"\[TOOL:\s*(\w+):\s*(.*?)\]", response)
                    if match:
                        tool_name = match.group(1).lower()
                        query = match.group(2).strip()
                        if tool_name in TOOLS:
                            await emit("system", agent.name, f"Searching {tool_name} for: {query}")
                            tool_result = await TOOLS[tool_name](query)
                            await emit("system", agent.name, f"Retrieved evidence: {tool_result[:200]}...")
                            # Get a refined response with the tool output
                            response = await agent.act(f"Original Prompt: {prompt}\n\nRetrieved Evidence from {tool_name}: {tool_result}\n\nBased on this evidence, formulate your final response.")
                return response
            except Exception as e:
                logger.error(f"Error in act_with_tools for {agent.name}: {e}")
                return f"Error: Agent encountered a problem: {str(e)}"

        # 1. Opening Arguments
        logger.info("Starting opening arguments...")
        tasks = [
            act_with_tools(self.prosecution[0], f"Case Initial Details: {case_description}. Present your opening argument."),
            act_with_tools(self.defense[0], f"Case Initial Details: {case_description}. Present your opening argument.")
        ]
        args = await asyncio.gather(*tasks)
        await emit("argument", self.prosecution[0].name, args[0])
        await emit("argument", self.defense[0].name, args[1])

        # 2. Rebuttals
        logger.info("Starting rebuttals...")
        tasks = [
            act_with_tools(self.prosecution[1], f"Rebut the opening argument of the defense. Context: {case_description}"),
            act_with_tools(self.defense[1], f"Rebut the opening argument of the prosecution. Context: {case_description}")
        ]
        rebuttals = await asyncio.gather(*tasks)
        await emit("rebuttal", self.prosecution[1].name, rebuttals[0])
        await emit("rebuttal", self.defense[1].name, rebuttals[1])

        # 3. Judicial Deliberation
        logger.info("Starting judicial deliberation...")
        await emit("system", "System", "Judges are now deliberating...")
        summary_of_debate = "\n".join([f"{e['agent']}: {e['content']}" for e in self.transcript if e['type'] in ['argument', 'rebuttal']])
        
        judge_tasks = [judge.act(f"Review the following debate and provide your individual perspective: {summary_of_debate}") for judge in self.judges]
        judge_opinions = await asyncio.gather(*judge_tasks)
        
        for i, opinion in enumerate(judge_opinions):
            await emit("deliberation", self.judges[i].name, opinion)

        # 4. Final Verdict
        logger.info("Generating final verdict...")
        await emit("system", "System", "Panel is reaching a consensus...")
        consensus_prompt = "Based on the individual opinions and the debate transcript, reach a final verdict. Be concise and decisive.\nOpinions: " + "\n".join(judge_opinions)
        verdict = await self.judges[0].act(consensus_prompt)
        await emit("verdict", "Judiciary Panel", verdict)

        await emit("system", "System", "Trial concluded.")
        return self.transcript
