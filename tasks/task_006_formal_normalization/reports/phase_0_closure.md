# Phase 0 closure

DEC-04 is closed for the V3 prototype handoff with the following precise scope.

Rename cpis_tier to risk_tier and project product_id out of the original 14-attribute relation, obtaining S with 13 attributes. Let A contain the 12 retained CPIS attributes and B contain risk_tier and recommendation. A union B equals S and A intersection B is risk_tier. Under the V3 dependency risk_tier determines recommendation, the binary join is lossless. The min_score and max_score attributes enrich the domain lookup separately. Recovering product_id is a subsequent join to Batch on batch_id and requires valid, consistent batch references.

The executed notebook 04_dec04_closure_verification.ipynb verifies this reconstruction exactly for all 500 source rows, retaining weight_config_id and checking its product correspondence. This establishes snapshot evidence and the theorem under its stated dependencies.

The physical implementation derives score tiers in vw_cpis and omits stored Kelvin and duplicated evidence event IDs. It preserves operational source snapshots with documented dependencies. Earlier unconditional all-relations-BCNF statements and the conflicting 14/7 and 13/8 totals are superseded for physical implementation by docs/implementation/roadmap.md. This closure does not establish those historical blanket claims.

TASK-007 may proceed using the physical decisions recorded in the implementation roadmap. Source semantics requiring domain review remain visible, including manufacturer references, postal dependencies, and unavailable equipment metadata.
