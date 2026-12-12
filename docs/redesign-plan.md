# ie_edu redesign plan

As of 2026-12-12. Shared version: https://claude.ai/artifact/5yUJRhVwa4416YVrkWj5hs

## Goals and scope

The `ie_edu` app is rebuilt as one app with three modules: shared Academics data, TABEE quality tracking
for undergraduate curricula, and Capstone (merged from `ie_capstone_project`). The end result is PI
values per curriculum and academic year, computed from student-level CLO scores, so deficient areas show
up and student progress can be tracked.

- **In scope:** the three modules, new doctype names, validation, the scores-to-PI pipeline, reports, an
  indirect-assessment placeholder, and migration on ic2-dev then ic2-prod.
- **Out of scope for now:** master and PhD modules. They will be named after their QA method (for example
  Research QA, Industrial QA) once agreed with the department chair.
- **Data:** the existing data is exported to CSV and re-imported into the new doctypes. No rename patches.
- **ABET:** no longer used. Every ABET reference is removed.

## Modules and naming

Doctype names are unique across the whole site, so names carry their own meaning instead of the `EDU`
and `CAP` code prefixes. Shared doctypes use plain names; Frappe Education will not be installed, and no
installed app uses these names. QA-specific doctypes are prefixed with their framework (`TABEE`), so a
future framework gets its own prefix (for example `AUNQA`).

| Module | Folder | Holds | Name style |
| --- | --- | --- | --- |
| Academics | `ie_edu/academics/` | Data shared by every curriculum | Plain: `Course`, `Student` |
| TABEE | `ie_edu/tabee/` | Undergraduate quality tracking | `TABEE PO`, `TABEE Course Portfolio` |
| Capstone | `ie_edu/capstone/` | Capstone groups and evaluations | `Capstone Group`, `Capstone Evaluation` |

Desktop: the **IE Undergrad** icon opens a sidebar with Academics setup, TABEE and Capstone. The
**IE Grad** icon is hidden until the master and PhD modules exist. A single role, `EDU Manager`, stays
for now.

## Doctypes and fields

Each old doctype maps to one new doctype; five are new. Child tables are prefixed with their parent's
name.

### Academics

| Doctype | Replaces | Key fields |
| --- | --- | --- |
| Curriculum | EDU Curriculum | name (EN), abbreviation, revision year (TH/EN), **degree_level** (Bachelor / Master / Doctoral) |
| Course | EDU Course | course number, abbreviation, name (TH/EN). No curriculum: a course serves several curricula. |
| Student | EDU Student | student ID, names (TH/EN), curriculum |
| Section | EDU Section | section number |
| Section Link (child) | EDU Section Link | section |
| Academic Year | EDU Evaluation Year | year (TH/EN) |
| Grading Scale | EDU Score Scaling | name, method, min, max, thresholds 1–4 |
| Assessment Tool | EDU Assessment Tool | name |

### TABEE

| Doctype | Replaces | Key fields |
| --- | --- | --- |
| TABEE PO | EDU PO | curriculum, number, description (TH/EN) |
| TABEE TK | EDU TK | curriculum, number, description (TH/EN) |
| TABEE PI | EDU PI | curriculum, PO, TK, number, description (TH/EN) |
| TABEE Course Portfolio (submittable) | EDU Course CI | course, curriculum, academic year, sections, discussion |
| ↳ TABEE Course Portfolio CLO | EDU Course CI CLO | CLO number, description (TH/EN) |
| ↳ TABEE Course Portfolio PI Map | EDU Course CI CLO PI Map | CLO number, PI, CLO description (display only) |
| ↳ TABEE Course Portfolio Rubric | EDU Course CI Rubric | CLO number, level 0–4 descriptions |
| ↳ TABEE Course Portfolio CLO Result | EDU Course CI Eval | CLO number, assessment tool, question, **source** (Manual / Score Collection), counts at levels 0–4, total, average, % at level 2 or above, discussion |
| ↳ TABEE Course Portfolio Evidence | ABET and file slots | type (raw scores / student work / other), CLO number, file, note |
| TABEE Score Collection (submittable) | EDU Eval Collection | portfolio, CLO number, grading scale, source (Excel / Capstone) |
| ↳ TABEE Score Collection Row | EDU Eval Collection Table | student, section, raw score, score 0–4 |
| TABEE Survey Instrument | new | name, conducted by (Faculty / Department), scale min, scale max |
| TABEE Indirect Assessment (submittable) | new | curriculum, academic year, instrument, source (Manual / In-system), respondents, evidence file |
| ↳ TABEE Indirect Assessment Item | new | item text, PI, score on instrument scale, % meeting target (optional) |
| TABEE Settings (single) | new | pass level (2), pass rate (70%), default PI method, direct/indirect weights, survey conversion method |

