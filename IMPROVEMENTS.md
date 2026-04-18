# Agent Improvements — What Changed and Why

## 1. Session Memory (`sessions/` directory + CLAUDE.md)

**What:** Added a `sessions/` directory. The core agent now reads prior session handoff files before each audit and surfaces recurring blind spots in its opening analysis.

**Why it matters:** Without memory, every session starts cold — you get the same audit of the same code and learn nothing about your *pattern* of weakness. Now the agent tracks whether `correctness` or `ownership` risks keep showing up across sessions and tells you directly. Three sessions in, it knows you have a scalability blind spot. Ten sessions in, it knows whether you fixed it.

---

## 2. Structured Handoff Schema (`.claude/handoff-schema.json` + CLAUDE.md)

**What:** Replaced free-text handoff between core agent and interrogator with a typed JSON contract written to `sessions/<session_id>-handoff.json`. Schema enforces required fields: `file`, `line`, `pattern_label`, `risk_type`, `indictment`.

**Why it matters:** The original interrogator received unstructured text and had to interpret it. That's a grounding failure — the interrogator could ask about a pattern that the core agent described ambiguously, or worse, that didn't exist. The schema makes the handoff a verifiable artifact, not a suggestion. The interrogator either has a valid handoff or it refuses to run.

---

## 3. Claim Verification Protocol (interrogator Phase 0)

**What:** Before asking a single question, the interrogator now uses `Read` and `Grep` to verify every target against the actual source files. Targets that can't be verified are dropped. Cross-cutting concern counts are confirmed with `Grep`.

**Why it matters:** The original interrogator was structurally incapable of verifying what the core agent told it. If the core agent hallucinated a file path or misread a pattern, the interrogator would build an entire line of questions around a bug that doesn't exist. In a real hiring context, that's a liability. Now verification is Phase 0 — nothing else runs until it's done.

---

## 4. Answer Evaluation Rubric (interrogator Phase 2)

**What:** After every answer, the interrogator scores it `WEAK / ACCEPTABLE / STRONG` with an explicit one-sentence justification and a statement of what the ideal answer would have added.

**Why it matters:** The original interrogator asked questions but had no feedback loop. You could give a vague, wrong answer and the session would just move on. Now every answer is scored and the gap is named. `WEAK` means weak — the rubric doesn't soften it. This is the difference between a practice session and a real feedback instrument.

---

## 5. Role Targeting (`senior-ic` / `staff` / `principal` / `startup-senior`)

**What:** Added a role selection step to CLAUDE.md. The confirmed role is written into the handoff JSON and controls question depth in the interrogator.

**Why it matters:** A `senior-ic` interview asks about code quality and failure handling. A `staff` interview asks about cross-team architectural tradeoffs. The original agent had no concept of level — it would ask staff-level system design questions to someone preparing for their first senior role, or surface-level questions to someone targeting principal. Role targeting means the difficulty is calibrated to the actual bar you're being held to.

---

## 6. Drill List Generation (interrogator Phase 4 + `sessions/<id>-results.json`)

**What:** After each session, the interrogator writes a `sessions/<id>-results.json` with every score and gap, then presents a plain-text drill list: the concepts you fumbled, why they matter, and a specific question to answer before your next session.

**Why it matters:** Interview prep without a feedback artifact is just practice. The drill list converts each session into a study assignment. Combined with session memory, the core agent reads the drill list from prior sessions and checks whether you've closed the gaps. The loop is: audit → interrogation → drill list → next audit surfaces whether you improved.

---

## 7. Timed Mode (interrogator Phase 1)

**What:** Optional mode where the interrogator enforces a 4-minute limit per target. When time is up, it says so and moves on regardless of where you are in the answer.

**Why it matters:** Real interviews have clocks. The original agent had no time pressure, which means you could give a long, meandering answer and never feel the cost. In an actual interview, running over on one question means you don't get to the design question at all — and the design question is usually where the level decision is made. Timed mode forces you to be concise under pressure, which is the exact skill being tested.
