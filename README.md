# FrostGuard working prototype

> Source-fidelity audit on 2026-12-01 confirmed the raw workbook is unchanged and found import precision defects affecting 50 phone numbers and 6,948 timestamps. See [the audit report](docs/implementation/raw_data_integrity_audit.md). Repair is pending.

A local Flask, MySQL and MongoDB application with green dashboard panels on a white background is implemented. It loads the V3 dataset and exposes batch monitoring, historical risk evidence, formula evaluation, evidence-backed propagation, sensor ingestion, quarantine transitions and an audit trail.

- [Setup and sign-in](docs/implementation/setup.md)
- [Dashboard filters, sorting and location history](docs/implementation/dashboard_filters.md)
- [10× dataset copy and dataset selector](docs/implementation/dataset_expansion.md)
- [Technical report](docs/implementation/technical_report.md)
- [Anonymous DOCX/PDF technical report deliverables](docs/implementation/report_documents.md)
- [Implementation roadmap and decisions](docs/implementation/roadmap.md)
- [API reference](docs/implementation/api.md)
- [Verification and remaining scope](docs/implementation/verification.md)
- [Detailed file inventory](docs/implementation/change_inventory.md)
- [Phase 0 closure](tasks/task_006_formal_normalization/reports/phase_0_closure.md)

The system suite previously passed 24 tests. The dashboard update adds 17 passing read-only checks for filters, sorting and location history. Live ingestion records readings and excursion flags. Live ingestion now creates separate persisted assessments, excursion flags, lineage-risk records and threshold-based quarantine orders using documented prototype calibration. The research AI extensions in the reference reports also remain pending. Review the verification boundaries before representing this as the complete research system.

A separate **10× replicated demo** is available from the dashboard Dataset dropdown, with **5,000 batches and 100,000 readings**. Original source files and database fingerprints remain unchanged. The copy is read only and explicitly labelled as replication. Its creation and integration passed 63 checks, including the existing dashboard filter cases.

## Original project documentation

The following text records the earlier project baseline. Current implementation status and setup are documented above.

# FrostGuard

**FROSTGUARD — Hybrid SQL–NoSQL Multi-Factor Cold-Chain Batch Integrity and Risk Propagation Intelligence System**

> **Current Project Status:** `TASK-001` Completed; `TASK-002` (Prompt 1 — Dataset Understanding & Inventory, Prompt 2A — Detailed Statistical Profiling, and Prompt 2B — Comprehensive Logical & Relational Integrity Audit) Completed, Reconciled & Fully Verified.  
> *No application code, database schemas, analytics engines, or dataset transformations have been implemented yet. Next stage: `TASK-003` (Data Quality Assessment & Preprocessing Decisions).*

---

## 1. Project Description

**FROSTGUARD** is a Hybrid SQL–NoSQL Multi-Factor Cold-Chain Batch Integrity and Risk Propagation Intelligence System designed for pharmaceutical and vaccine cold-chain monitoring. It addresses batch integrity assessment, environmental exposure analysis, risk assessment, batch lineage and risk propagation, shelf-life estimation, sensor integrity validation, and decision-support analytics.

The project is structured to serve simultaneously as:
- A **DBMS Project-Based Learning (PBL)** project
- A **functional software prototype**
- A **research-oriented system** with potential IEEE-style publication value
- A **hybrid relational SQL + NoSQL architecture**

---

## 2. Project Objectives

1. **Data Integrity & Traceability:** Audit, clean, normalize, and validate cold-chain batch and environmental exposure data while preserving the immutable original research dataset.
2. **Hybrid Database Architecture:** Design and implement a coordinated relational (MySQL) and document/time-series (MongoDB) persistence layer utilizing SQL schemas, views, stored procedures, functions, triggers, constraints, and audit logs alongside NoSQL schemas, collections, and indexes.
3. **Multi-Factor Cold-Chain Analytics:** Formulate and evaluate cold-chain integrity and risk models including CPIS, BRPE, ERSL, MKT, Sensor Integrity Validation, and AI-assisted Advisory Analysis.
4. **Full-Stack Decision-Support Prototype:** Expose analytical and operational workflows through modular backend APIs and an interactive frontend dashboard.
5. **Reproducible Research & Rigorous Documentation:** Maintain complete chronological task traceability, notebook-first empirical verification, and reproducible experimental configurations.

