# FROSTGUARD — Permanent Working Rules & Project Standards

> **Status:** Active & Mandatory across all FROSTGUARD tasks  
> **Established in:** `TASK-001` (`task_001_initial_project_setup`)  
> **Last Updated:** 2026-11-23

These permanent working rules govern all development, research, data handling, documentation, environment management, verification, and task execution for **FROSTGUARD** (*Hybrid SQL–NoSQL Multi-Factor Cold-Chain Batch Integrity and Risk Propagation Intelligence System*).

---

## A. Naming Convention

Use consistent, descriptive naming throughout the project:

- **Folder names:** lowercase `snake_case`
- **Python files:** `snake_case.py`
- **Jupyter notebooks:** descriptive `snake_case.ipynb`
- **SQL files:** descriptive `snake_case.sql`
- **Documentation:** descriptive `snake_case.md`
- **Task IDs:** sequential `TASK-001`, `TASK-002`, `TASK-003`, etc.
- **Task folders:** `task_001_descriptive_task_name`
- **Experiment IDs:** sequential and descriptive
- **Prohibited ambiguous names:** Avoid names such as `final`, `final2`, `new`, `latest`, `updated`, or `random` unless they are genuinely meaningful.

Every substantial task must have a clearly identifiable task ID and an appropriately named workspace folder.

---

## B. Task-Based Folder Organization

Organize substantial tasks in dedicated task folders under `tasks/`:

```text
tasks/
├── task_001_initial_project_setup/
├── task_002_dataset_quality_audit/      (created only when TASK-002 begins)
├── task_003_database_design/            (created only when TASK-003 begins)
└── ...
```

- Create task-specific subfolders **only when needed** for that active task.
- Do not create excessive empty folders.
- Logically group task-related notebooks, scripts, results, documentation, verification evidence, and decisions within the corresponding task folder.

---

## C. Mandatory Documentation

Documentation is mandatory for every substantial task. Before performing a task, identify what documentation will be required.

At the completion of every task:
1. Update the master project log ([docs/project_log/log.txt](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/docs/project_log/log.txt)).
2. Record the exact prompt provided to the agent.
3. Record the agent's response or final report.
4. Record actions actually performed.
5. Record files created, modified, and deleted.
6. Record errors and issues.
7. Record decisions and their rationale.
8. Record verification performed.
9. Create or update the task-specific summary under `docs/project_log/task_summaries/`.
10. Update relevant technical documentation.
11. Update the root [README.md](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/README.md) if the project status, setup, architecture, dependencies, or important project information changed.

Never claim documentation was updated unless it was actually updated and verified on disk.

---

## D. Master Agent Log

Maintain [docs/project_log/log.txt](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/docs/project_log/log.txt):

- Append task entries chronologically.
- Never silently overwrite or delete historical log entries.
- If correcting a previous record, explicitly record the correction.
- Every task entry must include:
  - Task ID
  - Task name
  - Date/time
  - Objective
  - Exact prompt
  - Agent response/report
  - Actions performed (clearly distinguishing **requested actions**, **actually performed actions**, **verified results**, and **unverified claims**)
  - Files created
  - Files modified
  - Files deleted
  - Issues
  - Decisions
  - Verification
  - Summary
  - Status
  - Next approved task

---

## E. Individual Task Documentation

Create a task summary for every substantial task under `docs/project_log/task_summaries/` using a consistent naming convention (e.g., `TASK-001_project_structure_setup.md` / `TASK-001_initial_project_setup.md`, `TASK-002_dataset_quality_audit.md`, `TASK-003_database_design.md`).

Each summary must explain:
- What was done
- Why it was done
- What changed (files created, modified, deleted)
- What was verified
- What issues remain
- What the next approved step is

---

## F. Python Environment — Mandatory

All project Python work must use the dedicated Python environment named **`frostguard`**. Never use uncontrolled system/global Python for project work.

1. **Preferred approach:** Use Conda/Mamba if available and establish an environment named `frostguard`.
2. **Fallback approach:** If Conda/Mamba is unavailable, establish a project-local virtual environment and document the setup clearly, treating it as the dedicated FROSTGUARD environment.
3. Verify the active Python executable and environment before executing project Python work.
4. Record the Python version.
5. Record important dependency versions.
6. Keep dependency manifests updated.
7. Do not install packages without a project requirement.
8. Document every significant environment modification.

---

## G. Notebook-First Python Workflow

When Python is used for analysis, exploration, auditing, experimentation, visualization, or data validation, prefer **Jupyter notebooks (`.ipynb`)**.

Notebooks must:
- Have descriptive `snake_case.ipynb` filenames
- Use the `frostguard` environment/kernel
- Contain Markdown explaining objectives and methodology
- Be divided into logically organized sections
- Include reproducible code
- Explain findings and limitations
- Avoid unnecessary or unexplained code
- Record data sources
- Record relevant environment information

Use Python scripts (`.py`) when reusable, stable, modular, or production-oriented code is appropriate. Do not replace notebook-based analysis with a script-only workflow unless there is a clear technical reason, and document that reason.

---

## H. README and Version Documentation

Maintain a detailed, organized root [README.md](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/README.md) containing:
- Project description
- Objectives
- Scope
- Current status
- Technology stack
- Technology versions, where known
- Planned versus implemented components
- Folder structure
- Installation/setup instructions
- Environment setup
- Dependency installation
- Execution instructions
- Testing instructions
- Links to detailed documentation

Never invent version numbers or implementation status. Maintain version information for software, databases, frameworks, Python, important packages, and relevant tools as they are selected and used.

---

## I. Change Safety & Data Preservation

Before modifying existing files:
- Inspect them.
- Determine whether they are important existing assets.
- Avoid overwriting them without necessity and documentation.
- Preserve original data and reports.
- Document all modifications.

Never delete files or datasets without explicit authorization. If a change is potentially destructive, stop and request approval.

**Data Preservation Pipeline:**
```text
Original Dataset (Immutable)
       ↓
Data Audit
       ↓
Documented Cleaning Decisions
       ↓
Normalized Dataset
       ↓
Database Import
       ↓
Validation Against Original
```

---

## J. Verification

For every task, verify the result with concrete evidence rather than relying on unverified claims:
- Folder listings
- File listings
- Test output
- Environment verification
- Notebook execution status
- Database validation
- Checksums or file-preservation checks when appropriate

Clearly identify what was verified and what remains unverified.

---

## K. Task Control

Work only on the currently approved task. Do not automatically proceed to the next project stage.

At the end of every task:
1. Complete the task.
2. Document it.
3. Verify it.
4. Summarize it.
5. Update the log.
6. **Stop and wait for the next instruction.**

