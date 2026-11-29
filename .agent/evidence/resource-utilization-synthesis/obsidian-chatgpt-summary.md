---
id: chatgpt_6b0c86b0-0a7c-83e9-8516-8d9f1d238a1e
title: Document summary
source: chatgpt
url: "https://chatgpt.com/g/g-p-68f6099c00e48191b5583dbd7cae60bd-question/c/6b0c86b0-0a7c-83e9-8516-8d9f1d238a1e"
created: "2026-11-29T20:39:10+00:00"
modified: "2026-11-29T20:39:10+00:00"
tags:
  - ai-conversation
  - chatgpt
message_count: 6
---




## What is the attached document talking about

> [!QUESTION] User
> What is the attached document talking about

> [!NOTE] ChatGPT
> The PDF is a **copy-and-paste guide for making an AI assistant follow a consistent workflow**. It gives you two prompts. The **Operator** does the work, and the **Tuner** customizes the Operator’s instructions and helps you test whether the changes improve the results.
> 
> | Prompt | What it does |
> | --- | --- |
> | Operator | Gives the AI six task modes. /build creates something, /rebuild recreates selected features from an authorized reference, /fix diagnoses and repairs problems, /research investigates claims, /money designs a business experiment, and /write drafts content. Across all six, the AI is told to define what success looks like and report what it actually verified. |
> | Tuner | Rewrites the Operator for your model, available tools, and preferences. It also creates three representative tasks so you can compare the original and customized prompts on accuracy, completeness, usability, cost, and time. |
> 
> For example, you could give the Operator /fix Diagnose why my dashboard shows stale data after a refresh. If the assistant has access to your repo and terminal, the prompt tells it to inspect the code, apply a repair, and test it. You could then use the Tuner to adapt those instructions to your development workflow.
> 
> The slash commands are **text shortcuts interpreted by the AI**. The Tuner edits the prompt, so it requires no model training. Both prompts work within whatever tools and permissions the assistant already has.

## How could this pair with a system like NorthStar

> [!QUESTION] User
> How could this pair with a system like NorthStar

> [!NOTE] ChatGPT
> **NorthStar could use the Operator as its task intake layer and the Tuner as its workflow evaluation layer.** The Operator gives you a consistent way to tell NorthStar what you want done. NorthStar supplies the repository context, selects the skills and agents, and records the outcome. The Tuner helps you figure out which instructions and routing decisions actually improve the work.
> 
> | Layer | Role in NorthStar |
> | --- | --- |
> | Operator | Turns /build, /fix, or /research into a work order with a goal, constraints, acceptance criteria, and required evidence. The command gives NorthStar an initial route, and the task details determine which skills it needs. |
> | NorthStar | Loads relevant repo context from files such as AGENTS.md, PROJECT_CONTEXT.md, and DECISIONS.md. It routes work to the appropriate agent, runs the relevant checks, and records the result in the project’s existing tracking files. |
> | Tuner | Reviews actual runs, proposes changes to prompts or routing rules, and compares those changes against the current workflow on repeatable tasks. This is a practical first step for your NorthStar Adaptive Intelligence idea. |
> 
> ### What this could look like in bitcoin-data-collector
> 
> You give NorthStar a task such as /fix Investigate why restarting the collector can create duplicate records.
> 
> 1.  **The Operator defines success.** Replaying the same input after a restart should leave the record count unchanged, and new valid records should still be stored.
> 2.  **NorthStar routes and verifies the work.** It loads the repo’s ingestion rules, assigns the investigation to a coding agent, and runs a regression check that replays data across a restart. It records the files changed, the checks run, and any remaining uncertainty.
> 3.  **The Tuner evaluates the workflow.** If agents repeatedly miss restart behavior, it proposes a routing rule that requires a replay check for ingestion changes. You can compare the existing and proposed rules on the same tasks, measuring which catches more failures and what each costs in time and model usage.
> 
> ### Where I’d start
> 
> I’d pilot **/fix, /build, and /research** in bitcoin-data-collector, since you’ve already identified it as a testbed for the harness. Keep the Operator instructions short and have NorthStar record the same evidence for each run: what context it loaded, which agent and model it used, what checks ran, and whether the task met its acceptance criteria.
> 
> That gives you a way to answer one of your bigger NorthStar questions with evidence: **Which tasks can a lower-cost model handle reliably, and which ones benefit from escalation?** Run the same small benchmark across your current Cursor workflow and a lower-cost candidate. Use the results to update individual routing rules, such as which model handles a well-scoped fix and when a failed verification triggers escalation. That lets NorthStar improve how it assigns work using the models you already have.