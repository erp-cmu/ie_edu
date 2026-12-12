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

Desktop: the **TABEE** icon (renamed from IE Undergrad) opens a sidebar with Academics setup, TABEE and Capstone. The **IE Grad** desktop
icon and sidebar are removed; a future QA module gets its own icon, named after its framework. A single
role, `EDU Manager`, stays for now.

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
| TABEE Survey Instrument | new | name, conducted by (Faculty / Department), scale min, scale max, run in system (yes / no) |
| ↳ TABEE Survey Instrument Question | new | question (TH/EN), PI |
| TABEE Survey Invitation | new | instrument, curriculum, academic year, graduate, email, one-time token, sent on, expires on, responded on. The emailed link opens a public survey page with no login. |
| TABEE Survey Response | new | instrument, curriculum, academic year, invitation, respondent (graduate), submitted on. Used only by in-system instruments, first the graduate survey. |
| ↳ TABEE Survey Response Answer | new | question, score |
| TABEE Indirect Assessment (submittable) | new | curriculum, academic year, instrument, source (Manual for external surveys / In-system, aggregated from Survey Responses), respondents, evidence file |
| ↳ TABEE Indirect Assessment Item | new | item text, PI, score on instrument scale, % meeting target (optional) |
| TABEE Assessment Policy | new | curriculum, academic year, pass level, pass rate, default PI method, direct weight, indirect weight, survey conversion, minimum complexity criteria, complexity aggregation |
| TABEE Complexity Criterion | new | number (1–7), description (TH/EN), mandatory (yes for criterion 1), active |

### Capstone

| Doctype | Replaces | Key fields |
| --- | --- | --- |
| Capstone Group | CAP Group | curriculum, academic year, advisor, co-advisor |
| ↳ Capstone Group Member | CAP Group Table | student |
| Capstone Evaluation | CAP Eval | curriculum, academic year, capstone course, CLO, evaluator, grading scale |
| ↳ Capstone Evaluation List | CAP Eval List | group |
| ↳ Capstone Evaluation Score | CAP Eval Score | recipient (student or group), score |
| Capstone Complexity Review | CAP Eval Complex | curriculum, academic year, group (one project), project title, reviewer, reviewer role (advisor / committee), criteria met (computed), this reviewer's result (computed) |
| ↳ Capstone Complexity Review Item | new | criterion, meets (yes / no), justification, TK references (TK3, TK4, TK6, TK8 for criterion 1) |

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
| TABEE Assessment Policy | One per curriculum + academic year; direct + indirect weights = 100%; pass level 0–4; pass rate 0–100% |
| TABEE Survey Response | Instrument runs in system; invitation token unused and not expired; one response per respondent per instrument and year; every answer within the instrument's scale |
| Capstone Complexity Review | One per group + reviewer, once per academic year; reviewer is the group's advisor or a committee member; one item per active criterion; justification required when an item is met. Combined result per project: a criterion is met when more than half of its reviewers mark it met; complex when every mandatory criterion is met and the total reaches the policy minimum (4) |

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
5. **Surveys:** the graduate survey runs in the system: graduates get a one-time link by email and answer a TABEE Survey Response, and
   submitting the Indirect Assessment (source In-system) averages the answers per question. External
   surveys are entered by hand (source Manual). Both are on the instrument's own scale; reports convert
   them to 0–4.

Student progress comes from Score Collection rows: student × course × CLO × year, linked to PIs through
the portfolio's mapping.

## Reports and settings

Calculation methods live in report code, not in stored data, so a method can be added or changed
without re-entering anything. The analysis report shows every method; the executive report shows only
the default set in the year's Assessment Policy.

