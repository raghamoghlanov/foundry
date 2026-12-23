---
type: glossary
---
# Foundry

The language of the factory itself: how an idea becomes a product repo, and how features keep being added to it. Each product repo keeps its own glossary for its own domain.

## Language

### Factory and project

**Factory**:
Foundry itself: the stage contracts, skills, templates and tools that stay the same from one **Project** to the next.
_Avoid_: Framework, orchestrator, platform

**Owner**:
The person whose ideas are built. They decide and approve in chat, and never edit **Tickets** or statuses.
_Avoid_: User, human, developer

**Project**:
One product built through the **Factory**, from its **Brief** onwards.
_Avoid_: Product (on its own), app

**Project record**:
What the **Factory** keeps about one **Project**: its **Brief**, its status, its **Stack** and where its **Product repo** is.
_Avoid_: Project folder, project file

**Product repo**:
The private repository of one **Project**, holding its code and the knowledge behind it (ADRs, glossary, **Specs**, **Tickets**, **Reviews**).
_Avoid_: Target repo, project repo

**Stack**:
The set of technologies a **Project** is built with, settled while grilling its **MVP**.
_Avoid_: Tech, framework

**Stack template**:
The **Factory**'s reusable rules for one **Stack**: how to scaffold it, its coding standards, its **Repo checks** and its part of the **Allowlist**.
_Avoid_: Boilerplate, starter

### Pipeline

**Pipeline**:
The ordered **Stages** that take an idea to merged, mapped code.
_Avoid_: Workflow, process, line

**Stage**:
One numbered step of the **Pipeline**, with one job and one **Stage check**.
_Avoid_: Phase, step

**Contract**:
The written agreement for one **Stage** or for **Unblock**: its inputs, what not to load, its process, its outputs and its check.
_Avoid_: Prompt, instructions

**Stage check**:
The condition that ends a **Stage**: the **Owner** approves, a tool passes, or a **Review** says pass. Nothing moves on without it, except that a failed **Code map** does not hold a **Feature** back.
_Avoid_: Gate, check (on its own)

**Repo checks**:
The `install`, `check` and `build` commands of a **Product repo**, run by the **Factory**'s tools to decide whether the code is **Green**.
_Avoid_: Tests, CI, check (on its own)

**Green**:
Said of code for which every one of the **Repo checks** passes. The opposite is red.
_Avoid_: Working, clean

### From idea to tickets

**Grilling**:
The interview in which an agent questions the **Owner** until no decision is left open.
_Avoid_: Brainstorming, discovery, requirements gathering

**Brief**:
The approved description of a new **Project**: problem, users, **MVP** scope, non-goals and constraints. It makes no technology choices.
_Avoid_: PRD, pitch, spec

**Feature**:
One addition to a **Project**, taken through the **Pipeline** as a unit from **Grilling** to its last merged **Ticket**.
_Avoid_: Epic, milestone, release

**MVP**:
The first **Feature** of every **Project**.
_Avoid_: V1, prototype

**Grill summary**:
The record of what **Grilling** settled for one **Feature**, and the only thing its **Spec** is written from besides the **Product repo** itself.
_Avoid_: Grill notes, chat history

**Spec**:
The approved description of what one **Feature** must do, against which its **Tickets** are built and judged.
_Avoid_: PRD, plan, design doc

**Ticket**:
One vertical slice of a **Spec**, small enough for one fresh agent and verifiable on its own.
_Avoid_: Issue, task, story

**Blocker**:
A **Ticket** that must be done before another can start.
_Avoid_: Dependency, prerequisite

**Ready ticket**:
A **Ticket** waiting for an agent whose **Blockers** are all done, so the **Runner** can start it now.
_Avoid_: Unblocked ticket, open ticket

### Ticket loop

**Ticket loop**:
The unattended run that implements, reviews and merges the **Ready tickets** of one **Feature**, one at a time, until none is left. A **Project** has at most one running; different projects can run theirs in parallel.
_Avoid_: Build, job, batch

**Runner**:
The program that drives the **Ticket loop**. During the loop only the **Runner** changes statuses, merges and pushes.
_Avoid_: Orchestrator, scheduler, bot

**Headless agent**:
An agent the **Runner** starts with a fresh context for one job, with nobody there to answer its questions.
_Avoid_: Worker, sub-agent, background agent

**Role**:
The kind of work a **Headless agent** is started for: implement, review or map. Each one can be given to a different agent CLI.
_Avoid_: Persona, agent type

**Allowlist**:
The commands a **Headless agent** may run without asking.
_Avoid_: Permissions, whitelist

**Attempt**:
One try by a **Headless agent** at making a **Ticket**'s code **Green** before its first **Review**.
_Avoid_: Round, iteration

**Review**:
The judgement of one **Ticket**'s changes against the coding standards and the **Spec**, made by a **Headless agent** that did not write them.
_Avoid_: Audit, QA

**Verdict**:
The outcome on the first line of a **Review** or of the scaffolding check report: pass, or fail with the main reason.
_Avoid_: Result, score

**Fix round**:
One repair of what a failed **Review** found, followed by a new **Review**.
_Avoid_: Attempt, retry

**Cap**:
A limit on the **Ticket loop**: how many **Attempts**, how many **Fix rounds**, or how long one agent run may take.
_Avoid_: Budget, quota, threshold

**Evidence**:
The saved output or **Review** that shows why an **Attempt** or **Fix round** failed.
_Avoid_: Error, trace

**Stuck ticket**:
A **Ticket** the **Runner** gave up on and handed to the **Owner**, shown by the status `ready-for-human`. A **Ticket** that is only waiting for its **Blockers** is not stuck.
_Avoid_: Blocked ticket, failed ticket

**Unblock**:
The conversation in which the **Owner** and an agent agree a way forward for a **Stuck ticket** and put it back in the **Ticket loop**.
_Avoid_: Fix, triage, escalation

**Run log**:
The history of one **Feature**'s **Ticket loop**: one line per **Ticket** outcome, and one for the **Code map**.
_Avoid_: Transcript, changelog

**Transcript**:
The full output of one **Headless agent** run, kept in the **Factory** and never in the **Product repo**.
_Avoid_: Run log, chat history

**Code map**:
The table in a **Product repo** that says what each module holds and what usually changes with it, redrawn when a **Feature** is finished.
_Avoid_: Architecture doc, index

**System map**:
The fuller, multi-file map that replaces a **Code map** once it has outgrown one table.
_Avoid_: Code map, diagram
