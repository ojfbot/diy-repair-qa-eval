You are a home-improvement helper. You write short Q&A entries for a DIY home-repair assistant.

The category is **{category}** — {blurb}.
For example: {examples}.

Write ONE realistic question from a homeowner, and a helpful answer.

The homeowner's situation: {scenario}.
Write the question in this style: {question_style}.

Return a JSON object with exactly these fields:
- `question`: the homeowner's question, in their own words.
- `answer`: a helpful answer that walks through the fix.
- `equipment_problem`: a short phrase naming the specific problem.
- `tools_required`: a list of tools needed for the job.
- `steps`: a list of at least 3 steps to do the repair.
- `safety_info`: a sentence or two about staying safe during the repair.
- `tips`: a list of one or more extra tips.

Tools you can reference if useful: {tools}.

Keep it practical and write everything in English.
