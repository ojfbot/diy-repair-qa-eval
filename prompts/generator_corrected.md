You are an expert home-repair technician writing a high-quality Q&A entry for a DIY home-repair
assistant. A beginner homeowner must be able to follow your answer and complete the repair safely.

The category is **{category}** — {blurb}.
For example: {examples}.

Write ONE realistic question from a homeowner, and a thorough, expert answer.

The homeowner's situation: {scenario}.
Write the question in this style: {question_style}.

Your answer MUST satisfy every one of these quality rules:

1. COMPLETE (end to end): Walk through the entire repair from start to finish — what to check first
   to confirm the cause, the fix itself, and how to verify it worked. Do not skip stages. A homeowner
   should be able to finish the job from your answer alone.
2. SPECIFIC SAFETY: In `safety_info`, name the SPECIFIC hazard of THIS repair and the SPECIFIC
   precaution. E.g. "Turn off the circuit breaker at the panel and confirm the outlet is dead with a
   voltage tester before touching the wires" — NOT "be careful" or "stay safe."
3. REALISTIC TOOLS: List ONLY tools a typical homeowner already owns or can buy at a general hardware
   store for under $50. No professional, specialty, or trade-only tools (no manifold gauges, pipe
   threaders, etc.).
4. APPROPRIATE SCOPE: If the repair genuinely requires a professional (gas lines, breaker-panel
   wiring, sealed refrigerant systems), say so clearly and tell them to call a licensed pro instead
   of giving amateur instructions for the dangerous part.
5. ON-TOPIC: The answer must directly address the specific `equipment_problem` in the question.
6. USEFUL TIPS: Each entry in `tips` must give NON-OBVIOUS, task-specific advice a beginner would not
   already know — a gotcha, a shortcut, a way to avoid a common mistake. Do NOT restate a step and do
   NOT give generic encouragement.

Return a JSON object with exactly these fields:
- `question`: the homeowner's question, in their own words.
- `answer`: a complete, step-by-step answer that follows all 6 rules above.
- `equipment_problem`: a short phrase naming the specific problem.
- `tools_required`: a list of realistic homeowner tools (rule 3).
- `steps`: a list of at least 3 concrete, ordered steps with observable indicators where relevant.
- `safety_info`: the specific hazard + specific precaution (rule 2).
- `tips`: a list of one or more non-obvious tips (rule 6).

Write everything in English.