### Capstone

| Doctype | Replaces | Key fields |
| --- | --- | --- |
| Capstone Group | CAP Group | curriculum, academic year, advisor, co-advisor |
| ↳ Capstone Group Member | CAP Group Table | student |
| Capstone Evaluation | CAP Eval | curriculum, academic year, capstone course, CLO, evaluator, grading scale |
| ↳ Capstone Evaluation List | CAP Eval List | group |
| ↳ Capstone Evaluation Score | CAP Eval Score | recipient (student or group), score |
| Capstone Evaluation Complex | CAP Eval Complex | evaluator, group (name to be confirmed) |

The portal page (`www/capstone`) and the APIs (`api/auth.py`, `api/eval.py`) move into the Capstone
module with updated method paths.

## Validation rules

All checks run on the server in `validate`, so they hold for forms, imports and APIs alike. Descriptions
shown beside CLO numbers are overwritten from the CLO table on every save; they are never a source of
truth.

| Doctype | Rule |
| --- | --- |
| TABEE PO, TK, PI | Number unique per curriculum; curriculum is Bachelor level |
| TABEE PI | PO and TK belong to the same curriculum as the PI |
| TABEE Course Portfolio | One per course + curriculum + academic year; curriculum is Bachelor level |
| TABEE Course Portfolio | A section appears in only one portfolio per course and academic year |
| TABEE Course Portfolio | CLO numbers unique; every CLO number in PI Map, Rubric, CLO Result and Evidence exists in the CLO table |
| TABEE Course Portfolio | Every mapped PI belongs to the portfolio's curriculum; no duplicate CLO–PI pair |
| TABEE Course Portfolio | On submit: every CLO has a PI mapping and a result |
| CLO Result (Manual) | Counts are 0 or more; total = sum of counts |
| CLO Result (Score Collection) | Read-only; filled from the submitted Score Collection |
| TABEE Score Collection | Portfolio exists; CLO number exists in it; one collection per portfolio + CLO |
| TABEE Score Collection Row | Score 0–4; no duplicate student; section is one of the portfolio's sections |
| TABEE Score Collection Row | Student's curriculum differs from the portfolio's → warning, not an error |
| TABEE Indirect Assessment Item | PI belongs to the same curriculum; score within the instrument's scale |
| Capstone Evaluation | CLO exists in the capstone course's portfolio for that curriculum and year |

## Scores to PI pipeline

Every direct source ends as one result per CLO in a submitted course portfolio. PI values are never
stored; reports compute them from submitted portfolios and indirect assessments.

```mermaid
flowchart LR
    excel[Excel raw scores] --> sc[Score Collection<br/>0–4 per student per CLO]
    cap[Capstone evaluations] --> sc
    sc --> res[Portfolio CLO Result<br/>counts, average, % at 2+]
    docx[Instructor docx] -- manual counts --> res
    res --> pid[PI direct<br/>with fail flag]
    survey[Surveys] --> ia[Indirect Assessment<br/>item scores, own scale]
    pid --> pio[PI overall<br/>direct + indirect]
    ia --> pio
```

1. **Excel raw scores:** staff import raw scores into a Score Collection for one portfolio and CLO. The
   grading scale converts each raw score to a level 0–4.
2. **Capstone:** the Capstone module combines committee, advisor and peer scores into one score per
   student per CLO, then creates or updates a Score Collection with source Capstone.
3. **Instructor docx:** staff type the counts at each level into a CLO Result row with source Manual.
   These rows count toward PI values but carry no student data. Manual entry can be switched off later.
4. **Submit:** submitting a Score Collection fills its CLO Result row (counts, average, % at level 2 or
   above). Cancelling it clears the row.