---

## 3. Scope & Data Preservation Policy

### Data Preservation Principle
The original FROSTGUARD research dataset and existing project reports are primary research assets and **must not be modified, overwritten, or deleted without explicit authorization**. All future data engineering follows a strict, traceable pipeline:

```text
Original Dataset (Immutable in data/raw/original_dataset/)
       ↓
Data Audit (scripts/data_audit/ & task notebooks)
       ↓
Documented Cleaning Decisions (data/processed/cleaned/ & data/processed/transformed/)
       ↓
Normalized Dataset (data/normalized/exports/)
       ↓
Database Import (database/mysql/ & database/mongodb/)
       ↓
Validation Against Original (data/normalized/validation/ & tests/data_validation/)
```

---

## 4. Planned vs. Implemented Components

| Component / Subsystem | Category | Current Status | Notes |
| :--- | :--- | :--- | :--- |
| **Project Folder Structure & Root Templates** | Infrastructure | **Implemented (`TASK-001`)** | 96 directories created; `.gitignore` and `.env.example` established |
| **Chronological Agent Logging & Task Summaries** | Governance | **Implemented (`TASK-001`)** | `docs/project_log/log.txt`, `docs/project_log/task_summaries/`, and `tasks/task_001_initial_project_setup/` |
| **Permanent Working Rules (Sections A–K)** | Governance | **Implemented (`TASK-001`)** | Summarized in this README (original `DBMS_EL` reference archived outside this repo) |
| **Dataset Understanding & Inventory (`TASK-002` Prompt 1)** | Data Engineering | **Implemented (`TASK-002` Prompt 1)** | 19-sheet & 220-column inventory, Data Dictionary review, 46-relationship inventory, and executed notebook under `tasks/task_002_dataset_understanding_audit/` |
| **Detailed Statistical Profiling (`TASK-002` Prompt 2A)** | Data Engineering | **Implemented (`TASK-002` Prompt 2A)** | Executed notebook `02_detailed_statistical_profiling.ipynb`, 7 domain profiling reports, 12 CSV profiling tables, and 6 SVG figures under `tasks/task_002_dataset_understanding_audit/` |
| **Logical & Relational Integrity Audit (`TASK-002` Prompt 2B)** | Data Engineering | **Implemented (`TASK-002` Prompt 2B)** | Executed notebook `03_logical_relational_integrity_audit.ipynb`, 8 CSV audit tables, 14 master findings `FIND-01`..`FIND-14`, targeted reconciliations completed under `tasks/task_002_dataset_understanding_audit/` |
| **Data Quality Assessment & Preprocessing (`TASK-003`)** | Data Engineering | **Implemented (`TASK-003`)** | Executed notebook `01_data_quality_assessment.ipynb`, 6 CSV decision registers, comprehensive data quality report, synthetic limitations report under `tasks/task_003_data_quality_assessment/` |
| **Conceptual Database Modelling (`TASK-004`)** | Database Design | **Planned (Next Stage)** | Entity-Relationship (ER) conceptual modelling, entity boundaries, and relationship cardinalities |
| **MySQL Relational Schema, Views, Procedures, Triggers** | Database (SQL) | **Planned** | Folders created under `database/mysql/`; no SQL implemented yet |
| **MongoDB Collections, Schemas, Indexes** | Database (NoSQL) | **Planned** | Folders created under `database/mongodb/`; no NoSQL schemas implemented yet |
| **CPIS — Composite Product Integrity Score** | Analytics | **Planned** | Directory created at `analytics/cpis/` |
| **BRPE — Batch Risk Propagation Engine** | Analytics | **Planned** | Directory created at `analytics/brpe/` |
| **ERSL — Effective Remaining Shelf Life** | Analytics | **Planned** | Directory created at `analytics/ersl/` |
| **MKT — Mean Kinetic Temperature** | Analytics | **Planned** | Directory created at `analytics/mkt/` |
| **Sensor Integrity Validation** | Analytics | **Planned** | Directory created at `analytics/sensor_integrity/` |
| **AI-Assisted Advisory Analysis** | Analytics | **Planned** | Directory created at `analytics/ai_advisory/` |
| **Backend API Service** | Backend | **Planned** | Folders created under `backend/`; framework selection pending |
| **Frontend Dashboard** | Frontend | **Planned** | Folders created under `frontend/`; framework selection pending |

