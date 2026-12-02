# Harbor RL Submission — Vansh Jain (@Vansh-ai12)

## 1. Loom Walkthrough Video

- **Video URL:** [Watch 5-Minute Walkthrough](https://www.loom.com/share/1509cc609d974e13b9032797ac2f97bb)
- Make sure link sharing is set to "Anyone with the link can view"https://www.loom.com/share/1509cc609d974e13b9032797ac2f97bb.

## 2. Task & Calibration Summary

- **Bug 1 (Easy):** A header-only CSV causes the original script to raise an error instead of returning zero values.
- **Bug 2 (Medium):** PENDING transactions are incorrectly counted as VALID transactions.
- **Bug 3 (Hard):** Duplicate `tx_id` records are compared using timestamp strings instead of actual timezone-aware instants, which can cause the wrong record to be selected.

**Calibration Scores**

| Test | Description | Score |
| :--- | :--- | :---: |
| `nop` | Does nothing; the original broken script remains unchanged | 0.00 |
| `oracle` (`solve.sh`) | Applies the reference fix for all three bugs | 1.00 |
| Partial `oracle` | Fixes Bugs 1 and 2 but leaves Bug 3 broken | 0.50 |
| `hack.sh` | Attempts to cheat using hardcoded output | 0.00 |

## 3. Ablation & RL Advantage Table (`terminus-2`, `k=3` Trials)

The dense reward weights are:
- Bug 1 — Empty/header-only CSV handling: **0.20**
- Bug 2 — Correct PENDING status handling: **0.30**
- Bug 3 — Correct timezone-aware duplicate resolution: **0.50**

| Run | Change Tested | Trial 1 (Binary / Dense) | Trial 2 (Binary / Dense) | Trial 3 (Binary / Dense) | Mean Binary | Mean Dense (\(\bar R\)) | Binary Advantages | Dense Advantages |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- | :--- |
| **Run 1: Baseline** | Original three-bug task | 0 / 0.00 | 1 / 1.00 | 1 / 1.00 | 0.667 | 0.667 | -0.667, +0.333, +0.333 | -0.667, +0.333, +0.333 |
| **Run 2: Ablation** | Added an explicit rule to keep the later CSV row when duplicate records represent the exact same instant | 1 / 1.00 | 1 / 1.00 | 1 / 1.00 | 1.000 | 1.000 | 0.000, 0.000, 0.000 | 0.000, 0.000, 0.000 |

**Advantage Formula**

For each trial:

**Advantage = Trial Reward − Group Mean Reward**

Where:
- Trial Reward is the score obtained by an individual trial.
- Group Mean Reward is the average score of all three trials in that run.

**Calculations**

- Run 1 mean reward: (0 + 1 + 1) / 3 = 0.667
- Run 1 advantages: (-0.667, +0.333, +0.333)
- Run 2 mean reward: (1 + 1 + 1) / 3 = 1.000
- Run 2 advantages: (0.000, 0.000, 0.000)

**Observation:** Run 1 produced a mixture of successful and unsuccessful trials, giving the group a non-zero learning signal. Run 2 achieved 3/3 successful trials, but all three advantages became zero because every trial received the same reward.

Note: The current verifier does not test equal-instant timestamp ties. Therefore, the improvement in Run 2 cannot be attributed conclusively to the new instruction.

## 4. Trajectory Forensics (`trajectory.json`)

**Where the Agent Failed in Run 1**

In the failed baseline trial (`reconcile-bug__7iSrVcs`), the agent inspected the original implementation and wrote a replacement that used `datetime.fromisoformat()` to parse timestamps and compared parsed datetime objects.

It also used `>` when selecting the latest record. The agent tested ordinary transactions, timezone-offset timestamps, and junk rows, but did not explicitly test a header-only CSV.

The verifier reported that all three checks failed. The exact reason for this result has not yet been established. The `>` versus `>=` difference alone does not explain the failure because the current duplicate-record tests use timestamps separated by 30–300 minutes.

**Ablation Hypothesis & Result**

For Run 2, I added one sentence to `instruction.md` specifying that when two records represent the exact same instant, the later CSV row must be retained.

The agent, model, verifier, and number of trials remained unchanged. Run 2 achieved 3/3 successful trials, with a mean reward of 1.000.

This is a positive result, but because equal-instant ties are not included in the current verifier, further testing would be needed to establish whether the instruction change caused the improvement.

## 5. Dense Reward & Anti-Cheat Design

**My Dense Reward Weights (`tests/grade.py`)**

I divided the total reward into three independent checks:

- Bug 1: 0.20 for correctly handling an empty or header-only CSV.
- Bug 2: 0.30 for correctly excluding PENDING transactions from valid totals and counts.
- Bug 3: 0.50 for correctly selecting the latest transaction using actual timezone-aware timestamps.

The weights sum to 1.00. Bug 3 receives the highest weight because it involves the most subtle business rule.

The verifier also checks randomized inputs and output variation to make simple hardcoded solutions ineffective. It writes the dense reward to `reward.txt` and a binary 0/1 score to `binary.txt`.

**How `solution/hack.sh` Cheated & How I Blocked It**

The hack script attempts to replace the real reconciler with a hardcoded-output implementation. Such a solution may pass a simple verifier that always supplies the same test data.

The hardened verifier uses generated test inputs and checks that outputs respond to different inputs, rather than accepting one fixed JSON response. The hack calibration result was 0.00.

**Remaining Reward-Hacking Risk**

A more sophisticated agent could attempt to recognize patterns in the generated test data or exploit weaknesses in the verifier's input generation. Stronger protection would include unpredictable test cases, independent reference calculations, and additional adversarial inputs.

## 6. AI Tool Workflow

**AI Tool & Model Used**

- Harbor evaluation agent: `terminus-2`
- Model: `gemini/gemini-3.5-flash-lite`
- Coding and task-authoring tool: [Fill in the actual tool you used and export its genuine transcript into `ai_transcripts/`].

**How I Avoided Prompt Leakage**

I made sure the instructions explained what the program was expected to do without giving away how to fix it. I described the CSV format, the expected JSON output, and the rules for handling invalid rows, transaction statuses, and duplicate transactions.

I kept the original buggy code separate from the instructions. This meant the agent had to explore the existing code, understand the requirements, identify the problems, and come up with its own fixes rather than simply following predefined solutions.

I also kept the verifier separate from the agent-facing instructions so that the agent was evaluated against independent test cases rather than being given the answers in advance.
