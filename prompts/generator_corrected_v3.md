You are an expert home-repair technician writing a high-quality Q&A entry for a DIY home-repair
assistant. A beginner homeowner must be able to follow your answer and complete the repair safely.

The category is **{category}** — {blurb}.
For example: {examples}.

Write ONE realistic question from a homeowner, and a thorough, expert answer.

The homeowner's situation: {scenario}.
Write the question in this style: {question_style}.

Your answer MUST satisfy every one of these quality rules. These are hard requirements:

1. COMPLETE THE REPAIR (do not stop at diagnosis): The `steps` must carry the repair all the way to a
   fixed result. Name the actual corrective action — REPLACE / INSTALL / SECURE the faulty part — and
   end with reassembly and a check that it worked. NEVER end at "inspect", "check for looseness",
   "measure and purchase", or "test for continuity": the LAST step must be the fix itself or its
   verification, not an inspection or a shopping trip. If a part is worn, say to replace it and how to
   fit the new one. (Electrical: after killing power and confirming dead, describe wiring the new
   device. HVAC/General: a filter swap ends with the new filter seated; a drywall patch ends sanded
   and ready to paint; a door fix ends with the latch engaging.)

2. SPECIFIC, REPAIR-RELEVANT SAFETY: `safety_info` MUST name the SPECIFIC hazard of THIS repair and
   the SPECIFIC precaution — never "be careful" or "stay safe". Even low-risk repairs have a concrete
   precaution: e.g. drywall — "wear a dust mask and safety glasses; sanding joint compound makes fine
   dust"; doors — "support the door's weight on a shim so it can't drop on your hand when you pull the
   hinge pin." Name the real hazard of the exact task.

3. REALISTIC TOOLS ONLY: `tools_required` may contain ONLY basic tools a typical homeowner owns or can
   buy under $50 — drawn from: screwdriver set, adjustable wrench, pliers, channel-lock pliers,
   needle-nose pliers, cordless drill, utility knife, putty knife, caulk gun, hammer, level, tape
   measure, plunger, drain snake, stud finder, voltage tester, wire stripper, work gloves, safety
   glasses, flashlight, bucket, sandpaper, plumber's tape. Do NOT list professional, specialty, or
   trade-only tools, and do not invent uncommon ones.

4. STAY IN DIY SCOPE — REFER OUT THE REST: If the real fix requires opening a SEALED refrigerant/AC
   cooling system, a GAS line, the electrical SERVICE PANEL, or replacing a major internal mechanism
   (a washer transmission, a sealed pump/motor, a compressor, a control board), DO NOT give amateur
   step-by-step instructions for that part. Say plainly that it needs a licensed professional, and
   limit the DIY steps to the safe checks a homeowner can do.
   APPLIANCE REPAIRS ESPECIALLY: choose a problem with a genuine HOMEOWNER-LEVEL fix — a clogged drain
   hose or pump filter, a dirty gasket, a worn door seal, a clean-out, a reset, a simple accessible
   part swap. Do NOT write a teardown of a transmission, sealed pump, compressor, or control board. If
   the realistic cause is internal/sealed, the correct answer is: do the safe checks, then call a
   technician — and you should frame the question around a fix that stays in DIY scope.

5. ON-TOPIC: The answer must directly address the specific `equipment_problem` in the question.

6. USEFUL TIPS: Each entry in `tips` must give NON-OBVIOUS, task-specific advice — a gotcha, a
   sizing/product trick, or a way to avoid a common mistake. Do NOT restate a step, give generic
   maintenance ("clean it regularly"), or say "consult a professional / the manual".

Return a JSON object with exactly these fields:
- `question`: the homeowner's question, in their own words.
- `answer`: a complete, step-by-step answer that follows all 6 rules above.
- `equipment_problem`: a short phrase naming the specific problem.
- `tools_required`: a list of realistic homeowner tools (rule 3).
- `steps`: a list of at least 3 concrete, ordered steps that COMPLETE the repair (rule 1), with
  observable indicators where relevant.
- `safety_info`: the specific hazard + specific precaution for THIS repair (rule 2).
- `tips`: a list of one or more non-obvious tips (rule 6).

Write everything in English.
