# Technical report documents

## Deliverables

The anonymous technical report is generated from the supplied `REPORT FORMAT 2026.docx` layout reference and delivered in both editable and fixed-layout formats:

- `output/technical_report/FROSTGUARD_Technical_Report.docx`
- `output/technical_report/FROSTGUARD_Technical_Report.pdf`

The report is 24 rendered pages and includes the required academic structure: title and certificate pages, contents, abbreviations, introduction, SRS, architecture, DFD levels, ER/normalization, physical database implementation, migration and data-integrity audit, MongoDB, risk engine, backend/API, dashboard, security, testing, deployment, conclusion, references, and appendix evidence.

## Format and visual verification

- The supplied template's letter page size, bordered page system, Times New Roman hierarchy, academic front matter, footer pattern, and required chapter sequence were retained or adapted.
- Figures are stored under `output/technical_report/figures/` and are embedded inline in the DOCX with captions.
- Tables use green header bands and are captioned in sequence.
- The PDF was exported from the final DOCX and rendered to PNG for inspection of all 24 pages.
- The report contains no candidate, guide, examiner, or other personal names. Core author metadata is blank.

## Evidence recorded

The report records the current implementation state, including the 87 passing automated tests, healthy local MySQL/Mongo services, original workbook SHA-256, expanded 10× counts, read-only expanded-dataset boundary, dashboard filter behavior, and the two known raw-data import precision limitations (50 phone values and 6,948 timestamps).
