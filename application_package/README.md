# Sparsh application package

Version 2.2, December 2026. Prepared by Rishaank Gupta (site.rishaank@gmail.com).

Status: design stage. CAD complete and checked; not yet built or tested with children.

| File | Contents |
|---|---|
| `01_PROJECT_BRIEF.pdf` | What Sparsh is, the need, status, cost, plan and team (start here) |
| `02_PROJECT_PRESENTATION.pdf` | 13 slides for a pitch or review panel |
| `03_PROJECT_BUDGET.xlsx` | Per-board cost, project budget with contingency, assumptions (live formulas) |
| `04_COMPONENT_BOM.csv` | Bill of materials with specifications, quantities, prices and sources |
| `05_CAD_PREVIEW.pdf` | Renders, guides, cross-sections and every printed part |
| `06_SYSTEM_ARCHITECTURE.pdf` | Mechanical, electronic and firmware design; pin map; power budget |
| `07_BUILD_AND_ASSEMBLY_GUIDE.pdf` | Printing, assembly, quality checks, troubleshooting |
| `08_PILOT_PLAN.pdf` | 6-week school pilot, measures, safeguarding, consent templates |
| `10_RISK_AND_SAFETY_REGISTER.pdf` | Risks, mitigations, safety rules, compliance |
| `11_TEST_AND_VERIFICATION_REPORT.pdf` | Results of the automated checks and the tests still to do |
| `SUPPORTING_EVIDENCE/09_RESEARCH_AND_EXISTING_SOLUTIONS.pdf` | The need, Braille standards, existing products, sources |
| `SUPPORTING_EVIDENCE/12_DESIGN_REVIEW.pdf` | The full design review |
| `SUPPORTING_EVIDENCE/stress_test_output.txt` | Raw output of tests/stress_tests.py |
| `SUPPORTING_EVIDENCE/clash_report.json` | CAD clash check result |

## Key numbers

- Per-board cost: ₹2,230 - ₹3,680 (estimate; ₹900 - ₹1,090 from listed prices).
- Funding for 3 prototypes and a 10-board pilot: ₹54,500 - ₹104,500, including 15% contingency.
- Automated checks: 60 passed, 0 failed, 4 warnings.

## Rebuilding

Everything here is generated from the design data. After any change, run `python tools/build_package.py` from the repository root (see the main README).
