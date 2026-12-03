# TASK-017 — Separate 10× dataset copy

Completed the requested separate copy with 5,000 batches, 100,000 readings, 10,000 shipments and all linked assessments. Original source and database fingerprints are unchanged. The expanded copy has explicit replica/source identifiers and preserves original measurements and timestamps.

Added original/expanded dashboard selection with clear replicated-data labelling and read-only enforcement. After explicit user approval, enabled a dedicated reader limited to the expanded database and exact local Docker client host. All 63 checks executed for this task passed. Browser overview and product filtering were verified. Prior precision defects in the original import remain separate.

See [the complete implementation record](../../implementation/dataset_expansion.md) for exact prompts, approval, files, database actions, resolved issues and verification. No next task has been started.
