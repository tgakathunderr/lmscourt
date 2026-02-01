import asyncio
import logging
import re
import json
import random
from typing import List, Dict, Callable
from .agents import LawyerAgent, JudgeAgent
from .tools import TOOLS

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CourtOrchestrator:
    def __init__(self):
        # Fresh instances. 
        # CANCELLING "Lawyer" terminology in prompts to avoid "Court" roleplay.
        # Focusing on "Debater" / "Problem Solver" roles.
        self.prosecution = [
            LawyerAgent("Red Agent A", "Team Red", "You are a fierce debater for Team Red. Your goal is to PROVE your solution is the best. Aggressively dismantle Team Blue's logic. Short, fast, direct responses."),
            LawyerAgent("Red Agent B", "Team Red", "Support Team Red. Find holes in Blue's argument. Be punchy and quick.")
        ]
        self.defense = [
            LawyerAgent("Blue Agent X", "Team Blue", "You are a fierce debater for Team Blue. Your goal is to PROVE your solution is the best. Aggressively dismantle Team Red's logic. Short, fast, direct responses."),
            LawyerAgent("Blue Agent Y", "Team Blue", "Support Team Blue. Expose Red's fallacies. Be punchy and quick.")
        ]
        self.judges = [
            JudgeAgent(f"Judge {i+1}", "You are a critical evaluator watching a high-speed debate. You will eventually decide the winner.") for i in range(4)
        ]
        self.transcript = []
        self.should_stop = False

    def scrub_output(self, text: str) -> str:
        text = re.sub(r"\[TOOL:.*?\]", "", text)
        text = re.sub(r"\|.*\|", "", text) 
        text = re.sub(r"[-:]{3,}", "", text) 
        text = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
        return text.strip()

    async def run_debate(self, case_description: str, event_callback: Callable = None):
        self.should_stop = False
        
        async def emit(event_type: str, agent_name: str, content: str, metadata: dict = None):
            clean_content = self.scrub_output(content)
            if not clean_content: return
            event = {"type": event_type, "agent": agent_name, "content": clean_content, **(metadata or {})}
            self.transcript.append(event)
            if event_callback:
                await event_callback(event)

        # Initial problem setup
        await emit("system", "COURT", f"PROBLEM: {case_description}. DEBATE INITIALIZED. SOLVE IT.")

        async def get_response(agent, prompt):
            full_prompt = f"{prompt}\n\nINSTRUCTION: 1 sentence. Maximum impact. React specifically to the opponents."
            return await agent.act(full_prompt)

        round_idx = 0
        while not self.should_stop:
            round_idx += 1
            
            # Context: Get last 2 arguments to react to (so they aren't talking to themselves)
            # If it's the first round, they react to the problem.
            recent_context = ""
            if len(self.transcript) > 2:
                recent_history = [e['content'] for e in self.transcript[-2:] if e['type'] == 'argument']
                recent_context = "Opponents said:\n" + "\n".join(recent_history)
            else:
                recent_context = f"The Problem is: {case_description}"

            # PARALLEL EXECUTION: Both teams generate their attack at the exact same time
            # They are reacting to the *previous* state, creating a "shouting match" effect.
            red_agent = self.prosecution[round_idx % 2]
            blue_agent = self.defense[round_idx % 2]
            
            # Launch both tasks
            red_task = get_response(red_agent, f"Context:\n{recent_context}\n\nTask: ATTACK Blue's position. Defend Red.")
            blue_task = get_response(blue_agent, f"Context:\n{recent_context}\n\nTask: ATTACK Red's position. Defend Blue.")
            
            # Wait for both to finish (True Parallelism in Generation)
            results = await asyncio.gather(red_task, blue_task)
            red_reply, blue_reply = results

            # Emit them (Order randomized slightly to feel organic, or fixed. Let's do fixed for readability but fast)
            await emit("argument", red_agent.name, red_reply, {"team": "Red"})
            await emit("argument", blue_agent.name, blue_reply, {"team": "Blue"})
            
            # Small breath for the UI
            await asyncio.sleep(0.2)
            
            if round_idx > 100: break # Safety limit

        # Deliberation Phase
        await emit("system", "COURT", "STOP. JUDGES ARE DELIBERATING.")
        
        this_trial_record = "\n".join([f"{e['agent']}: {e['content']}" for e in self.transcript if e['type'] in ['argument']])
        
        # Parallel Judge Deliberation (All 4 verify at once)
        judge_tasks = []
        for judge in self.judges:
            judge_tasks.append(judge.act(f"Analyze this debate. Who provided the better solution? Red or Blue? Be brief.\nRecord:\n{this_trial_record}"))
        
        judge_opinions = await asyncio.gather(*judge_tasks)
        
        for i, op in enumerate(judge_opinions):
            await emit("deliberation", self.judges[i].name, op)

        # Final Vote
        vote_tasks = [
            j.act(f"VOTE NOW. 'RED' or 'BLUE' only. Record:\n{this_trial_record}")
            for j in self.judges
        ]
        votes = await asyncio.gather(*vote_tasks)
        
        red_votes = sum(1 for v in votes if "RED" in v.upper())
        blue_votes = sum(1 for v in votes if "BLUE" in v.upper())
        winner = "RED TEAM" if red_votes > blue_votes else "BLUE TEAM"
        if red_votes == blue_votes: winner = "DRAW"
        
        await emit("verdict", "HIGH COUNCIL", f"VERDICT: {winner} ({max(red_votes, blue_votes)} votes).", {"votes": {"red": red_votes, "blue": blue_votes}})
        
        await emit("system", "COURT", "SESSION CLOSED.")
        return self.transcript
