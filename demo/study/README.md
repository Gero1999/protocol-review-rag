# Synthetic study packet

The protocol, amendment, participant IDs, dates, and measurements were
created for this demo. The CSVs cover a small subset of the fields a
submission may contain. The reviewed mappings are specific to this study.

- `subjects.csv` defines the expected Visit 3 cohort, anchor date, and
  applicable version for each participant.
- `sv.csv`, `vs.csv`, and `lb.csv` carry observed visit, blood pressure,
  and chemistry records.
- `rules.json` holds reviewed windows and test code mappings for both versions.
- `expected_findings.json` is a test fixture. Subjects omitted from a check's
  list of flags are expected to pass that check.

## Protocol structure

The original documents are short protocol excerpts for the Visit 3 review.
They use selected elements of ICH M11 as a structural reference.
[ICH M11 template](https://database.ich.org/sites/default/files/ICH_Step4_M11_Final_Template_2025_1119.pdf)

| Template element | In this packet |
| --- | --- |
| Title page | Protocol identifier, version, date, and issue on each version. |
| Section 1.1, Protocol Synopsis | A short description of the fictional study design and excerpt scope. |
| Section 1.3, Schedule of Activities | A visit table with the target day, allowable window, and required measurements. |
| Section 8, Trial Assessments and Procedures | Separate Visit 3 requirements for timing, blood pressure, and chemistry. |
| Current amendment summary | A version-to-version change with its rationale, affected sections, and participant applicability. |

The packet covers scheduled assessments and version changes. The full
template also covers trial objectives and estimands, eligibility, safety
reporting, statistical considerations, and trial oversight.

## Regenerate the CSVs

Regenerate the CSVs with `python scripts/generate_study.py` from the repo
root. To preserve the supplied study, use `--output` with another directory.