---

## 5. Technology Stack & Verified Version Information

*Per Permanent Working Rule H, only verified host tools and versions are listed below; unselected or uninitialized package versions are explicitly marked as pending.*

| Layer / Tool | Technology | Verified Version / Status |
| :--- | :--- | :--- |
| **Operating System** | macOS | Verified host OS |
| **Version Control** | Git (`/opt/homebrew/bin/git`) | `git version 2.52.0` (Verified) |
| **Environment Manager** | Conda (`/opt/anaconda3/bin/conda`) | `conda 26.1.1` (Verified) |
| **Host Base Python** | Python (`/opt/anaconda3/bin/python3`) | `Python 3.13.9` (Verified on host) |
| **Project Python Environment** | Dedicated Conda environment: `frostguard` (`/opt/anaconda3/envs/frostguard`) | **Verified (`Python 3.11.18`)** — Packages: `pandas 3.1.1`, `numpy 2.4.6`, `openpyxl 3.1.5`, `ipykernel 7.4.0`, `nbformat 5.11.1`, `nbclient 0.11.0`, `pip 26.2.2`, `setuptools 84.2.1`, `wheel 0.48.0`, `packaging 26.3` |
| **Relational DBMS** | MySQL | **Planned** (Not yet initialized in `TASK-001`) |
| **NoSQL DBMS** | MongoDB (`/opt/homebrew/bin/mongod` present on host) | **Planned** (Not yet initialized in `TASK-001`) |
| **Analytical Workflow** | Jupyter Notebooks (`.ipynb`) + Python (`.py`) | **Planned** (Notebook-first workflow under `frostguard` kernel per Rule G) |
| **Backend Framework** | Python REST API (under `backend/app/`) | **Planned** (Not yet selected/installed) |
| **Frontend Framework** | Web UI (under `frontend/src/`) | **Planned** (Not yet selected/installed) |

---

## 6. Folder Structure Overview

```text
DBMS_EL/ (FROSTGUARD Repository Root)
├── README.md
├── .gitignore
├── .env.example
├── docs/
│   ├── project_overview/
│   │   └── permanent_working_rules.md
│   ├── project_log/
│   │   ├── log.txt
│   │   └── task_summaries/
│   │       └── TASK-001_project_structure_setup.md
│   ├── architecture/
│   │   ├── system_architecture/
│   │   ├── database_architecture/
│   │   └── diagrams/
│   ├── research/
│   │   ├── literature_review/
│   │   ├── research_gaps/
│   │   ├── novelty_analysis/
│   │   └── research_questions/
│   ├── database/
│   │   ├── data_dictionary/
│   │   ├── normalization/
│   │   ├── schema_design/
│   │   └── database_documentation/
│   ├── methodology/
│   ├── testing/
│   └── reports/
├── tasks/
│   └── task_001_initial_project_setup/
│       └── verification_evidence.md
├── data/
│   ├── raw/
│   │   └── original_dataset/
│   ├── processed/
│   │   ├── cleaned/
│   │   └── transformed/
│   ├── normalized/
│   │   ├── exports/
│   │   └── validation/
│   └── sample/
├── database/
│   ├── mysql/
│   │   ├── schema/
│   │   ├── tables/
│   │   ├── views/
│   │   ├── procedures/
│   │   ├── triggers/
│   │   ├── functions/
│   │   └── migrations/
│   ├── mongodb/
│   │   ├── schemas/
│   │   ├── collections/
│   │   └── indexes/
│   └── seed/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── services/
│   │   ├── models/
│   │   ├── repositories/
│   │   ├── core/
│   │   ├── middleware/
│   │   └── utils/
│   └── tests/
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── services/
│   │   ├── hooks/
│   │   ├── context/
│   │   ├── utils/
│   │   └── assets/
│   ├── public/
│   └── tests/
├── analytics/
│   ├── cpis/
│   ├── brpe/
│   ├── ersl/
│   ├── mkt/
│   ├── sensor_integrity/
│   └── ai_advisory/
├── scripts/
│   ├── data_audit/
│   ├── data_processing/
│   ├── database_setup/
│   ├── data_import/
│   └── utilities/
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── database/
│   ├── data_validation/
│   └── system/
├── experiments/
│   ├── configurations/
│   ├── results/
│   └── reproducibility/
└── outputs/
    ├── figures/
    ├── tables/
    ├── logs/
    └── generated_reports/
```