| Report | Filters | Shows |
| --- | --- | --- |
| CLO Results | curriculum, academic year, course | Per CLO: average level, % at level 2 or above, failed flag (below the year's pass rate), source |
| PI Analysis | curriculum, academic year, **method**, direct / indirect / overall | Per PI: value under the chosen method, contributing CLOs and courses, failed CLO count, mapping change from the previous year |
| PI Executive Summary | curriculum, academic year | Per PI: default-method value, deficient flag, trend over past years |
| Mapping Change | curriculum, academic year | Per course portfolio: CLO–PI pairs added, removed and kept versus last year, stability % |
| Student Progress | curriculum, student | Per student: CLO levels by course and year, rolled up by PI (Score Collection data only) |
| Complex Problem Check (print format) | curriculum, academic year | For inspectors, in the TABEE form layout: criteria 1–7 as rows, one column per project, ✓ where the combined result is met, then criteria met, reviewer count and result per project; a detail page lists each reviewer's marks and justifications |

### Initial PI methods (direct)

- **Pooled:** all student results from all mapped CLOs combined; larger classes weigh more. Manual rows
  add their counts.
- **Average of CLOs:** each mapped CLO counts equally.
- **Weakest CLO:** the lowest mapped CLO result.

Each method gives both an average level and a % at or above the pass level. The failed flag applies to
direct assessment only.

### Assessment policy per year

Settings live in a **TABEE Assessment Policy** per curriculum and academic year, like the CLO–PI mapping,
so a year can try new values without changing past results. A new year starts as a copy of the previous
year's policy. Reports read the policy of the year they show and stop with a message when none exists.

| Setting | Initial value |
| --- | --- |
| Pass level | 2 |
| Pass rate | 70% |
| Default PI method | Pooled |
| Direct / indirect weight | 70% / 30% |
| Survey conversion | Linear to 0–4 |
| Minimum complexity criteria | 4, including criterion 1 |
| Complexity aggregation | Majority: a criterion is met when more than half of the reviewers mark it met |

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

- [ ] Graduate survey questions and their PI mapping; link expiry period.
- [ ] External surveys still entered by hand: their names and scales from the Faculty of Engineering.
- [ ] Complexity aggregation: confirm majority, or use another rule (any reviewer, all reviewers, advisor
      plus committee majority).
- [ ] Master and PhD modules, after discussion with the department chair.

## Faculty forms (proposal, under discussion)

Added 2026-12-12. Not agreed yet. Goal: faculty submit through a simple web page instead of filling the
docx by hand, so staff get CLOs and CLO results with raw data directly. Example university form:
`g:/My Drive/IE - Inter Curriculum/TABEE/2026-10-01 - MKO (Inter)/S1 - 255201 - Stats/TABEE_1_255201_IEL_69_1.docx`
(not read yet: G: is not mounted in WSL; mount it with `sudo mount -t drvfs G: /mnt/g` or copy the forms
into `ie_edu/docs/forms/`).

One faculty-facing page (Vue + frappe-ui, same stack as the capstone frontend), two stages per course and
term:

1. **Before term — syllabus.** Pre-filled from last year's version of the course. Faculty enter CLOs, the
   CLO–PI mapping, rubric, and an **assessment plan** (each graded item with its full score and the CLO it
   measures), plus university-only fields (description, schedule, textbooks, grading criteria). On submit,
   staff have the CLOs at once; a button downloads the filled university `.docx`.
2. **After term — results.** A jspreadsheet grid with columns from the assessment plan:
   `Student ID | item 1 | item 2 | … | Grade`. Faculty paste from their own Excel. The server checks
   unknown IDs, scores above full score and duplicates, converts raw scores to a 0–4 level per student per
   CLO, and creates the Score Collections automatically, which fill the CLO Results. Grade distribution
   comes from the Grade column. Faculty add discussion and improvements, submit, and download the `.docx`
   report.

Proposed design choices:

- **Add semester.** Portfolios are keyed by course + curriculum + academic year + semester (file name
  `IEL_69_1` = 2569, semester 1), not academic year only.
- **Split shared and TABEE data.** University-form content goes in an Academics doctype (for example
  `Course Syllabus`, per course and term) so Master/PhD can reuse it; `TABEE Course Portfolio` links to it
  and keeps CLO, PI and results. Faculty still see one form.
- **Frappe Workflow instead of submit:** Draft → Syllabus submitted → Results submitted → Approved; only
  staff can reopen.
- **jspreadsheet CE** (MIT) for the grid; Pro is not needed. All validation runs on the server.
- **docxtpl** for Word output: the university `.docx` becomes a template with `{{ placeholders }}` and loop
  tags, so a form change means editing the template, not code. `python-docx` is already installed; docxtpl
  is a new dependency.

Questions to settle:

- [ ] Faculty login: existing Frappe users or CMU account sign-in? Faculty need a limited **Instructor**
      role that sees only their own courses (reopens the one-role decision for this audience).
- [ ] Raw score → CLO level: does each graded item measure exactly one CLO, with the level set by % of full
      score through the grading scale? Items covering two CLOs would need splitting or weights.
- [ ] Student list: accept any pasted ID and flag unknown ones, or import the official class list from the
      university registration system first?
- [ ] Word output: must it be the exact university template, or only the same content?
- [ ] Transition: keep manual entry from uploaded docx for the current term?
- [ ] Is there a separate end-of-term report form besides `TABEE_1`? Copy it into `docs/forms/` too.
