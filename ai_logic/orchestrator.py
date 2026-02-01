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
            LawyerAgent("Lead Council", "Prosecution", "Present formal arguments. Do not use markdown tables or symbols like pipes, hashes, or excessive asterisks. Speak in clear, professional legal prose."),
            LawyerAgent("Associate", "Prosecution", "Support with clear, symbol-free statements.")
        ]
        self.defense = [
            LawyerAgent("Lead Defense", "Defense", "Defend vigorously using only prose. Avoid all technical markdown formatting or symbols."),
            LawyerAgent("Tactical Support", "Defense", "Assist with clear, professional language.")
        ]
        self.judges = [
            JudgeAgent(f"Justice {i+1}", "Provide rulings in formal, clean prose. No markdown symbols.") for i in range(4)
        ]
        self.transcript = []

    def scrub_output(self, text: str) -> str:
        """Deep scrubbing to remove ALL markdown noise and generic symbols."""
        # 1. Remove [TOOL: ...] tags
        text = re.sub(r"\[TOOL:.*?\]", "", text)
        # 2. Remove Markdown Tables (pipes and dashes)
        text = re.sub(r"\|.*\|", "", text) # Remove lines starting/ending with |
        text = re.sub(r"[-:]{3,}", "", text) # Remove --- and :---:
        # 3. Remove Markdown Headers, Emphasis, and Lists
        text = re.sub(r"^[#\s\*->]{1,5}", "", text, flags=re.MULTILINE) # Headers and bullet points
        text = re.sub(r"\*\*|\*", "", text) # Bold/Italic
        text = re.sub(r"`{1,3}.*?`{1,3}", "", text, flags=re.DOTALL) # Code blocks
        # 4. Remove lingering technical symbols
        text = text.replace("|", "").replace("`", "").replace("#", "").replace("_", "")
        # 5. Clean up whitespace
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    async def run_debate(self, case_description: str, event_callback: Callable = None, rounds: int = 2):
        async def emit(event_type: str, agent_name: str, content: str):
            clean_content = self.scrub_output(content)
            if not clean_content: return
            
            event = {"type": event_type, "agent": agent_name, "content": clean_content}
            self.transcript.append(event)
            logger.info(f"[{event_type}] {agent_name}: {clean_content[:50]}...")
            if event_callback:
                try:
                    await event_callback(event)
                except Exception as e:
                    logger.error(f"Failed to emit event: {e}")

        await emit("system", "Supreme Court Clerk", f"Gavel strikes. The legal proceedings for '{case_description}' have officially commenced.")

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
                            raw_response = await agent.act(f"Context: {prompt}\n\nEvidence Found: {tool_result}\n\nFormulate your FINAL statement in clean prose. NO SYMBOLS.")
                return raw_response
            except Exception as e:
                logger.error(f"Error in {agent.name}: {e}")
                return f"Statement withheld due to procedural error."

        # 1. Statements
        await emit("system", "Court", "Opening statements are now being heard.")
        tasks = [
            act_with_tools(self.prosecution[0], f"Present opening statement for case: {case_description}"),
            act_with_tools(self.defense[0], f"Present opening statement for case: {case_description}")
        ]
        results = await asyncio.gather(*tasks)
        await emit("argument", self.prosecution[0].name, results[0])
        await emit("argument", self.defense[0].name, results[1])

        # 2. Iterative confrontation
        for r in range(1, rounds + 1):
            history = "\n".join([f"{e['agent']}: {e['content']}" for e in self.transcript if e['type'] in ['argument', 'rebuttal']])
            tasks = [
                act_with_tools(self.prosecution[0], f"Rebut the opponent's points. Transcript so far:\n{history}"),
                act_with_tools(self.defense[0], f"Rebut the opponent's points. Transcript so far:\n{history}")
            ]
            round_res = await asyncio.gather(*tasks)
            await emit("rebuttal", self.prosecution[0].name, round_res[0])
            await emit("rebuttal", self.defense[0].name, round_res[1])

        # 3. Deliberation
        await emit("system", "Court", "The Judiciary Panel will now enter deliberation.")
        full_trial = "\n".join([f"{e['agent']}: {e['content']}" for e in self.transcript if e['type'] in ['argument', 'rebuttal']])
        judge_tasks = [judge.act(f"Review the following record and provide a formal judicial opinion in clean prose:\n{full_trial}") for judge in self.judges]
        opinions = await asyncio.gather(*judge_tasks)
        
        for i, opt in enumerate(opinions):
            await emit("deliberation", self.judges[i].name, opt)

        # 4. Verdict
        consensus_prompt = "Synthesize these judicial opinions into one final, formal, prose-only verdict:\n" + "\n".join(opinions)
        final_verdict = await self.judges[0].act(consensus_prompt)
        await emit("verdict", "The High Court", final_verdict)

        await emit("system", "Court", "Case concluded. Adjourned.")
        return self.transcript