---

## 7. Installation, Environment Setup & Execution Instructions

### 7.1 Repository & Configuration Setup
1. Clone the repository and navigate to the project root:
   ```bash
   git clone https://github.com/PriyankaSrvce/FrostGuard.git
   cd DBMS_EL
   ```
2. When database or backend services are configured in future tasks, copy [.env.example](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/.env.example) to `.env` and populate local credentials (never commit `.env` to Git):
   ```bash
   cp .env.example .env
   ```

### 7.2 Mandatory Python Environment (`frostguard`)
All Python analysis, notebooks, scripts, and backend services must execute inside the dedicated **`frostguard`** Conda environment (never in uncontrolled global/system Python).

- **Verified Environment Location:** `/opt/anaconda3/envs/frostguard`
- **Verified Python Executable:** `/opt/anaconda3/envs/frostguard/bin/python`
- **Verified Python Version:** `Python 3.11.18`
- **Verified Base Packages:** `pip 26.2.2`, `setuptools 84.2.1`, `wheel 0.48.0`, `packaging 26.3`

```bash
# Activate and verify the dedicated frostguard Conda environment:
conda activate frostguard
which python
python --version
```

### 7.3 Dependency Installation
*Status:* No dependencies have been installed yet (`TASK-001` prohibits package installation). Dependency manifests (`environment.yml` / `requirements.txt` / `package.json`) will be documented here as packages are introduced by approved project tasks.

### 7.4 Execution & Testing Instructions
*Status:* Application services, analytical notebooks, database scripts, and automated test suites (`tests/`) are not yet implemented. Execution and test runner commands will be added here as each module is developed and verified.

---

## 8. Detailed Documentation Links

- **Permanent Working Rules & Project Standards:** [docs/project_overview/permanent_working_rules.md](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/docs/project_overview/permanent_working_rules.md)
- **Master Chronological Agent & Task Log:** [docs/project_log/log.txt](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/docs/project_log/log.txt)
- **TASK-001 Summary (Initial Project Setup):** [docs/project_log/task_summaries/TASK-001_project_structure_setup.md](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/docs/project_log/task_summaries/TASK-001_project_structure_setup.md)
- **TASK-001 Verification Evidence:** [tasks/task_001_initial_project_setup/verification_evidence.md](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_001_initial_project_setup/verification_evidence.md)
- **TASK-002 Summary (Dataset Understanding & Inventory — Prompt 1):** [docs/project_log/task_summaries/TASK-002_dataset_understanding_audit.md](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/docs/project_log/task_summaries/TASK-002_dataset_understanding_audit.md)
- **TASK-002 Workspace & Reports:** [tasks/task_002_dataset_understanding_audit/README.md](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/README.md)
- **Environment Variable Template:** [.env.example](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/.env.example)