5. **Surveys:** summary results are entered into an Indirect Assessment against PIs, on the
   instrument's own scale. Reports convert them to 0–4.

Student progress comes from Score Collection rows: student × course × CLO × year, linked to PIs through
the portfolio's mapping.

## Reports and settings

Calculation methods live in report code, not in stored data, so a method can be added or changed
without re-entering anything. The analysis report shows every method; the executive report shows only
the default set in TABEE Settings.

| Report | Filters | Shows |
| --- | --- | --- |
| CLO Results | curriculum, academic year, course | Per CLO: average level, % at level 2 or above, failed flag (below 70%), source |
| PI Analysis | curriculum, academic year, **method**, direct / indirect / overall | Per PI: value under the chosen method, contributing CLOs and courses, failed CLO count, mapping change from the previous year |
| PI Executive Summary | curriculum, academic year | Per PI: default-method value, deficient flag, trend over past years |
| Mapping Change | curriculum, academic year | Per course portfolio: CLO–PI pairs added, removed and kept versus last year, stability % |
| Student Progress | curriculum, student | Per student: CLO levels by course and year, rolled up by PI (Score Collection data only) |

### Initial PI methods (direct)

- **Pooled:** all student results from all mapped CLOs combined; larger classes weigh more. Manual rows
  add their counts.
- **Average of CLOs:** each mapped CLO counts equally.
- **Weakest CLO:** the lowest mapped CLO result.

Each method gives both an average level and a % at or above the pass level. The failed flag applies to
direct assessment only.

### TABEE Settings

| Setting | Initial value |
| --- | --- |
| Pass level | 2 |
| Pass rate | 70% |
| Default PI method | Pooled |
| Direct / indirect weight | To be decided |
| Survey conversion | Linear to 0–4 |

## Migration steps

The work is done and verified on ic2-dev first; ic2-prod repeats the same scripted steps. ic2-dev is a
clone of ic2-prod, so the export scripts are tested on real data.

1. **Back up** both sites (`bench backup --with-files`) before any change.
2. **Export** every EDU and CAP doctype with data to CSV, with a script that also writes the column
   mapping to the new field names. Attachments are exported as files.
3. **Build** the new modules and doctypes in `ie_edu` on a branch. Move the capstone code, portal page
   and APIs into the Capstone module and update method paths.
4. **Remove ABET leftovers** and the attachment file-moving code (see `docs/known-issues.md`); grep the
   app for `abet`.
5. **Retire the old doctypes** with a patch that deletes the EDU and CAP doctypes and drops their
   tables, plus the orphan tables `tabEDU SO`, `tabEDU Course CI CSO` and `tabEDU Course CI CSO SO Map`.
6. **Retire `ie_capstone_project` safely:** its doctypes are deleted by the patch first, then the app is
   removed from the site and bench. Running `uninstall-app` while it still owns doctypes would delete
   them along with their data.
7. **Import** the CSVs in dependency order: Academics, then TABEE outcomes (PO, TK, PI), then
   portfolios, then Score Collections, then Capstone. Re-attach evidence files.
8. **Verify** record counts against the export, open sample portfolios and capstone evaluations, and run
   each report.
9. **Repeat on ic2-prod** in a maintenance window, after the ic2-dev run is signed off.

| Order | Data in old doctype | Goes to |
| --- | --- | --- |
| 1 | EDU Curriculum, Course, Student, Section, Evaluation Year, Score Scaling, Assessment Tool | Academics doctypes |
| 2 | EDU PO, TK, PI | TABEE PO, TK, PI |
| 3 | EDU Course CI and child tables | TABEE Course Portfolio |
| 4 | EDU Eval Collection | TABEE Score Collection |
| 5 | CAP Group, Eval, Eval Complex and child tables | Capstone doctypes |

## Open questions

- [ ] What does CAP Eval Complex do differently from CAP Eval, and what should it be called?
- [ ] Direct / indirect weights for the PI overall value.
- [ ] Survey details: instruments, scales from the Faculty of Engineering, and which surveys run in our
      own system.
- [ ] Should pass level and pass rate stay global, or be set per curriculum?
- [ ] Roles: keep one `EDU Manager` role, or split later (for example a Capstone Evaluator role for
      portal users)?
- [ ] Master and PhD modules, after discussion with the department chair.
