# FrostGuard enhancement documentation (TASK-020)

Started 2026-12-13. This folder records the work planned for the final demo: what we will add, why,
how it will be tested and what we concluded. Nothing listed here is built or tested unless its status says so. Phases 1-5 were built on 2026-12-15 and Phase 6 (live simulation and demo) on 2026-12-16; the current status of every item is in `plan.md`. Demo instructions: [../../demo/DEMO_SCRIPT.md](../../demo/DEMO_SCRIPT.md).

| File | Contents |
|---|---|
| [../../plan.md](../../plan.md) | Checklist of all planned additions and build order |
| [01_additions_backlog.md](01_additions_backlog.md) | Every proposed addition, with status |
| [02_synthetic_data_method.md](02_synthetic_data_method.md) | Where data comes from and how new data will be generated and validated |
| [03_experiment_plan.md](03_experiment_plan.md) | Inventory of hard-coded values, and the experiments that will justify or replace them |
| [04_experiment_log.md](04_experiment_log.md) | Results of each experiment run (E1-E15, failed runs included); raw results in `results/` |
| [05_decision_log.md](05_decision_log.md) | Decisions, reasons and open questions |
| [06_generator_parameters.md](06_generator_parameters.md) | Every synthetic-data parameter with value, status and basis (generated from code) |

## Documentation rules
1. Write the question, method and acceptance criteria **before** running an experiment.
2. Record every run, including failed and unfavourable ones. Never overwrite an earlier result.
3. Each result names the script, data version, random seed, parameters and code commit.
4. No value is adopted without a citation or an experiment ID.
5. Mark data and events as real, synthetic or simulated.
6. Follow [the permanent working rules](../project_overview/permanent_working_rules.md) and append to `docs/project_log/log.txt`.
