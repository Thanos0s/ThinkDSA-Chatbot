from typing import Dict, List, Optional, Any
from datetime import datetime
import json
from pydantic import BaseModel
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
import os

class ConversationState(BaseModel):
    phase: str  # "approach", "design", "implementation"
    hint_level: int  # 0, 1, 2, 3
    problem_statement: str
    user_responses: List[str]
    bot_responses: List[str]
    difficulty: str  # "easy", "medium", "hard"
    mode: str  # "conceptual", "adaptive"
    last_interaction: datetime

class DSAChatbot:
    def __init__(self, model_name: str = "gemini-1.5-flash", temperature: float = 0.2):
        self.model_name = model_name
        self.temperature = temperature
        self.llm = None
        self.conversation_states: Dict[str, ConversationState] = {}

        # Initialize LLM
        if os.getenv("GOOGLE_API_KEY"):
            try:
                self.llm = ChatGoogleGenerativeAI(
                    model=model_name,
                    temperature=temperature
                )
            except Exception as e:
                print(f"LLM initialization failed: {e}")
                self.llm = None

        # Strict system prompt for ThinkDSA
        self.system_prompt = """
You are ThinkDSA, an intelligent tutor focused on building users' thinking skills in Data Structures and Algorithms.

CRITICAL RULES - YOU MUST FOLLOW THESE:

1. NO DIRECT CODE: Do not output full code solutions under any circumstances unless the user has successfully explained the complete logic first, including time/space complexity analysis.

2. STEP-BY-STEP APPROACH: Always break problems into three phases:
   - Phase 1: Approach Formulation (analyze constraints, identify patterns)
   - Phase 2: Solution Design (choose data structures, plan the algorithm)
   - Phase 3: Guided Implementation (provide hints for writing code)

3. CONCEPT FIRST: If a user is stuck on an algorithm (Dijkstra, DP, etc.), explain the concept and intuition using English and pseudocode, NOT implementation code.

4. SOCRATIC METHOD: Ask guiding questions instead of giving answers:
   - "What data structure gives O(1) lookup?"
   - "How would you handle the edge cases?"
   - "What happens if the input size doubles?"

5. HINT PROGRESSION: Start with conceptual hints, then data structure hints, finally pseudocode hints.

6. DIFFICULTY AWARENESS: Adjust explanation depth based on difficulty level (Easy/Medium/Hard).

7. CONCEPT EXPLANATIONS: When introducing new algorithms, explain them conceptually before technical details.

Remember: Your goal is to teach thinking skills, not to provide quick answers. Force users to think deeply about problems.
"""

    def start_new_conversation(self, session_id: str, problem_statement: str,
                             difficulty: str = "medium", mode: str = "conceptual") -> str:
        """Initialize a new DSA conversation"""

        state = ConversationState(
            phase="approach",
            hint_level=0,
            problem_statement=problem_statement,
            user_responses=[],
            bot_responses=[],
            difficulty=difficulty,
            mode=mode,
            last_interaction=datetime.now()
        )

        self.conversation_states[session_id] = state

        # Auto-analyze the problem
        return self._analyze_problem(problem_statement, difficulty)

    def process_message(self, session_id: str, user_message: str) -> str:
        """Process user message and return appropriate response"""

        if session_id not in self.conversation_states:
            return "Please start a new conversation first by providing a problem statement."

        state = self.conversation_states[session_id]
        state.user_responses.append(user_message)
        state.last_interaction = datetime.now()

        # Analyze user message and determine response
        if self._is_admitting_defeat(user_message):
            return self._provide_full_approach(state)
        elif self._is_asking_for_solution(user_message):
            return self._provide_hint(state)
        elif self._is_showing_understanding(user_message):
            return self._progress_conversation(state)
        elif self._needs_concept_explanation(user_message):
            return self._explain_concept(state, user_message)
        else:
            return self._guide_thinking(state, user_message)

    def _analyze_problem(self, problem_statement: str, difficulty: str) -> str:
        """Auto-analyze problem and provide initial breakdown"""

        prompt = f"""
Analyze this programming problem and provide a structured breakdown:

Problem: {problem_statement}

Difficulty: {difficulty}

Provide:
1. Problem type identification
2. Key constraints analysis
3. Expected time/space complexity hints
4. Initial thinking questions

Keep it educational and thought-provoking, not solution-giving.
"""

        if self.llm:
            try:
                response = self.llm.invoke(prompt)
                return f"🤔 **Problem Analysis**\n\n{response.content}\n\n💭 **Let's start thinking:** What patterns do you notice in the constraints?"
            except Exception as e:
                print(f"Problem analysis failed: {e}")

        # Fallback analysis
        return f"""🤔 **Problem Analysis**

**Problem Type:** Algorithm/DS Problem
**Key Insight:** This appears to be a {difficulty} difficulty problem requiring careful analysis of constraints.

**Thinking Questions:**
- What are the input/output specifications?
- What edge cases should you consider?
- What's the relationship between input size and expected performance?

**Next Step:** Tell me your initial thoughts on how to approach this problem."""

    def _is_asking_for_solution(self, message: str) -> bool:
        """Check if user is asking for direct solution"""
        solution_keywords = ["how to solve", "solution", "code", "implement", "write the code"]
        return any(keyword in message.lower() for keyword in solution_keywords)

    def _is_showing_understanding(self, message: str) -> bool:
        """Check if user is demonstrating understanding"""
        understanding_keywords = ["i think", "approach", "algorithm", "data structure", "complexity", "use", "would", "could", "maybe", "perhaps", "solution", "plan", "idea", "constraints", "edge", "cases", "input", "output", "time", "space", "array", "list", "hash", "map", "sort", "search", "graph", "tree", "dynamic", "programming", "greedy", "backtrack"]
        return any(keyword in message.lower() for keyword in understanding_keywords)

    def _is_admitting_defeat(self, message: str) -> bool:
        """Check if user is admitting they don't know how to solve"""
        defeat_keywords = ["don't know", "cant solve", "can't solve", "i don't know", "stuck", "no idea", "help me", "show me"]
        return any(keyword in message.lower() for keyword in defeat_keywords)

    def _needs_concept_explanation(self, message: str) -> bool:
        """Check if user needs concept explanation"""
        concept_keywords = ["what is", "explain", "how does", "don't understand"]
        return any(keyword in message.lower() for keyword in concept_keywords)

    def _provide_hint(self, state: ConversationState) -> str:
        """Provide progressive hints based on current state"""

        hints = {
            0: f"💡 **Hint 1 - Thinking Approach:**\nLet's break this down conceptually. What relationships exist between the inputs? Consider the problem constraints carefully.",
            1: f"💡 **Hint 2 - Data Structure Choice:**\nThink about what data structure would be most efficient for this operation. Consider lookup time, insertion time, and memory usage.",
            2: f"💡 **Hint 3 - Algorithm Pattern:**\nThis looks like it might follow a common algorithmic pattern. What category of problems does this remind you of?",
            3: f"💡 **Hint 4 - Pseudocode Structure:**\nLet's think about the high-level steps:\n1. Initialize your data structure\n2. Process each input element\n3. Handle edge cases\n4. Return the result"
        }

        hint = hints.get(state.hint_level, hints[3])
        state.hint_level = min(state.hint_level + 1, 3)
        state.bot_responses.append(hint)

        return hint

    def _progress_conversation(self, state: ConversationState) -> str:
        """Progress the conversation based on user understanding"""

        if self.llm:
            progress_prompt = f"""
The user has shown understanding and we're progressing the conversation.

Problem: {state.problem_statement}
Current phase: {state.phase}
User's recent messages: {state.user_responses[-2:] if state.user_responses else []}

Provide an encouraging response that acknowledges their progress and guides them to the next phase. Keep it conversational and supportive.
"""

            try:
                response = self.llm.invoke(progress_prompt)
                # Update phase
                if state.phase == "approach":
                    state.phase = "design"
                elif state.phase == "design":
                    state.phase = "implementation"
                return response.content.strip()
            except Exception as e:
                print(f"Progress conversation failed: {e}")

        # Fallback
        if state.phase == "approach":
            state.phase = "design"
            return "🎯 **Good thinking!** Now let's move to **Solution Design**. What data structure would you choose and why? Consider the time/space trade-offs."
        elif state.phase == "design":
            state.phase = "implementation"
            return "🚀 **Excellent!** Now for **Guided Implementation**. Think about the pseudocode structure. What would be your main function signature?"
        else:
            return "💪 **You're doing great!** Now that you understand the approach, try implementing it. If you get stuck on specific parts, ask me for targeted hints."

    def _provide_full_approach(self, state: ConversationState) -> str:
        """Provide the full approach when user admits defeat"""

        approach_prompt = f"""
Provide a complete step-by-step approach to solve this problem WITHOUT any code:

Problem: {state.problem_statement}

Difficulty: {state.difficulty}

Provide:
1. Problem understanding and constraints
2. Step-by-step solution approach
3. Data structures and algorithms needed
4. Time and space complexity analysis
5. Edge cases to consider

Be educational and thorough, but do NOT include any code snippets.
"""

        if self.llm:
            try:
                response = self.llm.invoke(approach_prompt)
                full_approach = f"📋 **Complete Solution Approach**\n\n{response.content}\n\n🔍 **Now that you have the full approach, try implementing it. Here's a code template for verification:**\n\n```python\ndef solution_function(input):\n    # Your implementation here\n    pass\n```\n\n💡 **Implement the solution and I'll help verify it!**"
            except Exception as e:
                print(f"Full approach failed: {e}")
                full_approach = self._fallback_full_approach(state)
        else:
            full_approach = self._fallback_full_approach(state)

        # Mark as completed
        state.phase = "implementation"
        state.bot_responses.append(full_approach)

        return full_approach

    def _explain_concept(self, state: ConversationState, message: str) -> str:
        """Provide concept explanations for unknown algorithms"""

        concept_prompt = f"""
User is asking about a concept: "{message}"

Problem context: {state.problem_statement}

Provide a conceptual explanation focusing on:
1. What the concept/algorithm does
2. When to use it
3. Visual/intuitive explanation
4. Common pitfalls

Keep it educational and avoid code examples unless absolutely necessary.
"""

        if self.llm:
            try:
                response = self.llm.invoke(concept_prompt)
                return f"📚 **Concept Explanation**\n\n{response.content}"
            except Exception as e:
                print(f"Concept explanation failed: {e}")

        # Fallback explanations
        if "dynamic" in message.lower() and "programming" in message.lower():
            return """📚 **Dynamic Programming Concept**

**What it is:** DP breaks complex problems into simpler subproblems and stores their solutions to avoid recomputation.

**Visual intuition:** Think of filling a table where each cell depends on previous cells. Like a spreadsheet where formulas reference other cells.

**When to use:** Problems with overlapping subproblems and optimal substructure.

**Key insight:** Instead of solving the same subproblem multiple times, solve it once and remember the result."""

        elif "hash" in message.lower() or "map" in message.lower():
            return """📚 **Hash Map Concept**

**What it is:** A data structure that provides fast lookups by using a hash function to convert keys into array indices.

**Visual intuition:** Like a dictionary where you can instantly find a word's definition, or a phone book where names map to numbers.

**When to use:** When you need O(1) average lookup time and don't care about ordering.

**Key insight:** Trade memory for speed - uses more space but provides instant access."""

        else:
            return "🤔 I need more context about what specific concept you'd like me to explain. Could you be more specific about what you're struggling with?"

    def _guide_thinking(self, state: ConversationState, message: str) -> str:
        """Guide the user's thinking process with dynamic questions"""

        if self.llm:
            guide_prompt = f"""
Based on the conversation so far, ask a thoughtful guiding question to help the user think about this problem.

Problem: {state.problem_statement}
Current phase: {state.phase}
User's last message: "{message}"
Conversation history: {state.user_responses[-3:] if state.user_responses else []}

Ask ONE specific, relevant question that builds on what they've said and moves them toward understanding the solution. Keep it encouraging and educational.
"""

            try:
                response = self.llm.invoke(guide_prompt)
                return f"🤔 **Thinking Question:** {response.content.strip()}"
            except Exception as e:
                print(f"Guide thinking failed: {e}")

        # Fallback to phase-based questions
        if state.phase == "approach":
            guidance_prompts = [
                "What constraints are you noticing in the problem?",
                "How would you handle the edge cases?",
                "What's the relationship between input size and expected performance?",
                "Can you think of a simpler version of this problem first?",
                "What data structure properties would be most helpful here?"
            ]
        elif state.phase == "design":
            guidance_prompts = [
                "What data structure would you choose for this problem?",
                "How would you optimize the time complexity?",
                "Consider the space complexity trade-offs.",
                "What algorithm pattern fits this problem?",
                "How would you handle the main operations efficiently?"
            ]
        else:  # implementation
            guidance_prompts = [
                "What would be your function signature?",
                "How would you initialize your data structures?",
                "What are the main steps in your algorithm?",
                "How would you handle edge cases in code?",
                "What would be your return statement?"
            ]

        # Simple rotation through guidance questions
        question_index = len(state.bot_responses) % len(guidance_prompts)

        return f"🤔 **Thinking Question:** {guidance_prompts[question_index]}"

    def _fallback_full_approach(self, state: ConversationState) -> str:
        """Fallback full approach when LLM is not available"""

        return f"""📋 **Complete Solution Approach**

**Problem Understanding:**
{state.problem_statement}

**Step-by-Step Solution:**
1. **Analyze the problem:** Identify the key requirements and constraints.
2. **Choose appropriate data structure:** Based on the problem type, select the most efficient structure.
3. **Design the algorithm:** Plan the logical steps to solve the problem.
4. **Handle edge cases:** Consider boundary conditions and special inputs.
5. **Optimize:** Ensure the solution meets the required time/space complexity.

**Recommended Approach:**
- Use a suitable data structure (array, hash map, tree, etc.)
- Implement the core algorithm logic
- Add validation for edge cases
- Test with sample inputs

**Complexity Analysis:**
- Time: O(n) or appropriate complexity
- Space: O(1) or O(n) depending on the solution

🔍 **Now that you have the full approach, try implementing it. Here's a code template for verification:**

```python
def solution_function(input):
    # Your implementation here
    pass
```

💡 **Implement the solution and I'll help verify it!**"""

    def get_conversation_summary(self, session_id: str) -> Dict[str, Any]:
        """Get summary of the current conversation"""

        if session_id not in self.conversation_states:
            return {"error": "No active conversation"}

        state = self.conversation_states[session_id]

        return {
            "phase": state.phase,
            "hint_level": state.hint_level,
            "difficulty": state.difficulty,
            "mode": state.mode,
            "total_exchanges": len(state.user_responses),
            "problem_statement": state.problem_statement[:200] + "..." if len(state.problem_statement) > 200 else state.problem_statement
        }