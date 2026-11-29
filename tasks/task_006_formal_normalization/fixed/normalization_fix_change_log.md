# FROSTGUARD Normalization Fix — Change Log

**Task:** TASK-006 Normalization Audit Fix
**Date:** 2026-11-28
**Auditor:** Antigravity Agent (Post-Audit Corrections)
**Scope:** 5 issues identified in normalization audit review
**Baseline:** FrostGuard-main.zip (original TASK-005 / TASK-006 outputs)

---

## Summary

| # | Change ID | File Modified | Issue Severity | Description |
|---|-----------|--------------|----------------|-------------|
| 1 | CHG-001 | `functional_dependency_register.csv` | Noteworthy | FD-ZONE-01 reclassified EMPIRICALLY_OBSERVED → PROVISIONAL_CONCEPTUAL |
| 2 | CHG-002 | `functional_dependency_register.csv` | Noteworthy | FD-CPISW-02 reclassified BUSINESS_RULE → PROVISIONAL_CONCEPTUAL |
| 3 | CHG-003 | `normalized_relation_schema.csv` | Minor | MKT_Result attribute_count clarified as 7+1v (7 stored + 1 virtual) |
| 4 | CHG-004 | `normalized_relation_schema.csv` | Minor | BRPE_Result.risk_tier FK to CPIS_Risk_Tier_Lookup declared |
| 5 | CHG-005 | `normalized_relation_schema.csv` | Minor | BRPE_Synthetic_Evidence.source_event_id annotated as denormalization cache |
| 6 | CHG-006 | `primary_foreign_key_register.csv` | Minor | FK_BRPE_Risk_Tier row added for BRPE_Result.risk_tier |

> [!NOTE]
> CHG-004 and CHG-006 address the same Issue 4 in two different files.

---

## Detailed Change Records

### CHG-001 — FD-ZONE-01 Classification Fix

**Issue:** #1 (Noteworthy)
**File:** `fixed/functional_dependency_register.csv`, row 9
**Field Changed:** `provenance_classification`
**Before:** `EMPIRICALLY_OBSERVED`
**After:** `PROVISIONAL_CONCEPTUAL`

**Justification:**
- FD-ZONE-01 (`zone_id → zone attributes`) describes a **surrogate primary key**, which is a **design choice** (Decision D-03), not an empirical observation.
- The TASK-006 `bcnf_verification_report.csv` (row 6) already correctly classifies it as `PROVISIONAL_CONCEPTUAL`.
- The TASK-006 `dependency_preservation_verification.md` (row for FD-ZONE-01) already correctly classifies it under Decision D-03.
- The TASK-005 register used `EMPIRICALLY_OBSERVED`, which was the wrong label — a surrogate PK is a design decision, not something observed from data.

**Business justification text also updated** to reference Decision D-03 and include audit fix annotation.

**Impact:** None on normalization correctness. Resolves cross-document classification inconsistency.

---

### CHG-002 — FD-CPISW-02 Classification Fix

**Issue:** #2 (Noteworthy)
**File:** `fixed/functional_dependency_register.csv`, row 27
**Field Changed:** `provenance_classification`
**Before:** `BUSINESS_RULE`
**After:** `PROVISIONAL_CONCEPTUAL`

**Justification:**
- FD-CPISW-02 (`product_id → weight_config_id`) claims a 1:1 relationship between products and weight configurations.
- The original classification cited Rule BR-12, but BR-12 is titled "CPIS Weight Sum Normalization" and governs only Σwi = 1.0000.
- BR-12 says **nothing** about one-config-per-product uniqueness.
- TASK-006 `dependency_preservation_verification.md` already correctly reclassified this as `PROVISIONAL_CONCEPTUAL` with the note: "Rule BR-12 only enforces Σwi = 1.0000; 1:1 uniqueness is a provisional conceptual modeling assumption."
- If this were enforced as a hard `UNIQUE(product_id)` constraint based on the false business-rule claim, the system would incorrectly reject valid future configurations (e.g., versioned configs for the same product).

**Business justification text updated** to accurately describe the provisional nature and include audit fix annotation.

**Impact:** Prevents potential over-constraint in TASK-007 physical implementation. Resolves cross-document classification inconsistency.

---

### CHG-003 — MKT_Result Attribute Count Clarification

**Issue:** #3 (Minor)
**File:** `fixed/normalized_relation_schema.csv`, row 19 (MKT_Result)
**Field Changed:** `attribute_count`, `attribute_list`, `table_purpose`
**Before:** `attribute_count = 8`, `mkt_kelvin` listed without annotation
**After:** `attribute_count = 7+1v`, `mkt_kelvin` marked as `[VIRTUAL GENERATED]`

**Justification:**
- MKT_Result has 7 physically stored attributes + 1 virtual generated column (`mkt_kelvin = mkt_celsius + 273.15`).
- The normalization report (DEC-06) correctly notes `mkt_kelvin` as a virtual generated column.
- The BCNF verification report (FD-MKT-01) states "8 attributes (mkt_kelvin is generated formula)" but lists only 6 non-formula dependents.
- Clarifying as `7+1v` resolves the messaging inconsistency.
- FD-MKT-01 covers 6 dependents: `{mkt_status, mkt_celsius, reading_count, duration_hours, arithmetic_mean_c, activation_energy_dh}`.
- FD-MKT-02 separately governs: `mkt_celsius → mkt_kelvin`.

**Impact:** Cosmetic. No effect on BCNF correctness.

---

### CHG-004 — BRPE_Result.risk_tier FK Declaration (normalized_relation_schema.csv)

**Issue:** #4 (Minor)
**File:** `fixed/normalized_relation_schema.csv`, row 21 (BRPE_Result)
**Field Changed:** `foreign_keys`
**Before:** No FK for `risk_tier`
**After:** `risk_tier -> CPIS_Risk_Tier_Lookup(risk_tier)` added with audit annotation

**Justification:**
- BRPE_Result contains a column `risk_tier`.
- CPIS_Result also has `risk_tier` with a declared FK → `CPIS_Risk_Tier_Lookup(risk_tier)`.
- Inspection of the original dataset confirms BRPE_Results uses the same vocabulary: `{intact, monitor, assess, compromised}`.
- If the domains are the same, the FK should be declared for referential integrity.
- If TASK-007 discovers the BRPE tier values differ, the column should be renamed (e.g., `brpe_risk_level`).

**Impact:** Closes a referential integrity gap. Relevant to TASK-007 physical design.

---

### CHG-005 — BRPE_Synthetic_Evidence.source_event_id Denormalization Annotation

**Issue:** #5 (Minor)
**File:** `fixed/normalized_relation_schema.csv`, row 22 (BRPE_Synthetic_Evidence)
**Field Changed:** `attribute_list`, `table_purpose`
**Before:** `source_event_id` listed without annotation
**After:** `source_event_id` annotated as `[DESIGN NOTE: denormalization cache — recoverable via JOIN to BRPE_Result]`

**Justification:**
- BRPE_Synthetic_Evidence stores `source_event_id` and also has FK `assessment_id → BRPE_Result(assessment_id)`.
- BRPE_Result already stores `source_event_id`.
- Therefore: `assessment_id → BRPE_Result.source_event_id` (via FK join), making the local copy transitively determined.
- This is **not a normalization violation** — the determinant `synthetic_evidence_id` is the PK (a superkey), so BCNF holds.
- It is a **deliberate denormalization cache** that TASK-007 should explicitly decide on: retain for query performance or remove and use JOINs.

**Impact:** None on normalization correctness. Design observation for TASK-007.

---

### CHG-006 — BRPE_Result.risk_tier FK Declaration (primary_foreign_key_register.csv)

**Issue:** #4 (same as CHG-004)
**File:** `fixed/primary_foreign_key_register.csv`, row 78 (new row after line 77)
**Before:** No FK row for BRPE_Result.risk_tier
**After:** New row added:
```
BRPE_Result,FOREIGN_KEY,FK_BRPE_Risk_Tier,risk_tier,CPIS_Risk_Tier_Lookup,risk_tier,N:1,NOT NULL,[AUDIT FIX 2026-11-28]: BRPE risk tier references same domain vocabulary as CPIS ({intact, monitor, assess, compromised}). FK closes referential integrity gap. TASK-007 must verify domain equivalence; if BRPE uses different vocabulary, rename to brpe_risk_level instead.
```

**Justification:** Same as CHG-004.

**Impact:** Same as CHG-004.

---

## Files Modified

| File | Location | Changes |
|------|----------|---------|
| `functional_dependency_register.csv` | `fixed/` | 2 rows modified (FD-ZONE-01, FD-CPISW-02) |
| `normalized_relation_schema.csv` | `fixed/` | 3 rows modified (MKT_Result, BRPE_Result, BRPE_Synthetic_Evidence) |
| `primary_foreign_key_register.csv` | `fixed/` | 1 row added (FK_BRPE_Risk_Tier) |

---

## Verification Checklist

- [x] Original source files NOT modified (originals remain in `reports/`)
- [x] Fixed files placed in `fixed/` directory
- [x] All 5 audit issues addressed
- [x] No normalization correctness affected
- [x] All BCNF proofs remain valid
- [x] 38-FD count unchanged
- [x] Decomposition proofs unchanged
- [x] Cross-document consistency improved
- [x] TASK-007 action items clearly annotated

---

## Recommended Next Steps for TASK-007

1. **Resolve FD-CPISW-02 (Issue 2)** — Decide whether `UNIQUE(product_id)` constraint on `CPIS_Weight_Configuration` is mandatory or conditional. If versioned configs are allowed, do NOT enforce as UNIQUE.
2. **Verify BRPE risk_tier domain (Issue 4)** — Confirm BRPE uses same `{intact, monitor, assess, compromised}` vocabulary. If yes, implement `FK_BRPE_Risk_Tier`. If different, rename to `brpe_risk_level`.
3. **Decide on source_event_id in BRPE_Synthetic_Evidence (Issue 5)** — Retain as denormalization cache or remove and query via JOIN to BRPE_Result.
4. **Implement mkt_kelvin as GENERATED column** — `GENERATED ALWAYS AS (mkt_celsius + 273.15) VIRTUAL`.
5. **Add CPIS score-range CHECK constraint** — As documented in `dependency_preservation_verification.md` Section 4.3.
