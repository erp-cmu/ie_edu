# ie_edu redesign plan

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

| Module    | Folder              | Holds                           | Name style                              |
| --------- | ------------------- | ------------------------------- | --------------------------------------- |
| Academics | `ie_edu/academics/` | Data shared by every curriculum | Plain: `Course`, `Student`              |
| TABEE     | `ie_edu/tabee/`     | Undergraduate quality tracking  | `TABEE PO`, `TABEE Course Portfolio`    |
| Capstone  | `ie_edu/capstone/`  | Capstone groups and evaluations | `Capstone Group`, `Capstone Evaluation` |

Desktop: the **IE EDU** app (renamed from IE Undergrad) has one sidebar per module (Academics, TABEE, later
Capstone), each an icon on the app's rail. The **IE Grad** desktop
icon and sidebar are removed; a future QA module gets its own icon, named after its framework. Staff use
one role, `EDU Manager`; faculty get a limited `Instructor` role (see Faculty forms).

## Doctypes and fields

Each old doctype maps to one new doctype; five are new. Child tables are prefixed with their parent's
name.

### Academics

| Doctype              | Replaces            | Key fields                                                                                      |
| -------------------- | ------------------- | ----------------------------------------------------------------------------------------------- |
| Curriculum           | EDU Curriculum      | name (EN), abbreviation, revision year (TH/EN), **degree_level** (Bachelor / Master / Doctoral) |
| Course               | EDU Course          | course number, abbreviation, name (TH/EN). No curriculum: a course serves several curricula.    |
| Student              | EDU Student         | student ID, names (TH/EN), curriculum                                                           |
| Section              | EDU Section         | section number                                                                                  |
| Section Link (child) | EDU Section Link    | section                                                                                         |
| Academic Year        | EDU Evaluation Year | year (TH/EN)                                                                                    |
| Grading Scale        | EDU Score Scaling   | name, method, min, max, thresholds 1–4                                                          |
| Assessment Tool      | EDU Assessment Tool | name                                                                                            |

### TABEE

| Doctype                                 | Replaces                  | Key fields                                                                                                                                                                                  |
| --------------------------------------- | ------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| TABEE PO                                | EDU PO                    | curriculum, number, description (TH/EN)                                                                                                                                                     |
| TABEE TK                                | EDU TK                    | curriculum, number, description (TH/EN)                                                                                                                                                     |
| TABEE PI                                | EDU PI                    | curriculum, PO, TK (optional: PI 7 and PI 10 have none), number as text (for example `3.5 (1)`), description (TH/EN)                                                                        |
| TABEE Course Portfolio (submittable)    | EDU Course CI             | course, curriculum, academic year, sections, discussion                                                                                                                                     |
| ↳ TABEE Course Portfolio CLO            | EDU Course CI CLO         | CLO number, description (TH/EN)                                                                                                                                                             |
| ↳ TABEE Course Portfolio PI Map         | EDU Course CI CLO PI Map  | CLO number, PI, CLO description (display only)                                                                                                                                              |
| ↳ TABEE Course Portfolio Rubric         | EDU Course CI Rubric      | CLO number, level 0–4 descriptions                                                                                                                                                          |
| ↳ TABEE Course Portfolio CLO Result     | EDU Course CI Eval        | CLO number, assessment tool, question, **source** (Manual / Pasted Results / Capstone), counts at levels 0–4, total, average, % at level 2 or above, discussion                                      |
| ↳ TABEE Course Portfolio Evidence       | ABET and file slots       | type (raw scores / student work / other), CLO number, file, note                                                                                                                            |
| ~~TABEE Score Collection~~ (removed)    | EDU Eval Collection       | portfolio, CLO number, grading scale, source (Excel / Capstone)                                                                                                                             |
| ~~↳ TABEE Score Collection Row~~        | EDU Eval Collection Table | student, section, raw score, score 0–4                                                                                                                                                      |
| TABEE Survey Instrument                 | new                       | name, conducted by (Faculty / Department), scale min, scale max, run in system (yes / no)                                                                                                   |
| ↳ TABEE Survey Instrument Question      | new                       | question (TH/EN), PI                                                                                                                                                                        |
| TABEE Survey Invitation                 | new                       | instrument, curriculum, academic year, graduate, email, one-time token, sent on, expires on, responded on. The emailed link opens a public survey page with no login.                       |
| TABEE Survey Response                   | new                       | instrument, curriculum, academic year, invitation, respondent (graduating student), submitted on. Used only by in-system instruments, first the Exit Survey.                                |
| ↳ TABEE Survey Response Answer          | new                       | question, score                                                                                                                                                                             |
| TABEE Indirect Assessment (submittable) | new                       | curriculum, academic year, instrument, source (Manual for external surveys / In-system, aggregated from Survey Responses), respondents, evidence file                                       |
| ↳ TABEE Indirect Assessment Item        | new                       | item text, PI, score on instrument scale, % meeting target (optional)                                                                                                                       |
| TABEE Assessment Policy                 | new                       | curriculum, academic year, pass level, pass rate, default PI method, direct weight, indirect weight, survey conversion (capstone weights and complexity settings live in the Capstone Plan) |
| TABEE Complexity Criterion              | new                       | number (1–7), description (TH/EN), mandatory (yes for criterion 1), active                                                                                                                  |

### Capstone

| Doctype                           | Replaces         | Key fields                                                                                                                                                                                                                                                                                                                                     |
| --------------------------------- | ---------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Capstone Group                    | CAP Group        | curriculum, academic year, **semester** (the run), course, **sections** (one or more, entered by staff; for example `701` or `706-707`), project title, advisor and co-advisor (links to `IE Faculty`, by `ie_code`), status (forming / advisor confirmed / withdrawn), source (manual / import / matching), complex-problem result (computed) |
| ↳ Capstone Group Member           | CAP Group Table  | student, section (one of the group's sections; the one the student registers in)                                                                                                                                                                                                                                                               |
| Capstone Evaluation               | CAP Eval         | round, evaluator role (departmental committee / external committee / advisor / student), evaluator (Dynamic Link: IE Faculty, Capstone External Evaluator or Student, by role), status (pending / submitted / cancelled); one per evaluator per round                                                                                          |
| ↳ Capstone Evaluation Entry       | CAP Eval Score   | student (empty for a group score), field (an IE-Project field or `CLO n`), value, score                                                                                                                                                                                                                                                        |
| Capstone Complexity Review        | CAP Eval Complex | curriculum, academic year, group (one project), project title, reviewer role (advisor / departmental committee / external committee), reviewer (Dynamic Link by role), criteria met (computed), this reviewer's result (computed)                                                                                                              |
| ↳ Capstone Complexity Review Item | new              | criterion, meets (yes / no), justification, TK references (TK3, TK4, TK6, TK8 for criterion 1)                                                                                                                                                                                                                                                 |

The portal page (`www/capstone`) and the APIs (`api/auth.py`, `api/eval.py`) move into the Capstone
module with updated method paths.

## Validation rules

All checks run on the server in `validate`, so they hold for forms, imports and APIs alike. Descriptions
shown beside CLO numbers are overwritten from the CLO table on every save; they are never a source of
truth.

| Doctype                        | Rule                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| ------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| TABEE PO, TK, PI               | Number unique per curriculum; curriculum is Bachelor level                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| TABEE PI                       | PO and TK (when set) belong to the same curriculum as the PI                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| TABEE Course Portfolio         | One per course + curriculum + academic year; curriculum is Bachelor level                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| TABEE Course Portfolio         | A section appears in only one portfolio per course and academic year                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| TABEE Course Portfolio         | CLO numbers unique; every CLO number in PI Map, Rubric, CLO Result and Evidence exists in the CLO table                                                                                                                                                                                                                                                                                                                                                                                                     |
| TABEE Course Portfolio         | Every mapped PI belongs to the portfolio's curriculum; no duplicate CLO–PI pair                                                                                                                                                                                                                                                                                                                                                                                                                             |
| TABEE Course Portfolio         | On submit: every CLO has a PI mapping and a result                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| CLO Result (Manual)            | Counts are 0 or more; total = sum of counts                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| CLO Result (Pasted / Capstone) | Counts set on every save from the pasted results, or by capstone scoring                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| TABEE Indirect Assessment Item | PI belongs to the same curriculum; score within the instrument's scale                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| Capstone Evaluation            | Each value fits its cell: Pass/Fail, a letter grade (A to F), a number within the field's range, CLO scores 0–4; only cells asked of this evaluator; submitting requires every required cell                                                                                                                                                                                                                                                                                                                |
| TABEE Assessment Policy        | One per curriculum + academic year; direct + indirect weights = 100%; pass level 0–4; pass rate 0–100%                                                                                                                                                                                                                                                                                                                                                                                                      |
| TABEE Survey Response          | Instrument runs in system; invitation token unused and not expired; one response per respondent per instrument and year; every answer within the instrument's scale                                                                                                                                                                                                                                                                                                                                         |
| Capstone Complexity Review     | One per group + reviewer, once per academic year; reviewer is the group's advisor or a departmental committee member (external committee members only when the Capstone Plan includes them); one item per active criterion; justification required when an item is met. Each review passes when criterion 1 and at least 3 of criteria 2–7 are met (at least 4 in total). The project passes when more than half of its reviews pass, fails when more than half fail, and is **undecided** on an even split |

## Scores to PI pipeline

Every direct source ends as one result per CLO in a submitted course portfolio. PI values are never
stored; reports compute them from submitted portfolios and indirect assessments.

```mermaid
flowchart LR
    paste[Faculty form paste<br/>0–4 per student per CLO] --> res[Portfolio CLO Result<br/>counts, average, % at 2+]
    cap[Capstone evaluations] -- counts --> res
    docx[Instructor docx] -- manual counts --> res
    res --> pid[PI direct<br/>with fail flag]
    survey[Surveys] --> ia[Indirect Assessment<br/>item scores, own scale]
    pid --> pio[PI overall<br/>direct + indirect]
    ia --> pio
```

1. **Faculty form:** faculty paste one row per student (levels 0–4 per CLO, total, grade) into the
   portfolio's Results table; every save sets each CLO Result's counts (source Pasted Results).
2. **Capstone:** the Capstone module combines departmental committee, external committee, advisor and
   peer scores into one score per student per CLO, and Compute Capstone CLO Scores writes the counts of
   whole levels into the CLO Results (source Capstone). The per-student scores stay in the evaluations.
3. **Instructor docx:** staff type the counts at each level into a CLO Result row with source Manual.
   These rows count toward PI values but carry no student data. Manual entry can be switched off later.
4. **PI reports** count only portfolios in Results Submitted or Approved.
5. **Surveys:** the Exit Survey (graduating students) runs in the system: students get a one-time link by email and answer a TABEE Survey Response, and
   submitting the Indirect Assessment (source In-system) averages the answers per question. External
   surveys are entered by hand (source Manual). Both are on the instrument's own scale; reports convert
   them to 0–4.

Student progress comes from the pasted Results rows of submitted portfolios: student × course × CLO ×
year, linked to PIs through the CLO table. The capstone course keeps only counts, so it is not in
student progress for now.

**Score Collection removed (2026-12-16).** It held a second copy of the per-student levels (one record
per CLO, from Excel, Capstone or the faculty form). No Excel import of earlier years is needed, the
pasted Results already hold the levels, and capstone keeps its per-student scores in the evaluations,
so the CLO Result counts are now set directly. Revisit if per-student capstone levels are needed in
reports.

## Reports and settings

Calculation methods live in report code, not in stored data, so a method can be added or changed
without re-entering anything. The analysis report shows every method; the executive report shows only
the default set in the year's Assessment Policy.

| Report                               | Filters                                                            | Shows                                                                                                                                                                                                                                                                                          |
| ------------------------------------ | ------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CLO Results                          | curriculum, academic year, course                                  | Per CLO: average level, % at level 2 or above, failed flag (below the year's pass rate), source                                                                                                                                                                                                |
| PI Analysis                          | curriculum, academic year, **method**, direct / indirect / overall | Per PI: value under the chosen method, contributing CLOs and courses, failed CLO count, mapping change from the previous year                                                                                                                                                                  |
| PI Executive Summary                 | curriculum, academic year                                          | Per PI: default-method value, deficient flag, trend over past years                                                                                                                                                                                                                            |
| Mapping Change                       | curriculum, academic year                                          | Per course portfolio: CLO–PI pairs added, removed and kept versus last year, stability %                                                                                                                                                                                                       |
| Student Progress                     | curriculum, student                                                | Per student: CLO levels by course and year, rolled up by PI (pasted results only)                                                                                                                                                                                                           |
| Complex Problem Check (print format) | curriculum, academic year                                          | For inspectors, in the TABEE form layout: criteria 1–7 as rows, one column per project, each cell the number of reviewers marking it met (for example 2/3), then reviews passed and the project result (pass / fail / undecided); a detail page lists each reviewer's marks and justifications |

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
Capstone-only settings (advisor / peer / self weights, complexity rules) are in the
Capstone Plan, not here.

| Setting                  | Initial value |
| ------------------------ | ------------- |
| Pass level               | 2             |
| Pass rate                | 70%           |
| Default PI method        | Pooled        |
| Direct / indirect weight | 70% / 30%     |
| Survey conversion        | Linear to 0–4 |

## Exit Survey

The graduate survey is called the **Exit Survey**. It is the TABEE Survey Instrument used as the first
indirect source for every PI (column "Indirect 1" in `tabee_pi_design_2026-12.xlsx`, sheet "PI V3").

- **One question per PI** (27 PIs in the current design), so each answer maps to exactly one PI.
- **Scale 0–4**, the same as direct assessment, so no conversion is needed.
- **Respondents:** graduating students of the curriculum, with email from the registrar student list.
- **Link:** sent by email, one-time, valid 14 days. Students usually answer during an on-site session so
  every student responds; the emailed link is still used.
- **Result per PI:** average score and % at 2 or above, entered into the Indirect Assessment (source
  In-system) on submit.
- **Respondents are recorded** to track who has not answered; reports show only totals per PI.
- **Wording:** each question is the PI description reworded as a self-rating ("I can …"); to be revisited.
- The **Employer Survey** ("Indirect 2", 12 PIs in the current design) is the university's and is
  being revised, so its PI mapping may change. For now staff enter, per PI, only the average response
  score as a decimal 0–4 (source Manual); no question-level data. The mapping is kept per academic year
  in the Indirect Assessment, so a revised form does not affect past years.

The PI design also lists two direct courses per PI ("Direct 1", "Direct 2"), which is the committee's
course assignment. "Project" (capstone) covers 14 of the 27 PIs.

## Build phases

Work happens on branch `redesign` of `ie_edu`, on ic2-dev. Each phase ends usable and reviewed before the
next starts. Old `EDU`/`CAP` doctypes stay until phase 7, so nothing breaks while building.

| Phase | Scope                                                                                                                                                                                                                                                                                   |
| ----- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 0     | Back up ic2-dev; export old EDU/CAP data to CSV (`ie_edu.migration.export_old`); branch. Done 2026-12-13.                                                                                                                                                                               |
| 1     | Academics: Curriculum, Course, Student (+ registrar import), Section, Academic Year, Grading Scale, Assessment Tool; `Instructor` role; `ie_custom` dependency; one-time link framework; new IE EDU sidebar and icon. Built 2026-12-13 on ic2-dev, committed.                  |
| 2     | TABEE core: PO, TK, PI (import from the PI design sheet), Assessment Policy, Course Portfolio with workflow and field ownership, validation (Score Collection was built here and removed in 6d). Built 2026-12-13 on ic2-dev, committed.                                                                         |
| 3     | TABEE reports: CLO Results, PI Analysis, PI Executive Summary, Mapping Change, Student Progress. Built 2026-12-13 on ic2-dev, committed.                                                                                                                                       |
| 4     | Indirect: Survey Instrument, Exit Survey invitations and responses, Indirect Assessment (Manual and In-system). Built 2026-12-14 on ic2-dev, committed.                                                                                                                        |
| 5     | Capstone: groups and import, advisor load, project tracks, rounds, Capstone Plan, evaluations, CLO scoring, submissions and PDF compression, Complexity Review and print format. Built 2026-12-14 on ic2-dev, committed; the complex-problem print format is a report for now. |
| 6     | Frontend (Vue + TypeScript + Tailwind + daisyUI + TanStack Query + zod + jspreadsheet; no frappe-ui): Exit Survey page, evaluator sheets, faculty syllabus and results forms; Word output with docxtpl. Steps 6a–6e below.                                               |
| 7     | Migration: import the CSVs, retire old doctypes and `edu_ie`, remove `ie_capstone_project`, verify; then repeat on ic2-prod.                                                                                                                                                            |

Phase 1 as built:

- **Curriculum** is named `<abbreviation>-<revision year EN>` (for example `BA-IEL-2023`). Each revision
  (about every 5 years) is its own record. Its **Registrar Matches** table (major, level)
  is the same on every revision; an imported student gets the latest matching revision on or before the
  year admitted (from YEAR_ADMIT, or the first two digits of the student ID: 69… = 2569). No match leaves
  the curriculum blank and is listed in the import log.
- **Curricula on ic2-dev** (revision years confirmed by the user 2026-12-25): BA-IE 2558, 2563, 2568;
  BA-IEL 2566, 2571; MA-IE 2561, 2566; MA-LES 2561, 2566; MA-IM 2565, 2569 (four years apart is
  correct); PD-IE 2555, 2560, 2565, 2570. Names are copied between revisions, still to be checked. A
  site loaded before that date is corrected with `ie_edu.migration.curriculum_years.run`.
- **Registrar Student Import:** attach the registrar xlsx, Preview (counts and problems), then Import.
  Reads only ID, names, email, major, level, group, plan and year/semester admitted. New students are
  created, existing ones updated, none deleted.
- **Student status:** Active / Inactive / Graduated / Terminated, with status date and note. Every student
  in the import becomes Active; an Active student missing from it becomes Inactive. Staff then set
  Graduated or Terminated: one by one, by bulk edit in the Student list, or by uploading a spreadsheet
  (student ID, status, status date) with Frappe's Data Import, "Update Existing Records". A student needs a Thai or an English name (some international students have only English).
  Students keep their **Program** (ภาคปกติ / ภาคพิเศษ, from GROUP); both programs share a curriculum.
  The uploaded file holds personal data (citizen ID, birthday, phone), so it is deleted as soon as the
  import finishes; the import record keeps only the counts and log.
- **Access Link:** stores a hash of the token (checked on every visit) and a copy encrypted with the site
  key (`token_encrypted`); purpose (Faculty Form / Capstone Evaluation / Exit Survey), reference
  document, stage, recipient, expiry (14 days), single use, revoked. Staff can extend or revoke from the
  form. Code: `ie_edu/academics/access.py`.
- **Showing links again (decided 2026-12-16):** with several staff sending links, a show-once list
  invited passing CSVs around (chat, public Drive). Now anyone who can open the record behind a link
  (portfolio, capstone track, survey invitation) can show its working links again: **View → Faculty
  Links / Evaluator Links**, **Show Link(s)** on invitations. Each showing adds an "Link shown to …"
  comment on the Access Link. The CSV export was removed; the dialog has Copy link and Copy message (a
  ready-made Thai message). Links made before this change cannot be shown (hash only): send new ones.
  The encryption protects a database copy, not a server where the site key is also taken, so backups
  that include `site_config.json` stay private.
- **Grading Scale** keeps Threshold and Linear methods and converts a raw score to 0–4.
- **Navigation:** each module has its own sidebar, named after the module (Frappe v16 uses the sidebar
  named after a module as that module's home): **Academics** (Students, Programs, Setup) and **TABEE**
  (Course Portfolios, PI Design with the PI Map report, Setup). The app's dock puts them on the rail
  as icons: Academics, TABEE, then "IE Undergrad (old)" until phase 7; Capstone joins in phase 5. The
  apps screen tile opens the TABEE Course Portfolio list. The combined "IE EDU" sidebar of phase 1 was
  removed: its dock row had been dropped on import, so the app opened on IE Undergrad. This site shows
  apps, not the desktop icon grid, so the IE EDU desktop icon file only applies on grid-mode sites. The
  IE Grad icon, sidebar and dock entry are removed.
- **Starter views for staff feedback** (to be tuned after staff review). Shared filtered sidebar links,
  and the same filters as standard list layouts in each list's layout menu:
  - Academics: Inactive Students (status Inactive, newest status date first), Without Curriculum.
  - TABEE: Syllabus to Check (Syllabus Submitted), Awaiting Approval (Results Submitted), In Draft
    (Syllabus or Results Draft).
    Layouts ship as `doctype/<doctype>/list_filter/*.json`. The doctype's title field must be the first
    column of a layout, since the list puts the tick box on it. Portfolios use a computed title
    "255448 Industrial Plant Layout and Design", so the course number leads and sorts; students use Full
    Name (TH). Staff can add their own links, rail entries and
    saved layouts on top; those are per user and not shipped. Fixed filter values only: "my portfolios"
    for staff would need a field naming the staff member responsible.

Phase 2 as built:

- **TABEE PO / TK / PI** per curriculum (bachelor only), named for example `BA-IEL-2023-PI 3.5 (1)`. PI
  numbers are text; TK is optional. `ie_edu.migration.import_pi_design` loads a PI design workbook (PO,
  TK, PI V3 and a course sheet) and is safe to rerun. On ic2-dev it loaded the IEL design into
  BA-IEL-2023: 11 POs, 9 TKs, 27 PIs, and 2 courses missing from the old list (255328, 255400).
- **TABEE PI Assignment** (curriculum + academic year): the committee's course–PI pairs, from the
  workbook's "Direct 1" and "Direct 2" columns (54 pairs for BA-IEL-2023, 2569). "Create Portfolios"
  asks for the semester and the courses offered, and creates one portfolio per course with one CLO slot
  per assigned PI. The PI Map and Additional CLO tables of the earlier design are dropped: each CLO row
  holds its PI, or none.
  The assignment also has an **Indirect Measures per PI** table (Exit Survey, Employer Survey ticks),
  imported from the workbook's Indirect columns (27 PIs with Exit Survey, 12 with Employer Survey).
- **TABEE PI Map** report (curriculum + year), opened from the assignment's View menu, for checking the
  design against the committee's worksheet. "PI Map" view: one row per PI like sheet PI V3 (PO and TK
  shown once per group, Direct 1..n in course-number order since order does not matter, Indirect 1-2,
  and a Check column: no direct course, no indirect measure). "Course-PI Matrix" view: courses × PIs
  with ticks, PIs per course, and rows for courses per PI, Exit Survey and Employer Survey. No
  comparison with the Excel file.
- **TABEE Assessment Policy** (curriculum + academic year): pass level, pass rate, default PI method,
  direct/indirect weights (must total 100%), survey conversion. "Copy to Another Year" starts the next
  year from it. Built with capstone advisor/peer weights and complexity settings too; these move to the
  Capstone Plan in phase 5 (they hold only default values). BA-IEL-2023-2569 exists with the
  initial values.
- **TABEE Course Portfolio** (course + curriculum + academic year + semester) with lecturers (one
  coordinator), sections, CLOs, assessment plan, rubric, CLO results and evidence. It serves every course
  and curriculum, bachelor, master and doctoral, so faculty get the forms and Word files even when a
  course is not in TABEE. **One CLO table:** rows with a PI come from the committee (faculty word them
  but cannot renumber or remove them); faculty add their own CLOs without a PI, which get rubric and
  results but never count toward PI values. Staff create portfolios from the PI Assignment or, for any
  courses, with "Create Portfolios" in the portfolio list; assigned courses get their PI slots either
  way. Master and doctoral curricula have no Assessment Policy and use pass level 2 and 70%.
  The name stays **TABEE Course Portfolio**: graduate courses may use it because it is the more detailed
  form, but graduate programs currently use their own, less strict forms (มคอ.3 OBE and มคอ.5-6,
  examples in `docs/_no_commit/graduate/`). A graduate portfolio of their own comes later, once the
  graduate director decides.
  Status: Syllabus Draft → Syllabus Submitted → Results Draft → Results Submitted → Approved. Only the
  coordinator or staff submit a stage; only staff open results, approve and reopen. Committee fields
  (course, curriculum, year, semester, lecturers, sections, CLO numbers and PIs, result counts) are
  read-only for instructors (permission level 1). Instructors save only in a draft stage; once the
  syllabus is submitted its CLOs, assessment plan and rubric stay fixed. Instructors see only portfolios
  where they are a lecturer (lecturer → IE Faculty → Employee → User).
- ~~TABEE Score Collection~~ (removed 2026-12-16; see "Scores to PI pipeline").
- The university-form content (schedule, references, grading floors) comes with the faculty forms in
  phase 6.
- Plant is two separate courses: 255448 in BA-IEL-2023 and 255328 in BA-IEL-2028 (opens 2571; its
  revision work started in 2569). The
  importer takes `course_aliases` for such cases; BA-IEL-2023 was loaded with `{"Plant": "255448"}`.

Phase 3 as built (TABEE sidebar → Reports; staff roles only):

- Calculations live in `ie_edu/tabee/analysis.py`; nothing is stored. PI values use portfolios whose
  results are **Results Submitted or Approved**, and each year is judged by its own Assessment Policy
  (reports stop with a message when the policy is missing).
- **TABEE CLO Results** (curriculum, year, optional course and semester): every portfolio CLO with
  counts L0–L4, students, average, % at pass level, Meets / Below pass rate / No result, discussion.
  All statuses by default; "Submitted results only" narrows it.
- **TABEE PI Analysis** (curriculum, year, method or "All methods"; blank = the year's default): per PI
  the average, % at pass level and Failed / Meets per method, CLO count, failed CLOs, student results,
  courses, and course changes versus the previous year. Indirect and Overall columns are empty until
  phase 4.
- **TABEE PI Executive Summary** (curriculum, year, years in trend, default 4): per PI the default-method
  value, Deficient / Meets, and % at pass level for each year in the trend; bar chart against the pass
  rate line.
- **TABEE Mapping Change** (curriculum, year, source Portfolios or PI Assignment): per course the PIs last
  year and this year, added, removed, kept and stability % (kept ÷ all pairs in either year).
- **TABEE Student Progress** (curriculum, optional student and year): with a student, every CLO level by
  year and course with its PI; without, one row per student and one column per PI (average whole
  level) plus the number of PIs below the pass level. Pasted results of submitted portfolios only.
- **Exam / Assignment and Question No. on each CLO Result** (as in TABEE_2): the specific question(s)
  or task that measure the CLO, not the whole exam, plus "How Levels 0-4 Were Set". Moved here from
  the CLO rows of the syllabus. Opening results creates one result row per CLO; faculty fill these
  fields in Results Draft (staff still own the counts). Submitting results requires both for every
  CLO. **Plan and results must agree:** a CLO result may only name an exam or assignment that the
  assessment plan lists for that CLO. The form's picker offers only those; saving a mismatch warns;
  submitting results refuses it.
- **Sections and rubric belong to results** (they are in TABEE_2, not TABEE_1). Sections are not known
  when the syllabus is written and change in the first week, so the portfolio header has no sections:
  the Results tab's Sections table is rebuilt from the section column of the pasted results (source
  Pasted Results) or by capstone scoring (source Capstone), and staff add Manual rows for results
  entered as counts. The rubric moved to the Results tab: faculty may revise it until results are
  submitted, and Submit Results (not Submit Syllabus) requires levels 0-4 for every CLO.
- **Completeness: scores and evidence.** TABEE needs, per CLO with a PI, student work samples: 2 high,
  2 mid, 2 low. Files vary (one PDF for all six, or several; one problem may answer two CLOs) and older
  faculty hand in paper, so evidence is **checked by staff, not counted**:
  - Evidence rows (files) take "CLOs Covered" as a list (`1, 2`) and a note (pages per level).
  - An **Evidence Checklist** on the Results tab has one row per CLO with a PI (created once the
    syllabus is submitted): High (2), Mid (2), Low (2) ticks, Received As (File / Paper), note, and
    who ticked and when (stamped automatically). Staff only. A tick means the samples were seen;
    paper counts, and scanning can follow later. CLOs without a PI need no evidence.
  - The portfolio shows **Scores** (CLOs with results / all CLOs), **Evidence** (PI CLOs fully ticked /
    PI CLOs) and **Complete** (both). **Approve requires Complete.**
  - **TABEE Portfolio Completeness** report (curriculum, year, semester, status, incomplete only by
    default): course, status, coordinator, scores, evidence, what is missing (for example "CLO 2: low
    samples") and paper evidence with no file yet. Plus an "Incomplete" sidebar link and list layout.
- **CLOs are locked for everyone once the syllabus is submitted**, staff included; the CLO table is
  read-only and only Reopen Syllabus unlocks it. The assessment plan is likewise read-only for
  everyone outside Syllabus Draft and Results Draft, and the lecturers are read-only once the portfolio
  is Approved (Reopen to change them). Until then staff may add, remove or swap lecturers, but once the syllabus
  is submitted the portfolio must always keep exactly one coordinator. Staff can still edit their own fields (lecturers, PI
  Assignment link; linking one that would add CLOs asks for Reopen Syllabus first). Faculty see no Save
  button outside the two draft stages.
- **Reopen Syllabus instead of cancel-amend.** Cancel-amend would rename the portfolio. Staff can instead reopen the syllabus from Syllabus Submitted or
  Results Draft; everything entered is kept (results, rubric), CLOs become
  editable, and the syllabus is submitted again. Each Submit Syllabus adds a row to "Submitted
  Syllabus Versions" (version, when, who, CLOs with PIs, plan), so inspectors and the Word output can
  show what changed. Faculty cannot reopen.
- **PI Assignment link on the portfolio is the switch for the CLO-PI check.** Staff can set or clear it
  (faculty cannot); the picker offers only the assignment of the portfolio's curriculum and year. A new
  portfolio, made by "Create Portfolios" or by New, is linked automatically when its course is in that
  year's assignment. Whenever an assignment is linked, a CLO slot is added for each assigned PI that
  has no CLO; existing CLOs are never removed or changed (faculty may have written them), so staff tidy
  them by hand. With an assignment linked: a CLO PI not assigned to the course, an assigned PI with no
  CLO, or a course missing from the assignment gives a warning on save and blocks Submit Syllabus and
  Submit Results. No override: to use a different mapping, clear the link (the change is recorded in
  the portfolio's history). Without a link nothing is checked. Results Submitted and Approved
  portfolios are not re-checked when the assignment changes later.
- **Plan changes during the semester:** faculty may edit the assessment plan until results are
  submitted (CLO wording and rubric stay fixed once the syllabus is submitted). Submitting the syllabus
  keeps a copy of the plan, shown as "Plan at Syllabus Submission" next to a "Reason for Changing the
  Plan" box; if the plan differs from the copy, results cannot be submitted without a reason (no
  separate "changed" flag is stored). Every CLO must still be in the plan and the plan must total 100%. The Word
  output (phase 6) should print the final plan with the reason.
  Submitting the syllabus now requires every CLO to appear in the assessment plan. The CLO Results
  report shows both columns.
- Fix: students from another curriculum are left out of the CLO counts built from pasted levels (they
  stay in the pasted rows, flagged), as decided under Faculty forms.

Phase 4 as built (TABEE sidebar → Indirect; staff roles only, Instructor can read instruments):

- **TABEE Survey Instrument** (named `<curriculum>-<measure>`, measure Exit Survey or Employer Survey,
  matching the PI Assignment's indirect ticks): scale min/max, conducted by, run in system (Exit Survey
  only), title and introduction for the survey page, one question per PI (no PI twice; PI must be in the
  curriculum). **Fill Questions from PI Assignment** adds a question for each ticked PI, starting from
  the PI description (to be reworded as "I can ..."). BA-IEL-2023 has both instruments: Exit Survey with
  27 questions (0–4, in system) and Employer Survey (0–4, manual).
- **TABEE Survey Invitation** (one per instrument + year + student, status Not Sent / Sent / Responded).
  **Invite Students** on the instrument invites the curriculum's active students admitted in a chosen
  year (default academic year − 3); unwanted invitations are deleted by hand.
  **Send Links** (list bulk action or form button) creates a one-time link per invitation (Access Link,
  purpose Exit Survey, single use, 14 days by default), revokes the invitation's earlier links, emails it
  when the student has an email, and shows the links to copy (shown again later with Show Links).
  Without an outgoing email account (ic2-dev today) links are still created and a message says no email
  was sent. No student has an email address yet: the registrar file had none.
- **Guest API** for the survey page (page itself in phase 6): `ie_edu.tabee.survey.get_survey(token)`
  and `submit_survey(token, scores)` (POST; scores keyed by question number; every question required;
  rate-limited). A used link answers "already answered"; an expired or revoked one says so.
- **TABEE Survey Response**: written by the survey page, or typed in by staff from a paper form
  (**Load Questions**). One per student per instrument and year; scores within the scale. Saving it marks
  the invitation Responded and closes its links; deleting it reopens the invitation.
- **TABEE Indirect Assessment** (submittable, one per instrument + year): **In-system** fills one item per
  PI from the responses (average on the instrument's scale, % of answers at or above the year's pass level
  after conversion to 0–4, number of answers; respondents and invited) and refreshes on submit;
  **Manual** gets one row per ticked PI (**Add PIs from PI Assignment**) and staff type the average
  score; % is not entered. Scores are checked against the scale on submit.
- **Reports:** indirect value per PI = mean over the year's submitted Indirect Assessments of the score
  converted linearly to 0–4; % at pass level only from in-system surveys. PI Analysis shows Indirect
  Average, Indirect % and Indirect Measures; PI Executive Summary shows Indirect Avg. Both show an
  **Overall Average** = direct weight × direct average + indirect weight × indirect average (70/30),
  or whichever exists alone. **Pass/fail is judged on the direct % only** (decided 2026-12-14); the
  indirect and overall averages are for information.

Phase 5 as built (Capstone sidebar and dock icon; staff roles only). Evaluator and student sheets are
phase 6; their server side is ready.

- **Setup:** Capstone Year Setting per academic year (advisor soft limit 3, group size 2–6); TABEE
  Complexity Criterion with the 7 TABEE characteristics from the Capstone Design regulation (criterion 1
  mandatory); Capstone External Evaluator.
- **Capstone Plan** as designed. A new plan starts with the initial IE-Project fields (committee:
  Result pass/fail, Grade, Report 0–5, Comment; advisor: Grade per student; external: Comment) and
  Report and Slides submissions. **Fill Course Portfolio** copies the CLOs and sets the plan to Capstone
  Tools 100%. **Copy to Another Year**. CP-BA-IEL-2023-2569 is loaded from TABEE_1_255491: 13 CLOs with
  PIs and 22 CLO × round rows ("ที่ปรึกษา และ กรรมการ" = advisor + committee; "ที่ปรึกษา และ สมาชิก" =
  advisor + peer + self). PI 11.8 (2) is assigned to 255491 but no CLO carries it. No CLO is ticked for the
  external committee yet.
- **The TABEE Assessment Policy** no longer has the capstone weights and complexity fields (columns
  dropped).
- **Capstone Group** (one run: curriculum, year, semester): sections from the shared Section list,
  shown as `701` or `706-707`; checks as planned. **Import Groups** on the group list: paste from Excel,
  preview (errors, warnings including advisors over the soft limit), then import; a group whose sections
  match an existing group of the run updates it. **Advisor Load** report (groups, students, co-advised,
  soft limit).
- **Capstone Project Track** (replaced the Exam Session, 2026-12-14): 3–4 projects with similar topics
  and their committee, for the whole run. Committee rows (departmental faculty or external evaluator)
  say which rounds they cover (All Rounds or one round, for example the external committee at Final).
  Each committee row is Role + Member: a Dynamic Link whose DocType (IE Faculty or Capstone External
  Evaluator) follows the role; Capstone Evaluation (Evaluator) and Complexity Review (Reviewer) use the
  same pattern (decided 2026-12-14).
  Option **Advisors of other projects also serve as departmental committee** adds the advisor pool (the
  distinct advisors and co-advisors of the track's projects) to every other project's committee; an
  advisor can also simply be typed into the committee list. Nobody is committee for a project they
  advise or co-advise. **Create Rounds** (choose the round) makes a round for each project without one;
  re-rounds come from the failed round and keep its track. **Send Evaluator Links** (choose the round):
  one link per evaluator with pending evaluations in the track, covering all their evaluations of the run
  and round type. **Sending (decided 2026-12-16):** faculty rarely answer
  these emails and staff remind them by private LINE message, so both Send Evaluator Links and Send
  Survey Links ask *How to send*: **Show links to copy** (default, no email) or Email and show links.
  The links dialog lists code, name, role per group, groups and expiry, with a Copy link button per
  row and a Copy message button (a ready-made Thai message). View → Evaluator Links shows them again.
- **Capstone Round:** copies members from the group, committee from the track and its part of the
  plan (CLO rows, IE-Project fields, required submissions); creates the evaluations (one per evaluator:
  each committee member, the advisor and the co-advisor, each student when peer/self CLOs are assessed) and, in the plan's
  complexity round, one Complexity Review per group and reviewer (once a year). Actions: **Record
  Decision** (shows each committee member's pass/fail and the majority), **Clear Decision**, **Create
  Re-round** (same group and track, after a confirmation), **Update Evaluations** (adds missing ones and
  brings pending ones in step with the round).
- **Member changes and rounds** (decided 2026-12-14): a round's members are fixed when it is created.
  While a group has an open round, its members and sections cannot change (group form and import);
  the message asks to cancel or finish the round first. **Cancel Round** (open rounds, reason required)
  cancels all its evaluations and complexity reviews, submitted ones included (kept as a record; nothing
  of it counts). Then staff change the members and **Restart
  Round** (or Create Rounds on the track) makes the next attempt, for example Proposal-2, with
  "Replaces" pointing at the cancelled round; re-rounds and restarts share the attempt count. Everyone
  evaluates the restarted round again. A student removed from their group and active in no other group
  of the run has left the course: neither scored nor pending. Group size: more than the maximum is an
  error, fewer than the minimum a warning.
- **Group members:** while the group is **Forming** the member table is edited freely. Once it is
  **Advisor Confirmed** (or Withdrawn) rows cannot be added or deleted by hand: **Add Member** (student,
  section, date, reason → Added On, Reason Added) and **Remove Member** (date, reason → kept as Removed)
  record every change on the row; a removed student added again is made active on their row. The import
  does the same for a confirmed group ("Added by import", "Not in the latest import"). A member's
  section can still be corrected.
- **Capstone Evaluation:** its Scores table is prefilled with one row per cell (student, field, CLO,
  empty value) from the round (see `rounds.expected_cells`) and kept in step while pending; values are checked
  per cell type; **Submit Evaluation** requires every required cell; staff can **Reopen** while the round
  is open. Guest API for the sheet: `ie_edu.capstone.sheet.get_sheet(token)`, `save_sheet(token,
evaluation, values, submit)`, `download_submission(token, submission)`.
- **CLO scores:** `ie_edu.capstone.scoring` as planned. A student who was removed in their latest round
  has left the course: neither scored nor pending. On the 255491 portfolio (Results Draft), **Compute
  Capstone CLO Scores** writes the counts of whole levels into each CLO result (source Capstone; Score
  Collection removed 2026-12-16) and sets it to Capstone Tools / "See detailed assessment table". Submit Results is refused while any student is pending.
- **Complexity Review:** one item per active criterion; justification required when met; the review
  passes with every mandatory criterion and at least the plan's minimum; the group's result is the
  majority of submitted reviews. **Complex Problem Check** report: criteria × projects, each cell met /
  reviews, then reviews passed and the project result.
- **Submissions:** first built as a Capstone Submission doctype with its own compression fields;
  replaced on 2026-12-16 by a Submissions table on the round and site-wide compression in `ie_custom`
  (see Submissions below). `max_file_size` is 100 MB on ic2-dev; Ghostscript is installed on ic2-dev
  (check ic2-prod).

Shared pieces (sidebar, `Instructor` role, one-time links) live in the Academics module; `edu_ie` is not
renamed, only deleted in phase 7.

Phase 6 plan (agreed 2026-12-15, steps in order; each step usable and tested before the next):

| Step | What                                                                                                                                                                                                                                                                                                                                                            | Server side                                                        |
| ---- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------ |
| 6a   | **Frontend shell** in `ie_edu/frontend`, built into the app's assets and served at `/edu/…` (the routes the access links already use) by one www page and a route rule. Thai/English labels.                                                                                                                                                                    | none                                                               |
| 6b   | **Exit Survey page** `/edu/survey/<token>`: one question per row, choice on the instrument's scale, every question required, submit once.                                                                                                                                                                                                                       | ready (`tabee/survey.py`)                                          |
| 6c   | **Evaluator sheets** `/edu/capstone/<token>`: one jspreadsheet grid per round with the columns in "Evaluator sheets" below; save draft, submit, open submissions (PDF); validation errors shown on the cells.                                                                                                                                                   | ready (`capstone/sheet.py`)                                        |
| 6d   | **Faculty forms** `/edu/faculty/<token>`: syllabus (CLOs, assessment plan, textbooks and references, weekly schedule, grade floors) and results (paste student ID, section, total, CLO levels; the system builds the CLO counts, grade distribution per section and statistics); only the course coordinator confirms; logged-in faculty use the same pages. | to build, with new portfolio fields; short design for review first |
| 6e   | **Word output** with docxtpl: TABEE_1 (syllabus) and TABEE_2 (results) from blank copies of the university forms with Jinja tags, downloadable from the portfolio.                                                                                                                                                                                              | built 2026-12-16                                                   |

- **Stack:** Vue 3 + TypeScript, Vite, Tailwind 4 + daisyUI 5, TanStack Query (server state), vue-router,
  zod (survey answers), jspreadsheet CE (MIT) for grids. The faculty forms use plain checks in
  `lib/faculty.ts`: most of their data is in grids, incomplete forms must still save, and the server
  checks everything (vee-validate was planned, never used, and removed 2026-12-30). No frappe-ui. The old `ie_capstone_project` frontend stays untouched until phase 7.
- **API:** pages call the guest-allowed methods with the token; nothing on the page is trusted, every
  rule is checked on the server again.
- **No Frappe login:** every page opens from its link (survey, evaluator or faculty); the token is the
  key and reaches only its own records. The Frappe session cookie plays no part, so pages cannot
  expire mid-use the way a login does (links expire after 14 days unless extended). Only in 6d,
  faculty who are already logged in may open their forms without a link.
- **Session length (for desk users):** the `sid` cookie lasts System Settings → Session Expiry (idle
  timeout), renewed on every request; ic2 has `170:00` (hours). Short sessions in the old frontend most
  likely came from the Vite dev server on another port, so the dev server here proxies `/api`,
  `/assets` and `/files` to the bench and the page is opened through one address.
- **Build:** the app's root `package.json` has a `build` script, so `bench build` builds the frontend
  too (output in `ie_edu/public/frontend` and `ie_edu/www/edu.html`, both git-ignored).

6a as built (2026-12-15):

- `frontend/` (Vite 8, Vue 3.5, TypeScript 6, Tailwind 4 + daisyUI 5 `corporate` theme, TanStack Query,
  vue-router, zod). `yarn build` type-checks, writes `ie_edu/public/frontend` and copies the
  page to `ie_edu/www/edu.html`; `www/edu.py` fills a CSRF token only for logged-in users.
  `hooks.website_route_rules` sends every `/edu/...` path to that page; vue-router uses base `/edu/`.
- Routes: `/edu/` (open your link), `/edu/survey/:token`, `/edu/capstone/:token`, `/edu/faculty/:token`
  (placeholders until 6b to 6d), anything else "Page not found".
- `src/lib/api.ts`: `call(method, args, { post })` for whitelisted methods; errors become `ApiError`
  with Frappe's message (link errors add "ask the department staff for a new link"). Queries do not
  retry client errors and do not refetch on focus.
- `src/lib/i18n.ts`: Thai/English toggle in the header, remembered in the browser; pages write both
  texts inline (`t("ส่ง", "Submit")`).
- **Development:** `cd apps/ie_edu && yarn dev`, then open http://localhost:8090/edu/ (port 8080 is the
  Frappe studio dev server). `/api`, `/assets`, `/files` and `/private` are proxied to the bench
  (`BENCH_URL`, default http://localhost:8000; site from `FRAPPE_SITE`, default ic2).
- **Font:** Noto Sans Thai, bundled from `@fontsource-variable/noto-sans-thai` (no request to Google
  Fonts); `@theme { --font-sans: "Noto Sans Thai Variable", ... }` in `src/style.css` makes it the font
  of every page.
- The page carries `<meta name="referrer" content="no-referrer">`, so the link token in the address is
  never sent to other sites. History mode (not hash) was kept: clean addresses, and the access links
  already use `/edu/<purpose>/<token>`.

6b as built (2026-12-15):

- **Exit Survey page** `/edu/survey/<token>`: title, academic year and student name, the instrument's
  introduction, then one card per question (Thai or English by the toggle) with a button row on the
  instrument's scale. A bar at the bottom shows progress and Submit; unanswered questions are outlined
  and the page scrolls to the first one (zod checks every answer is a whole number on the scale);
  a confirm dialog warns that answers cannot be changed. Answers are kept in the browser until
  submitted, so a reload loses nothing. After submitting, or when the link is opened again, the page
  thanks the student.
- **Server:** `get_survey` returns `{"answered": true}` for an answered survey instead of an error;
  `submit_survey` still refuses a second submission (`AlreadyAnswered`).
- **Tested** with one real link (then deleted): 27 questions load, a partial answer and an out-of-range
  score are refused with the question number, a full answer is saved (invitation Responded), the link
  then shows the thank-you, a bad token says "This link is not valid".
- **For ic2-prod:** links use the site URL (`get_url`); set `host_name` in the site config so emailed
  links point at the public address (ic2-dev gives `http://ic2/...`).
- Checked in the browser by the user with a test link (2026-12-15); test data deleted.

6c as built (2026-12-15):

- **Evaluator sheet page** `/edu/capstone/<token>`: one link covers the person's whole round type in
  the run. The page has one section per role the person holds (an advisor of one group may sit on the
  committee of another: "As advisor", "As departmental committee", "As external committee", "Self and
  peer evaluation"), each with its own columns:
  - a **group list**: sections and project, submitted files (open as PDF through
    `download_submission`), status (cells still to fill / Submitted / Round closed) and a **Submit**
    button per group;
  - a **grid** (jspreadsheet CE): Group and Student columns frozen on the left, one column per field
    (Pass/Fail and letter grades as drop-downs, numbers and CLO levels typed, comments wrapped).
    Rows: one per group for the committee; one per student for the advisor; for a
    student, their own row ("self") first, then each groupmate. Cells not asked of the person are
    hatched and read-only; submitted groups and decided rounds are read-only. Pasting from Excel works;
    formulas are off (values are data).
  - notes under the grid: each CLO's artifact (from the plan), CLO 0 to 4 with decimals, and for the
    advisor "grade each student; copy or drag a value down to repeat it".
- **Checks on the page** mirror the server's (`rounds.check_value`): an invalid cell turns red with the
  reason as a tooltip; on Submit, empty required cells are outlined. **Save** (bottom bar, with the
  count of unsaved changes) sends only valid cells, so one bad entry does not block the rest; the
  browser warns before leaving with unsaved changes. Submit saves and submits one group after a
  confirmation; only staff can reopen.
- **Server:** `get_sheet` also returns `evaluator_id`, `evaluator_type` and the allowed letter grades
  and Pass/Fail values. Fix: a Number field with no range set (min and max both 0) is no longer limited
  to 0; ranges apply only to numbers.
- **Tested** through the API: draft save, out-of-range value refused, submit with gaps refused with
  the list, full submit, edit after submit refused, another person's evaluation refused, advisor's
  per-member grade saved.
- Frontend tooling: Prettier (`yarn format`, tabs, width 110, Tailwind class sorting).
- **After the first browser review (2026-12-15):** pages with grids use the full screen width (route
  meta `wide`; the survey stays in a narrow column). The grid has a fixed height filling the window
  (at least 400 px) and scrolls inside it, with blank read-only rows below the data so drop-down lists
  have room. The empty drop-down choice shows "—". **One tab per role** (a badge counts unsaved changes
  per tab; Save in the bottom bar saves every tab). Each group row shows its **document IDs**: group,
  round and the evaluation the values are saved into; the header shows the evaluator's ID.
- **IE-Project and TABEE apart** (2026-12-15): in each role tab the sheet shows two grids, IE-Project on
  top (pass/fail, grades, numbers, comments) and TABEE below
  (CLO levels 0 to 4, one row per student for the advisor and students, one per group for the
  committee), each with its own headers and notes. A part with no columns is not shown (a student's
  sheet has only TABEE). Values, checks, Save and Submit are shared: Submit covers both parts of the
  evaluation. Each grid is as tall as its rows plus six blank rows (room for drop-downs), at most most of
  the window.
- **Rubrics** (decided 2026-12-15): with many evaluators the rubric must exist before scoring, so it
  lives in the Capstone Plan (the portfolio workflow is unchanged).
  - **CLOs table:** the generic rubric, Level 0 to 4, each in Thai and English (`level_<n>_th/_en`).
  - **CLO Assessments table:** the same fields as an override for one CLO in one round. Blank means the
    CLO's rubric; filled in, it replaces the whole rubric (no mixing per level).
  - A level counts as filled when either language has text; the other can follow later. A **Rubric**
    column shows Complete / Partial / Missing (CLOs) and Generic / Override / Missing (assessments).
    An incomplete override is refused on save; missing rubrics only warn on the plan.
  - **Creating a round** (Create Rounds, Restart, Re-round) copies the rubric in effect into the round's
    CLO rows (`Capstone Round CLO`), so later plan edits do not change a round under way, and is
    **refused** when a CLO scored in that round has no complete rubric.
  - **Sheet:** clicking a CLO column header opens a dialog with that CLO's statement, what is assessed
    and its levels (information only). Under the TABEE grid a reference table shows every CLO of the
    grid: first column the CLO with its statement and artifact, then levels 0 to 4 (Thai or English by
    the toggle, scrolls sideways); selecting a CLO cell highlights its row. Rounds copy the CLO
    statements too (`clo_th`, `clo_en` on Capstone Round CLO), so what evaluators read is fixed per round.
  - **IE-Project guideline:** one optional text per IE-Project field (for example what each letter grade
    or Report score means), copied into rounds and shown under the IE-Project grid.
  - **Fill Portfolio** also copies the generic rubric into the portfolio's rubric (Thai and English on
    separate lines in its one text per level), only for CLOs whose portfolio rubric is still empty.
  - **Start:** the old app's rubric (EDU Course CI Rubric `255491-IEL-2023-2026`, English, CLOs 1 to 4)
    was loaded as the generic rubric of CLOs 1 to 4 in CP-BA-IEL-2023-2569 (to be reviewed against the
    new CLO wording). CLOs 5 to 13 have **mock** rubrics (every level starts with "[Mock]", Thai and
    English) so Progressive and Final rounds can be tested; replace them with real ones.
- **Look (2026-12-16):** CMU colours as a daisyUI theme `cmu`: header in Dok Rak purple #9E76B4 with
  dark text (white on it reads poorly, 3.7:1), buttons and links in a darker shade #5B3A75 (9:1),
  accents and the TABEE badge in Viridian green #286428. Bigger text for older faculty: grid 15 px,
  CLO Details table 16 px, CLO dialog 18 px with its own language toggle. A **CLO Details** heading
  sits above the reference rubric table. Document IDs are labelled (Group, Round, Evaluation).
- **Curriculum on evaluations and reviews** (2026-12-16): Capstone Evaluation (from the round) and
  Capstone Complexity Review (from the group) carry a read-only Curriculum, a list column and filter,
  so reports and spreadsheets can filter by curriculum when two undergraduate curricula run at once.
  Existing records were filled in. (Group, Round, Track and Plan already had it.)
- **Evaluators are fixed** (2026-12-15): Capstone Evaluation's round, evaluator role and evaluator, and
  Complexity Review's group, round, reviewer role and reviewer, are read-only and the server refuses
  changes after creation. To change who evaluates, change the round's committee (or the group's
  advisors) and use Update Evaluations. The evaluator/reviewer name is refreshed on every save.
- **How a link finds its evaluations:** an Access Link (purpose Capstone Evaluation) names a person
  (IE Faculty, External Evaluator or Student) and a stage (`<year>/<semester> <round type>`); only the
  token's SHA-256 hash is stored. Each request lists the evaluations that match the person and stage at
  that moment, so evaluations added later appear without a new link.
- **State pattern:** no Pinia. Server data lives in TanStack Query; page state (values, unsaved
  changes, checks, save and submit) lives in a composable per page (`useEvaluatorSheet(token)`), and
  components only display. A composable can become a Pinia store later if a page needs it.

**6d full run through the API (2026-12-16):** on a new portfolio `255230-BA-IEL-2023-2569-1`
(lecturers AS coordinator, ST), every page call through the guest API with the links:
- Syllabus: a non-coordinator saves CLO wording for the 3 PI CLOs, adds an own CLO 4, the plan (two tools,
  40 + 60 %), venues, references, grading policy and a schedule with "2-3" weeks; their Submit is refused;
  the coordinator submits (version 1 snapshot kept); the link is then read-only.
- Staff Open Results and send results links. Results: floors A ≥ 80 … D ≥ 50, 10 IE students (one W) and
  one non-IE ID, levels for CLOs 1 to 3, typed counts for CLO 4 (source Manual). Grades, CLO counts,
  averages, % at 2+, section average grades and statistics match a hand check; Submit is refused until
  CLOs below the pass rate have a discussion, then goes through. Approve is refused until the evidence
  samples are ticked, then Approved; the links stay read-only.
- Fix: a non-IE or other-curriculum student with a grade and no CLO levels no longer warns (they never
  count in CLOs).
- The approved portfolio is kept as filled test data for 6e. A fresh `255251-BA-IEL-2023-2569-1`
  (Syllabus Draft, links sent) is ready for the browser check.

6e as built (2026-12-16):

- **Templates** `ie_edu/tabee/word_templates/tabee_1.docx` and `tabee_2.docx`, made from the cleaned
  IOM 2569/1 forms (`docs/_no_commit/tabee_forms/S1 - 255230 - IOM/*autofix*`) with docxtpl tags. The
  sample content, the old course-objectives box, the empty venue row, the appendix hint and the "s" typo
  before Section 3 were removed. Edit them in Word; keep each `{{ }}` / `{% %}` tag in one piece.
- **Tables follow the data:** row loops for CLOs, schedule, plan, rubric, CLO results, sections and
  floors; column loops for the POs of the curriculum (CLO → PO mapping, ✓ from each CLO's PI) and for the
  grades used (A to F and W, I and V only when used; S/U and P courses get their own columns).
- **Filled from:** Course (code, name EN, credits with hours, type, teaching method, grading type,
  prerequisite or "ไม่มี (None)", description TH and EN), Curriculum name, lecturers numbered with rank and
  suffix ("Professor Apichat Sopadang, Ph.D."), coordinator, the portfolio's syllabus and results fields,
  PI and PO descriptions (TH), the year's pass level and pass rate (in the column header and the
  discussion rule). CLO and rubric text show TH then EN. Averages, percentages and statistics with two
  decimals; floors as "≥ 80", "75 – น้อยกว่า 80", …, "น้อยกว่า 50". A CLO with no discussion prints "-".
- **Code:** `academics/word.py` (render with autoescape, multi-line text, number formats, faculty title,
  send as download), `tabee/word.py` (contexts, file name `TABEE_<1|2>_<course>_<curriculum>_<year>_<sem>.docx`).
- **Download:** desk portfolio → Download Word → TABEE_1 / TABEE_2 (saves first; anyone who can read the
  portfolio); faculty page header → Download Word (saves unsaved changes first): the syllabus link gives
  TABEE_1, the results link both.
- **Tested:** both forms for the approved 255230 portfolio (values match the page), the empty 255251
  portfolio (no tag left), text with `<`, `&` and quotes, an S/U distribution; over HTTP: results link
  gives TABEE_2, syllabus link refuses it, bad token refused, guest cannot use the desk method.
- **Thai and house format** (2026-12-16): every generated file goes through `academics/docx_fix`, a
  copy of the department's `docx_corrector` tool (`docs/_no_commit/docx_corrector`, made to read and
  write bytes): Unicode ☐ ☑ ✓ ● become Word's Wingdings symbols, Thai runs are complex script with
  lang th-TH, every font TH SarabunPSK, embedded fonts and Google Docs "off" properties are dropped.
  Justified paragraphs become **left-aligned**, not Thai Distributed as in the tool: Word stretches a
  Thai Distributed line that ends in a line break across the whole width, and generated text has such
  breaks (a CLO's Thai line, then its English line).
- **No text below 13 pt** (2026-12-16): a step added to `docx_fix` (`MinFontSizeFixer`, `MIN_FONT_PT`)
  raises every size below 13 pt (sz and szCs, body, headers, footers, styles, numbering, document
  default) to 13 pt. Applied once to both templates too (TABEE_2's 10 and 11 pt table text, small style
  sizes), so they show the right sizes in Word; the step stays in the pipeline as a guard. The folder keeps the tool's own style (excluded from
  ruff) so it can be compared with the original.
- **Layout checked against the original** by rendering both with LibreOffice (`soffice --convert-to
  pdf`, `pdftoppm`; Thai font Laksaman from `fonts-thai-tlwg`, metric-compatible with TH SarabunPSK).
  Fixed after the first look: check boxes and PO marks as symbols; lecturers, venues, references,
  description, grading policy and course discussion one paragraph per line (the form's numbering
  "1)", "2)" applies); table rows never split across pages, header rows repeat, a heading stays with
  its table, small tables (statistics, floors) stay on one page.
- **Course data on ic2-dev is thin** (credits 0, no type, teaching method or description), so those
  parts print blank until staff fill in Course.
- **For ic2-prod:** `docxtpl` is in `pyproject.toml`; run `bench setup requirements` (or
  `./env/bin/pip install docxtpl`) before deploying.

**Next (where work stopped, 2026-12-16):** phase 6 is done; phase 7 is done on ic2-dev (see "Done on
ic2-dev" under Migration steps). Left: the user's check of the imported capstone data on ic2-dev
(groups 701, 703, 706, track PT-2569-1-150, evaluations), then staff testing on ic2-stage (see
"Staging (ic2-stage)"; `reference_data` is built), then ic2-prod by the runbook.
Earlier, all test data on ic2-dev was deleted on 2026-12-16 (every capstone group, track,
round, evaluation and complexity review, all portfolios, all access links, test sections 791-793 and
the test PDF; the Capstone Plan was kept), after a backup
(`sites/ic2/private/backups/20261216_145404-ic2-*`). Make new test records for the next checks.
- **Missing portfolio content for the university forms** (added in 6d): textbooks and references,
  weekly schedule (week, topic, lecture and practice hours), grade floors, grade distribution per
  section, statistics.
- **Word templates:** blank copies of the university forms are kept in the repo; the filled copies in
  `docs/_no_commit` stay out of git. `docxtpl` is added to the app's dependencies.

## Migration steps

The work is done and verified on ic2-dev first; ic2-prod repeats the same scripted steps. ic2-dev is a
clone of ic2-prod, so the export scripts are tested on real data.

1. **Back up** both sites (`bench backup --with-files`) before any change.
2. **Export** every EDU and CAP doctype with data to CSV, with a script that also writes the column
   mapping to the new field names. Attachments are exported as files.
3. **Build** the new modules and doctypes in `ie_edu` on a branch. Move the capstone code, portal page
   and APIs into the Capstone module and update method paths.
4. **Remove ABET leftovers** and the attachment file-moving code (they lived only in `edu_ie`, removed
   with it on 2026-12-16).
5. **Retire the old doctypes** with a patch that deletes the EDU and CAP doctypes and drops their
   tables, plus the orphan tables `tabEDU SO`, `tabEDU Course CI CSO` and `tabEDU Course CI CSO SO Map`.
6. **Retire `ie_capstone_project` safely:** its doctypes are deleted by the patch first, then the app is
   removed from the site and bench. Running `uninstall-app` while it still owns doctypes would delete
   them along with their data.
7. **Import** the CSVs in dependency order: Academics, then TABEE outcomes (PO, TK, PI), then
   portfolios (with their CLO result counts), then Capstone. Re-attach evidence files.
8. **Verify** record counts against the export, open sample portfolios and capstone evaluations, and run
   each report.
9. **Repeat on ic2-prod** in a maintenance window, after the ic2-dev run is signed off.

**Done on ic2-dev (2026-12-16):**

- Backup `sites/ic2/private/backups/20261216_163211-ic2-*` (database, public and private files).
- `ie_edu.migration.import_old_data.run` from `docs/_no_commit/export_2026-12-13`: the five old
  assessment tools (test tools merged into them); groups 701, 703, 706 of 2569/1 with members and
  advisors; project track `PT-2569-1-150` "Proposal (imported from the old system)" with US, WS, AC, NR
  as departmental committee; its Create Rounds made the three Proposal rounds, 15 evaluations and 15
  complexity reviews (the plan reviews complexity in the Proposal round). `verify` compares every old
  score with the new cells: 108 match, 8 unsubmitted zeros (WS, groups 701 and 706) left blank, no
  mismatch. Evaluations: committee 9 Submitted (US, AC, NR) and 3 Pending (WS); advisors TP and SS
  Submitted, KP Pending. KP's CLO 4 for group 701 is in TP's evaluation.
- The track's Send Links offers links only to KP (703) and WS (701, 703, 706); WS's sheet shows his 703
  scores and blank 701 and 706. The new IE-Project cells (Result, Grade, Report) are blank on every
  imported evaluation: WS and KP fill them to submit; the submitted ones never had them, so the
  round's pass/fail suggestion is empty and staff record the Proposal decisions.
- Code removed: `ie_edu/edu_ie` (EDU IE module, 18 doctypes, the ABET attachment code and its known
  issue, `docs/known-issues.md`), the IE Undergrad desktop icon file, "EDU IE" in `modules.txt`.
- Patch `ie_edu.patches.retire_old_modules` (run by `bench migrate`): deleted the EDU IE and Capstone
  Project doctypes with their tables, the orphan tables, both module records and the old IE Undergrad /
  IE Capstone icons and sidebars. ic2 shows the Apps screen (icons from `desktop_icon/` are not loaded
  in that mode); the IE EDU tile comes from `add_to_apps_screen` and is unchanged.
- `bench --site ic2 uninstall-app ie_capstone_project`. All nine reports of Academics, TABEE and
  Capstone run. The app's code is still in `apps/` (no other site uses it); `bench remove-app
  ie_capstone_project` removes it from the bench when wanted (the repo is on GitHub).

**Runbook for ic2-prod** (in this order; the patch drops the old tables, so export first):

1. `bench --site <prod> backup --with-files`.
2. Pull the new `ie_edu` code **without migrating**, then export the old data with it:
   `bench --site <prod> execute ie_edu.migration.export_old.run --kwargs "{'out_dir': '/abs/export_<date>'}"`
   (reads the old tables directly; they are there until migrate). Keep the folder out of git. Check its `summary.csv` against ic2-dev's, and look for scores entered after
   2026-12-13.
3. `pip install docxtpl` (or `bench setup requirements`), `bench --site <prod> migrate` (creates the
   new doctypes, runs the patches including `retire_old_modules`), `bench build --app ie_edu`.
4. Reference data from ic2-dev: `ie_edu.migration.reference_data.load` with the folder that
   `reference_data.export` wrote on ic2-dev (curricula, courses, students, PO/TK/PI, Assessment Policy,
   Capstone Plan with rubrics, year settings; see "Staging (ic2-stage)").
5. `ie_edu.migration.import_old_data.run` then `verify` with the new export folder.
6. `bench --site <prod> uninstall-app ie_capstone_project`; set `host_name` in the site config; check
   the reports and one evaluator link.

| Order | Data in old doctype                                                                       | Goes to                |
| ----- | ----------------------------------------------------------------------------------------- | ---------------------- |
| 1     | EDU Curriculum, Course, Student, Section, Evaluation Year, Score Scaling, Assessment Tool | Academics doctypes     |
| 2     | EDU PO, TK, PI                                                                            | TABEE PO, TK, PI       |
| 3     | EDU Course CI and child tables                                                            | TABEE Course Portfolio |
| 4     | EDU Eval Collection                                                                       | not migrated (decided 2026-12-16: the portfolio's CLO counts carry the results) |
| 5     | CAP Group, Eval, Eval Complex and child tables                                            | Capstone doctypes      |

Capstone conversion rule: an old advisor grade given to the whole group becomes each member's grade;
a member who already has their own grade keeps it.

**Decided 2026-12-16 (phase 7 start):**

- What the old data is: reference data (already replaced by phases 1 to 3: courses, PO/TK/PI from the
  design workbook, students from the registrar) and one real use, the capstone **Proposal round of
  2569/1**: groups 701, 703, 706 (17 students), 7 lecturers scoring CLOs 1 to 4 (28 evaluations, 20
  submitted, 116 scores). That round is **imported in full**: groups with members and advisors, the
  round with its committee, and each lecturer's CLO scores; submitted evaluations stay submitted, the
  others stay open to finish in the new sheets.
- Not migrated: EDU Course CI 255491 (its rubric is already the Capstone Plan's CLOs 1 to 4), EDU Student
  (the registrar list covers them), EDU PO/TK/PI (the design workbook replaced them), Eval Collection
  (empty).
- **Assessment tools:** the old five (Assignment, Final Exam, Homework, Midterm Exam, Quiz) replace the
  test tools Midterm and Exam (their uses in the test portfolios renamed).
- **ic2-dev:** backup, import, verify, then the removal patch and `uninstall-app ie_capstone_project`;
  ic2-prod after sign-off.

## Staging (ic2-stage)

`ic2-stage.iecmu.com` (site `ic2` on the staging server) is where staff test the new modules and the work is iterated
before ic2-prod. Decided 2026-12-16:

- **Separate server.** Claude writes the commands; the user runs them there. Code reaches it through
  git (`upstream/redesign`), never by copying files.
- **Starts from a fresh ic2-prod backup**, then the prod runbook is run on it step by step. Staging is
  the rehearsal of go-live: each step is timed and every surprise fixed in the runbook.
- **Throwaway.** Nothing done on staging is carried to prod. Prod gets its own runbook run and real work
  starts there. Setup worth keeping (Capstone Plan, rubrics, policies) is made on ic2-dev and
  loaded on both sites by script (below), not typed on staging.
- **Muted.** Emails are muted and the scheduler is paused. Testers copy links with "Show links to copy".
  Email is turned on only briefly, to test it with staff addresses.

### Before the first setup

1. **Code on GitHub:** the phase-7 changes are committed and pushed to `upstream/redesign` (the user
   commits).
2. **Reference data by script** (built 2026-12-16): `ie_edu.migration.reference_data`.
   - `export(out_dir)` on ic2-dev writes one JSON file per doctype and `manifest.json`.
   - `load(in_dir, dry_run=False)` on staging or prod inserts in dependency order with the same names,
     skips records that exist, and lists skipped ones that differ from the file (they are not
     changed). One transaction; `dry_run=True` reports the same and saves nothing.
   - `check(in_dir)` lists records missing on the site or different from the file.
   - The set: Curriculum, Academic Year, Course, Student, TABEE PO, TK, PI, PI Assignment, Assessment
     Policy, Complexity Criterion, Survey Instrument, Capstone Plan, Capstone Year Setting. Left out:
     test records (portfolios, access links, sections, capstone groups, tracks, rounds, evaluations,
     complexity reviews); assessment tools come from `import_old_data`.
   - Exported from ic2 to `docs/_no_commit/ref_2026-12-16` (1,285 records: 13 curricula, 2 years, 21
     courses, 1,189 students, 11 PO, 9 TK, 27 PI, and 1 to 7 of the rest). Tested on ic2 in a
     transaction that was rolled back: every reference record deleted, `load` inserted all 1,285 and
     `check` found nothing missing or different. A dry run on ic2 as it is skips all 1,285 with no
     difference. Re-export just before each staging reset and before go-live, so later setup changes
     on ic2-dev are included.
   - **EDU Managers (2026-12-28):** the folder also lists the users with the role profile IE Curriculum
     Admin (`edu_managers.json`), and `load` gives them that profile. Users are not created: check
     `no_user` and `by_hand` in the result. Add one on ic2-dev (User form, or
     `reference_data.set_managers`), then export again.
   - The folder holds student data: copy it to the server by hand (for example `scp`) and keep it out
     of git.
3. **The staging bench** has the same apps and versions as prod: frappe, erpnext, hrms,
   erpnext_thailand, ie_custom, ie_travel, ie_capstone_project (needed to restore prod's backup;
   uninstalled in the runbook) and ie_edu on branch `redesign`.

### Setup (and every full reset)

Changed 2026-12-24: the prod copy is made by the user's clone playbook (`~/ic2-clone/clone.yml`). It
backs up prod and restores the database on ic2-dev and staging, then migrates. The site is named `ic2`
on all three servers. The exact commands before and after it are in `docs/staging-setup.md`.

- **Encryption key: none needed.** Prod has no key and nothing encrypted (user passwords are hashed);
  each site makes its own when it first encrypts an access-link token. After go-live prod will have
  one; from then on dev and staging need prod's key (from the backup's `site_config_backup.json`), or
  prod's links cannot be shown there.
- **Safety:** `ie_edu.migration.staging.make_safe` runs only on a site whose own `site_config.json` has
  `"ie_environment": "staging"`, set once by hand on the staging server with `host_name` and
  `mute_emails` (site config survives a restore). It mutes email, pauses and disables the scheduler,
  empties the unsent queue, turns off email accounts and webhooks, and sets the banner.
  `staging.status` shows the state on any site. Tested on ic2 2026-12-24: refused (no flag), and with
  the flag faked its database changes ran and were rolled back. The playbook runs it at the end of the
  staging restore instead of turning the scheduler on, and checks the flag before touching staging.
- **Dev too (decided 2026-12-25):** `"ie_environment": "development"` on ic2-dev lets `make_safe` run
  there, for when prod has email: it mutes email, empties the queue and turns off email accounts
  (sending and fetching) and webhooks, but leaves the scheduler running and sets no banner (only the
  user works on dev). The playbook checks the flag before restoring dev and runs `make_safe` right
  after the migrate, before dev's scheduler is turned on. Tested on ic2 2026-12-25 for both values,
  rolled back: development wrote only `mute_emails`; staging also paused and disabled the scheduler
  and set the banner.
- **Old data:** the playbook migrates right after the restore, which drops the old tables, so staging
  and dev import the old capstone data from `export_2026-12-13` (final: nothing entered since).
  Restoring dev from prod also wipes dev's reference data, so dev reloads `ref_2026-12-28` too. Both
  folders exist only in the git-ignored `docs/_no_commit`: keep a copy with the prod backups.
- **Files:** the playbook restores the database only, so attachments do not open on staging and dev.
- **Go-live needs its own playbook**, exporting before migrating (the runbook under Migration steps).
  It is rehearsed on staging before prod: restore without migrating, then the runbook.

After each playbook run on staging: `staging.status`, `reference_data.load` (dry run, real, `check`),
`import_old_data.run` and `verify`, `uninstall-app ie_capstone_project`, smoke check (the nine reports
run; one faculty link and one evaluator link open from outside the campus network).

### Iterating

- **Fix on ic2-dev, deploy to staging:** commit and push, then on staging `git pull` in
  `apps/ie_edu`, `bench setup requirements --python` (only if dependencies changed),
  `bench --site ic2 migrate`, `bench build --app ie_edu` and `bench restart`. A one-line note in
  this file records each deploy (date and commit), so feedback can be matched to a version.
- **Feedback:** each report says the page, the record and the steps. It goes in
  `docs/staging-feedback.md`.
- **Reset** from a fresh prod backup when the data gets in the way, when a change touches the migration,
  and **once more just before go-live** as the final rehearsal.

### What staff test

| Who                   | Scenario                                                                                                                                                      |
| --------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Staff (EDU Manager)   | Curricula, courses, sections, registrar import; Assessment Policy and PI assignment; create portfolios, send faculty links, review, approve; Word downloads; reports |
| One lecturer          | Syllabus link, results link (paste from Excel), Word download, on their own computers and phones                                                              |
| Staff + lecturers     | Capstone: finish the imported 2569/1 Proposal round (WS, KP); a test term with groups, track, rounds, evaluator links, complexity reviews and decisions; submissions |
| Staff                 | Exit Survey invitations and responses; permissions (Instructor sees only their own records)                                                                    |

**Sign-off for prod:** every scenario has passed on the latest commit, the go-live playbook ran on
staging with no manual fix, and the timings give the length of the maintenance window.

### Decided 2026-12-16 (staging details)

- **Login:** staff log in with passwords on staging and prod (no OAuth); faculty use their links.
- **Feedback** goes in `docs/staging-feedback.md`: one entry per issue, with its status and the commit
  that fixed it.
- **Testers:** mostly staff, plus one lecturer. **Test period:** 2 weeks.
- **The old capstone data is final:** nothing has been entered in the old system since the 2026-12-13
  export, so the 2569/1 Proposal data imported at go-live is the same as on ic2-dev. The runbook still
  exports at go-live, and `verify` confirms it.

## Open questions

- [ ] Exit Survey anonymity: responses are confidential, not anonymous (staff managers can see each
      student's answers; instructors cannot; reports show totals only). Kept this way 2026-12-14.
      Option for later: drop the student from the response and keep only "Responded" on the invitation.
- [ ] Exit Survey wording: questions start as the PI descriptions; reword as self-ratings.
- [ ] Student email addresses: none in the registrar file. Links can be handed out on site; add emails
      (for example CMU account addresses) if emailing is wanted.
- [ ] Employer Survey: the university is revising the form, so its questions and PI mapping may change.
      Revisit the mapping when the new form is out.
- [ ] Master and PhD modules, after discussion with the department chair. Includes a graduate course
      portfolio based on the มคอ.3 OBE / มคอ.5-6 forms, if the graduate director wants one.

## Faculty forms

Design as of 2026-12-13; most points agreed, open questions at the end. Faculty fill two web forms
instead of two Word files; the system generates the university Word files and staff get CLOs and CLO results, with raw data, at once. The
example university forms are in `docs/course_portfolio/`:

- `TABEE_1_…docx`: **Course Syllabus** (แผนการสอน), before term.
- `TABEE_2_…docx`: **Course Assessment** (การประเมินผลสัมฤทธิ์ของกระบวนวิชา), after term.

### Who owns each field

The TABEE committee assigns which PIs each course must cover; faculty decide how to teach and assess
them. Every field has one owner: fields not owned by faculty show read-only in their form, and the server
rejects changes to them (Frappe `permlevel`: committee fields at level 1, writable only by `EDU Manager`).

| Data                                                                                                               | Owner           | Source / where it lives                                          |
| ------------------------------------------------------------------------------------------------------------------ | --------------- | ---------------------------------------------------------------- |
| Course code, name, credits, course type, teaching method, assessment type (A–F, S/U, P), prerequisite, description | Staff           | `Course` (Academics), filled once                                |
| Curriculum, semester, year                                                                                         | Staff           | the portfolio record                                             |
| PI assignment for the course (which PIs, one CLO slot each)                                                        | TABEE committee | portfolio, set before term (the yearly mapping)                  |
| PO list and descriptions; CLO → PO matrix (Part 4)                                                                 | System          | derived from PI → PO; never typed                                |
| Lecturers and course coordinator (who gets links, who confirms)                                                    | Staff           | portfolio lecturer table, one row marked coordinator             |
| Venues, sections                                                                                                   | Faculty         | Course Syllabus                                                  |
| Main and recommended references                                                                                    | Faculty         | Course Syllabus                                                  |
| Weekly schedule (week, topic, lecture hours, lab hours)                                                            | Faculty         | Course Syllabus child table                                      |
| CLO statements (TH/EN), exactly one CLO per assigned PI                                                            | Faculty         | portfolio CLO table; the PI is fixed by the committee            |
| Faculty's own CLOs (no PI)                                                                                         | Faculty         | portfolio CLO table, row without a PI; rubric and results, never in PI values|
| Assessment plan: tool, % of grade, CLO measured                                                                    | Faculty         | portfolio; prefilled from last year                              |
| Grading policy text                                                                                                | Faculty         | Course Syllabus                                                  |
| Rubric levels 0–4 per CLO                                                                                          | Faculty         | portfolio rubric                                                 |
| Item used per CLO (tool, question no.) and a short note on how levels 0–4 were set                                 | Faculty         | portfolio; free text, the system does not convert raw scores     |
| Student ID, section, level 0–4 per CLO, total score out of 100                                                     | Faculty paste   | results grid                                                     |
| CLO counts at 0–4, average, % at 2+, pass/fail                                                                     | System          | computed from the grid and the year's Assessment Policy          |
| Grade distribution per section, average grade, mean/SD/min/max of total                                            | System          | computed from the grid                                           |
| Grade floors (A ≥ 72, B+ ≥ 68, …)                                                                                  | Faculty         | Course Assessment; letter grade = total score against the floors |
| Discussion per CLO (required when below the pass rate); course discussion                                          | Faculty         | Course Assessment                                                |

### Workflow

1. **Committee assigns** PIs to each course for the year (copied from the previous year, then edited).
   This opens a portfolio per course offering and notifies the coordinator.
2. **Before term, faculty fill the syllabus**, prefilled from last year's version: CLO text, schedule,
   references, assessment plan, rubric, items and thresholds. Submit → staff have CLOs; download
   `TABEE_1` as Word.
3. **After term, faculty paste results** into a jspreadsheet grid:
   `Student ID | Section | CLO1 (0–4) | CLO2 (0–4) | … | Total (0–100) | Grade`. Faculty convert their own
   scores to levels 0–4; the system takes the levels as given. Grade fills from the total and the grade
   floors; faculty type W as the total or the grade (other non-letter grades as the grade). The server checks: ID format, duplicates,
   levels are whole numbers 0–4, total 0–100. Each ID is matched to the Student list (see Student list
   below).
4. Save fills CLO Results; submit checks them, with the grade distribution per section
   and statistics (mean, SD, min, max of total, excluding W). Faculty add the discussions and download
   `TABEE_2` as Word.
5. **Committee reviews** and approves, or sends back with a comment.

States: Assigned → Syllabus draft → Syllabus submitted → Results draft → Results submitted → Approved.
Only staff can reopen a submitted stage.

### Design choices

- **Semester:** portfolios are keyed by course + curriculum + academic year + semester (`IEL_69_1` =
  2569, semester 1).
- **Shared vs TABEE data** (revised 2026-12-16): university-form content (schedule, references,
  grading, results) lives on the `TABEE Course Portfolio`, using child tables and functions shared from
  Academics; no separate `Course Syllabus` doctype. See "6d design" below. Faculty see one form.
- **Frappe Workflow** for the states above, instead of a single submit.
- **jspreadsheet CE** (MIT) for the grid; all validation on the server.
- **docxtpl** for Word output from the university templates with `{{ }}` and loop tags. Generated files
  avoid copy errors seen in the example (CLO2 labelled CLO1, repeated rubric text).
- **Frontend:** one Vue app styled with Tailwind and daisyUI, not frappe-ui (its dependencies break in
  undocumented ways and its data hooks went unused). Data goes through plain HTTP calls to whitelisted
  Frappe methods, cached with TanStack Query; the spreadsheet is jspreadsheet CE.
- **Word output:** close to the university layout; small formatting changes are fine.
- **No raw-score conversion for faculty:** Grading Scale and Excel raw-score import stay only where staff
  still need them (for example Capstone).

### Faculty access by temporary link

Faculty already have Frappe accounts but rarely log in. Staff (or the workflow) send a link per portfolio
and stage. Proposal:

- Not a built-in Frappe feature. Frappe's "login with email link" logs the user into the full site, is
  requested by the user from the login page and expires in minutes; signed URLs (`get_signed_params`) only
  allow GET. So the link is our own token and leads to our own frontend, not the Frappe desk.
- **TABEE Form Link** record: portfolio, stage (syllabus / results), faculty user, token (random, stored
  hashed), expires on, revoked, last used. One link per lecturer of the portfolio.
- The link opens the faculty page (for example `/tabee-form/<token>`) with no login. Guest-allowed APIs
  check the token on every call and only reach that one portfolio and stage. Changes are recorded as that
  lecturer, with a version history of the grid.
- Every lecturer of the portfolio can edit until the **course coordinator** confirms the stage; only the
  coordinator's link shows the Confirm button. After that the page is read-only and only staff can
  reopen.
- Default expiry 14 days; staff can extend, revoke or resend. Logged-in faculty use the same page without
  a token. Expiry reminders: later.

### Student list

The registrar export (`docs/course_portfolio/studentnow.xlsx`, git-ignored, about 1,190 students) lists
every IE department student: bachelor, master and doctoral, regular and special programs.

- **Import** only what is needed: ID, Thai and English name, major, level, group (regular / special),
  plan, year admitted, email. The file also holds citizen ID, birthday, mobile and school history; these
  are not imported.
- **Curriculum** is derived from major + level + group (+ year admitted for the curriculum revision) by a
  mapping table staff maintain.
- **Re-import** each term: new students added, existing ones updated, none deleted.
- **In the grid:** an ID not in the list is marked **non-IE**. Non-IE students count in the grade
  distribution and statistics (the registrar form covers everyone) but not in CLO results. An IE student
  of another curriculum is flagged (see Mixed curricula below).

### Decisions

- Faculty write CLO wording; exactly one CLO per committee-assigned PI; a CLO never covers several PIs.
- CLOs without a PI are rows of the same CLO table (no separate table, as decided in phase 3). They
  get the same rubric, levels for every student, tool, item and discussion as CLOs with a PI, but
  never count toward PI values.
- Faculty paste levels 0–4 per CLO and a total score out of 100; the system does not convert raw scores.
  Letter grades come from the total and the faculty's grade floors.
- One paste per portfolio: shared courses usually have different instructors per curriculum.
- Faculty use a temporary link to our own frontend (not the Frappe desk); one link per lecturer.
- All lecturers of the portfolio can edit until the course coordinator confirms.
- Students come from the registrar export; IDs not in it are non-IE.
- Word output follows the university template; slight reformatting is fine.
- No link-expiry reminder for now (good later feature). Links expire after 14 days by default.
- Non-IE students count in grade distribution and statistics, not in CLO results.
- Faculty who log in use a limited `Instructor` role that sees only portfolios where they are a lecturer.
- Older faculty may keep sending Word files; staff enter those by hand (CLO Result source Manual).

### Open questions

- [ ] None open; capstone rounds continue below.

### 6d design (draft 2026-12-16, for review)

**What the example forms show** (`docs/_no_commit/tabee_forms`, 19 courses of 2569; semester 1 has
8 filled TABEE_2; the semester 2 TABEE_2 still hold the template's sample numbers; 255491 has TABEE_1
only). The layout is the same in every course; only the way faculty fill it varies.

- **Errors a system removes:** CLO averages above 4 (IOM 3.86 to 4.29), count columns shifted by a cell
  (Thermo, OR), CLO2 labelled CLO1, average grade typed as a letter (OR), % written four ways
  ("94%", "ร้อยละ 94", "90.48%", "94"), grade floors with gaps or overlaps (70-79 then ≥ 80 leaves
  79.5; Lab 2 has D 44-49 and F ≤ 44; IOM's A is blank), empty template rows printed
  ("อื่นๆ (Others): ……", "…………"), sample numbers left in.
- **Variety to support:** week ranges ("3-4", "18-19"); a date column (Thermo) or notes instead of
  hours (Manu); lab-only courses (hours in the lab column; capstone 144); a tool split into sub-items with
  their own % (Lab 2: tensile test 5 %, report parts 10 %, 5 %); a tool linked to several CLOs or to
  none; the item as text ("Tensile testing", "B7") or a number; a note per CLO on how levels 0-4 were
  set ("Quiz 2, 15 points: 0 to < 3 is 0, ..."); a CLO measured on a sample (Thermo "n=10"); two people
  named as coordinator (Stats, Motion); venues per section with lecture or lab, room, day and time;
  a grading-policy paragraph (usually one of two standard sentences).
- **Not carried over:** the one-cell box of old course objectives in four forms (IOM, QC, Simulation,
  Logistics), a leftover of an earlier template.

**Data** (decided 2026-12-16: no new parent doctype)

The university-form content lives **on the TABEE Course Portfolio**. A separate doctype would add a
level (portfolio → offering → tables), a second record per course to keep in step, and joins in
reports, for reuse nobody needs yet. Master and PhD programs, if they need forms, get their own
portfolio doctype (their own states, rules, outcome framework and Word templates), so TABEE never
changes for them; what is generic is shared underneath:

- **Shared child tables in Academics** (neutral names; Frappe lets several parents use one child
  doctype):
  - **Course Schedule Week:** week (text, so "3-4" works), topic (text), lecture hours (number), lab
    hours (number), note (text). Totals summed and shown; no check against 45 hours.
  - **Course Grade Floor:** grade (A, B+, B, C+, C, D+, D; F is below D), minimum total. Strictly
    decreasing, 0 to 100; printed as "≥ 72", "68 – น้อยกว่า 72", ..., "น้อยกว่า 33", so gaps and overlaps cannot
    happen. S/U courses: one floor for S.
  - **Course Result Row:** student ID, name, section, total (0-100), grade, non-IE (ID not in the
    Student list), other curriculum.
- **Shared logic** in `academics/course_results.py` (plain functions, no doctype inheritance): grade
  from total and floors, floor checks; grade distribution per section (A to F, W, total, average
  grade) and statistics (students without W, mean, SD, minimum, maximum of the total); checking a pasted
  grid (ID format, duplicates, non-IE, totals 0-100); a docxtpl wrapper that fills a template and
  returns the Word file. Settings that may differ (grade scale, non-letter grades) are parameters, not
  TABEE special cases; if a graduate form outgrows them it copies the function and TABEE is unaffected.
- **Already shared:** Access Link, the "How to send" and links dialogs, and the frontend pieces
  (spreadsheet grid, paste from Excel, cell marks, TH/EN labels).
- **On the TABEE Course Portfolio** (new fields):
  - Syllabus tab: main references and recommended documents (text, one per line); venues (one text
    field, written as faculty write them now); weekly schedule (Course Schedule Week); grading policy
    (text, the two standard sentences offered as a start); grade floors (Course Grade Floor).
  - Assessment plan: an optional **Note** column to label repeated tools (Lab 2: "Tensile test",
    "Report: metallography"). The plan already allows one tool for several CLOs (`1,2`), for none
    (blank) and the same tool on several rows.
  - Results tab: results rows (Course Result Row) plus the CLO levels per student (TABEE-only, kept on
    the portfolio side); grade distribution and statistics (computed, read-only).
- **Every save** sets the CLO Result counts from the grid (IE students of the curriculum, not W, I or
  V) and fills the distribution and statistics; submit checks them. (The draft had Score Collections
  per CLO; dropped 2026-12-16.)

**Faculty page** `/edu/faculty/<token>`, in the order of the university forms:

1. A header with the course, semester, status, who you are and whether you are the coordinator.
2. **Syllabus tab** (TABEE_1):
   - General information, read-only with "ask the staff to change": code, name, credits, course type,
     teaching method, assessment type, prerequisite, curriculum, lecturers and coordinator.
   - Sections and venues; references.
   - Description (read-only); CLOs, one per assigned PI with the PI shown read-only, wording TH and EN;
     faculty add or remove their own CLOs (no PI) in Syllabus Draft.
   - Weekly schedule as a grid (week, topic, lecture hours, lab hours, note; paste from Excel works),
     with the hour totals.
   - PO mapping, read-only (derived from the PIs).
   - Assessment plan as a grid: tool (from Assessment Tools), %, CLOs, note; must total 100 %.
   - Grading policy and grade floors.
3. **Results tab** (TABEE_2), open from Results Draft:
   - Grid `Student ID | Section | CLO1 ... CLOn | Total | Grade`. Grade fills from the floors;
     faculty may type W as the total or the grade (another non-letter grade as the grade).
   - Marks on cells: unknown ID (non-IE), other curriculum, duplicate, level not 0-4, total out of
     range, a grade that does not match the floors.
   - Live summary: per CLO counts 0-4, number assessed, average, % at 2 and above, pass or fail;
     grade distribution per section; statistics.
   - Per CLO: rubric levels 0-4 (TH and EN, either is enough), tool, item, note on the levels,
     discussion (required below the pass rate); course discussion.
4. **Save** (any lecturer, any time in a draft state) and **Submit** (coordinator only, runs the
   existing checks). Download Word was added in 6e.

**Links:** one link per lecturer per portfolio and stage (Syllabus or Results); sent from the
portfolio (or its list) with the same "How to send" dialog (copy by default). Prefill: a new portfolio copies last year's content
for the same course and curriculum (references, schedule, plan, rubric, grading, floors, CLO wording
for the same PI).

**Capstone (255491):** the syllabus tab only (CLOs, rubric and the plan per round come from the
Capstone Plan, read-only); results come from the capstone module, so no results grid.

**Decided 2026-12-16:** everything on the portfolio (no Course Offering doctype); shared child tables
and functions in Academics as above; a Note column on the assessment plan; schedule columns week,
topic, lecture hours, lab hours, note, with totals but no hours check.

**Decided 2026-12-16 (review answers):**

- **Links:** one link per lecturer **per portfolio** and stage (Syllabus or Results), not one per term;
  staff hand them out (LINE) or email them with the "How to send" dialog, as for capstone evaluators.
- **Rubric** stays in the **results** stage, as now.
- **Rubric language:** TH and EN per level, like the capstone; a level is filled when either language
  is (the shared `capstone/rubric.py` helpers move to Academics and serve both). The existing single
  `level_0..4` text becomes the EN (or TH) column.
- **One coordinator** per course (two named in the examples is most likely a mistake).
- **Grades:** A, B+, B, C+, C, D+, D, F, W, I, V; S and U for S/U courses. W, I and V carry no CLO
  levels and are left out of the statistics; the grade distribution shows I and V columns only when
  used.
- **Logged-in faculty** (no link): later.
- **Sampling:** none of the examples measures a CLO on a sample (Thermo's "n=10" is the whole class of
  10; Simulation's CLO1 and CLO2 counts of 10 against 16 graded students repeat each other, a copy
  error). Every CLO covers the whole class except W.

**Questions for review**

1. A student with no level for a CLO (for example missed the exam): (a) every IE student without W, I
   or V needs a level for every CLO (a missed exam is 0; submit lists blank cells), or (b) blank allowed
   as "not assessed" with n shown per CLO? Leaning (a).

Decided (a): a missed exam is 0. Built 2026-12-15.

### 6d build notes

- **Shared (Academics):** `academics/rubric.py` (moved from capstone), `academics/course_results.py`
  (grade scales by grading type, floors, grade from total, distribution, statistics), child doctypes
  Course Schedule Week, Course Grade Floor, Course Result Row. TABEE adds only its own children
  (rubric now `level_i_th` / `level_i_en`; plan gets Note). The Additional CLO table of the
  draft was dropped again (2026-12-16): CLOs without a PI are rows of the CLO table.
- **Result rows:** (now split, see below) CLO levels sit in `outcome_levels` (readable JSON, `{"CLO1": 4, "CLO2": 3}`; read and written only through `course_results.read_levels` / `write_levels`) so the
  table does not change with the number of CLOs. `non_ie` and `other_curriculum` are set from Student on
  save; both count in grades and statistics, never in CLOs.
- **Submit results** checks the rows (floors, totals, every counted student has every CLO level), then
  the existing checks (tool, item, rubric, discussion when below the pass rate). The counts are already
  set by each save (source Pasted Results); the capstone course is skipped (its counts come from
  capstone scoring and the grid has no CLO columns there). The link page shows the same problems.
- **Links:** Access Link purpose "Faculty Form", reference the portfolio, stage
  `"<Syllabus|Results>|<IE Faculty>"`. One per lecturer and stage; a new one revokes the lecturer's
  earlier link for that stage. Any lecturer saves; only the coordinator submits. Desk: Action → Send
  Faculty Links (show links to copy or email); View → Faculty Links shows them again.
- **CLO numbers:** the link page adds and removes CLOs without a PI (`set_faculty_clos`); CLOs with a
  PI cannot be removed. CLOs are always numbered 1..n (no gaps, decided 2026-12-16): after a removal
  the later ones move up, and the plan, rubric, CLO results, evidence checks and result levels follow.
  Submitted syllabus versions keep the numbers they had. On results submit, Faculty Form Score
  Collections of CLO numbers that no longer exist are cancelled.
- **Prefill:** a new portfolio copies venues, references, grading policy, schedule, the CLOs without a PI,
  floors, and CLO wording, plan and rubric matched by PI, from the latest earlier term of the same course
  and curriculum ("Started from …" comment). `flags.no_prefill` turns it off.
- **Page:** `/edu/faculty/<token>`; grids are jspreadsheet (`DataGrid.vue`), paste from Excel.
- **Results split (2026-12-16):** grades and CLO levels are pasted separately (different people may
  keep them), into two Academics tables on the portfolio: **Course Grade Row** (`grades`: student,
  section, total, grade) and **Course CLO Level Row** (`clo_levels`: student, section, levels JSON),
  matched by student ID. A grade W, I or V leaves the student out of the CLO counts; a student missing
  from the grades counts. **Per CLO automatic rule:** a CLO with any pasted level gets its counts from
  the paste (source Pasted Results); a CLO without takes counts typed on the page (source Manual), as
  faculty did in the old system. Only the capstone course's counts stay staff/scoring-only.
- **Blocking vs warnings:** submit needs, per CLO, a result, the tool and question, a rubric (0-4, either
  language) and a discussion when below the pass rate, plus the plan and PI-mapping checks. Everything
  else is a warning: no grade floors, missing totals or grades, students in one table but not the other,
  missing levels (a missed exam is 0), levels for W/I/V students, a tool the plan does not list. Wrong
  values (level 5, total 120, unknown grade, bad ID) still stop the save. The results stage no longer
  edits the assessment plan (no "reason the plan changed").
- **Desk tabs of the portfolio** (internal, numbered so more can follow): General Information (course,
  term, status, PI Assignment, lecturers); Syllabus 1 (CLOs, assessment plan, submitted versions);
  Syllabus 2 (venues, references, grading policy, weekly schedule); Results 1 (rubric, CLO levels, CLO
  results); Results 2 (grade floors, grades, distribution, statistics);
  Results 3 (course discussion, evidence, evidence checklist, completeness). The plan snapshot fields and "reason the plan changed" were
  removed, and so were the Sections table and Students Assessed (nothing read them; the grade
  distribution in Results 2 already lists sections). Each Submitted Syllabus Version keeps version, when and who, plus one `snapshot` JSON of
  Syllabus 1 as submitted: CLOs (number, PI label, Thai and English wording) and the plan (tool, %, CLOs,
  note). A Connections tab waits for real usage.
- **Results page tabs** (TABEE_2 order): 1 Rubrics for CLO Evaluation; 2 CLO Evaluation (levels grid,
  per-CLO counts, tool, question, note "หมายเหตุ", optional); 3 Course Evaluation (CMU) (floors, grades
  grid, distribution, statistics); 4 Discussion for course improvement (recap, discussion per CLO,
  course discussion). Tab badges: red blocks the submit, amber warns.
- **Overview tab** (2026-12-30), first and unnumbered on both faculty forms, shown when the link opens:
  course details, who is filling in the form, Word downloads, instructions, and a to-do list with what
  each tab still needs (same counts as the badges; click to go there). The page bar shows the form,
  course code and semester, with the status on the right, instead of the department name, which moves to the footer. The
  syllabus tabs have red badges too (CLO wording, CLOs not in the plan, plan not 100%).

## Capstone rounds (draft)

Draft as of 2026-12-13, from `docs/capstone/design_prompt.md` and `docs/capstone/clo_scoring.md`.
Capstone runs in three rounds (Proposal, Progressive, Final). Each round is evaluated twice: the IE-Project
way (pass/fail and letter grade) and the TABEE way (CLO scores 0–4). A failed round is repeated as a
re-round; only the passed attempt counts toward CLOs.

**A run of the course** is one opening of 255491 in an academic year and semester (for example 2569/1).
Everything of a run belongs to that run's portfolio, even when a group on "hold" finishes its rounds in a
later calendar semester. A second-semester opening is a separate run with its own students, groups,
tracks and portfolio. Groups are fixed to their run when created, and each run uses its year's
Capstone Plan.

### Records

| Doctype                     | Holds                                                                                                                                                                                                                                                                                                                                              |
| --------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Capstone Project Track      | run (curriculum, academic year, semester), track name, projects (3–4 groups with similar topics), committee (departmental faculty and external evaluators, each for all rounds or one round), option: advisors of other projects serve as departmental committee                                                                                   |
| Capstone Round              | group, round type, attempt no., re-round of (failed round), **members** (copied from the group when the round is created; each with status active / removed, removed on, reason), advisor, departmental committee, external committee, evaluations (copied from the Capstone Plan), **decision** (pass / fail, decided on, note: entered by staff) |
| Capstone Plan               | curriculum, academic year; everything about how capstone is assessed that year (see Capstone Plan below). Replaces the earlier Round Template and Assessment Plan drafts                                                                                                                                                                           |
| Capstone Evaluation         | round, evaluator, evaluator role, kind; generated from the round; one per evaluator per round (IE-Project and TABEE cells together, as on the sheet)                                                                                                                                                                                               |
| Capstone External Evaluator | name, organization, email; for external committee members without a Frappe account                                                                                                                                                                                                                                                                 |
| ↳ Evaluation entry          | target (group or student), field, value                                                                                                                                                                                                                                                                                                            |

A round copies its part of the Capstone Plan when it is created, so editing the plan mid-year does not
change rounds already under way; staff can still adjust one round.

### Capstone Plan

One **Capstone Plan** per curriculum and academic year holds everything about how capstone is assessed
that year, with "Copy to Another Year" like the Assessment Policy. Every section is a flat table keyed
by round type (Proposal / Progressive / Final); Frappe child tables cannot nest.

| Section                                                | Rows                                                                                                                                                                                    |
| ------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CLOs                                                   | CLO number, wording (TH/EN), PI                                                                                                                                                         |
| CLO Assessment ("การประเมินผลของกระบวนวิชาแบบละเอียด") | CLO, round, ticks for advisor / departmental committee / external committee / peer / self, artifact (free text, for example "Proposal report – Problem Formulation section")            |
| IE-Project Evaluation                                  | round, evaluator, field label, type (pass/fail, letter grade, number with min–max, text), applies to (group / each student), required                                                   |
| Complexity Review                                      | round (Proposal), evaluators (departmental committee, advisor; external committee optional)                                                                                             |
| Submissions                                            | round, document type (initially Report and Slides, PDF), required                                                                                                                       |
| Scoring                                                | advisor / peer / self weights (80 / 15 / 5, must total 100), minimum complexity criteria (4, including criterion 1), complexity aggregation (majority of reviews; even split undecided) |

- **Who is scored follows from the evaluator:** departmental and external committee score the group;
  advisor, self and peers score each student. TABEE needs no separate evaluation rows.
- **The plan defines the capstone CLOs.** The 255491 portfolio is filled from it: CLOs with wording and
  PI (the PI Assignment check still applies), an Assessment Plan of one row **Capstone Tools, 100%, all
  CLOs**, and each CLO result with Exam / Assignment **Capstone Tools** and Question No. "See detailed
  assessment table". The existing plan/result consistency check passes unchanged (a plan row may list
  several CLOs). A per-CLO split of the 100% would be invented numbers, since the grade comes from the
  IE-Project evaluations.
- **Rounds read the plan:** a round's evaluations and sheet columns are the IE-Project fields for its
  round plus the CLOs the CLO Assessment ticks for that round and evaluator; evaluator sheets show the
  artifact as the column hint. The external committee scores the CLOs ticked for it.
- **Copied at creation:** a round copies its part of the plan when created; later plan edits do not
  change running rounds.
- **Word output:** TABEE_1 for 255491 prints the CLO Assessment table from the plan.
- Cells in the example that hold only "/" or a stray "4" (CLO 3, Final) mean "not assessed".
- Running the course (advisor soft limit, group size) stays in **Capstone settings per year**: it is
  per year across curricula, since advisor load is counted across curricula.

### Initial Capstone Plan

Two committees evaluate capstone. The **departmental committee** (IE faculty) evaluates both TABEE and
IE-Project. The **external committee** (from industry) evaluates TABEE only, usually a subset of CLOs.
Either committee can be assigned to any round; in practice the external committee comes to the Final
round.

| Kind       | Evaluator                                                                     | Target                            | Fields                                                                     |
| ---------- | ----------------------------------------------------------------------------- | --------------------------------- | -------------------------------------------------------------------------- |
| IE-Project | Departmental committee                                                        | group                             | pass/fail, letter grade, report score 0–5, comment                         |
| IE-Project | Advisor                                                                       | group, optional grade per student | letter grade                                                               |
| TABEE      | Departmental committee                                                        | group                             | 0–4 per CLO assessed in this round                                         |
| TABEE      | External committee                                                            | group                             | 0–4 for the CLOs chosen for them, comment                                  |
| TABEE      | Advisor                                                                       | each student                      | 0–4 per CLO, short reason                                                  |
| TABEE      | Peer                                                                          | each groupmate                    | 0–4 per peer-evaluated CLO (CLO 5 and 6 in the 2569 plan)                  |
| TABEE      | Self                                                                          | the student themself              | 0–4 on the same CLOs as peers                                              |
| Complexity | Departmental committee and advisor; external committee optional (usually not) | group                             | Proposal round only; the 7 TABEE criteria (see Capstone Complexity Review) |

### Workflow

1. Staff create a project track for 3–4 projects with similar topics and its committee; for each round
   (Proposal, Progressive, Final) **Create Rounds** makes a Capstone Round per project with its evaluations.
2. Each evaluator gets **one link per round type and academic year**, covering all their assignments:
   a committee member (departmental or external) sees one row per group across their tracks; an advisor with two groups sees both
   groups, a row per student, grouped by group; a student sees a row per groupmate and one for themself.
3. Evaluators fill a jspreadsheet grid (same component as the faculty forms). IE-Project and TABEE
   columns sit side by side so each evaluator fills one sheet.
4. Departmental committee members meet and agree; staff enter the round **decision**. The page shows each member's
   pass/fail and the majority as a suggestion.
5. A failed round gets a **Create re-round** action: a new round, attempt + 1, linked to the failed one,
   same evaluations. The failed round keeps its records but is excluded from CLO calculation.

### Submissions

Students submit outside the system; **staff upload** the files to the round for the record. Files belong
to the round, so a re-round has its own files and the failed round keeps the old ones.

| Where                                    | Holds                                                                                              |
| ---------------------------------------- | -------------------------------------------------------------------------------------------------- |
| Submissions section of the Capstone Plan | document type, required; initially **Report** and **Slides**, both PDF                             |
| **Submissions** table on Capstone Round  | document type (one of the round's types), file (private PDF), submitted on, days late, note (all but the file optional) |

Decided 2026-12-16: the files live on the round (a "Submissions" tab, like the portfolio's Evidence
table); the separate Capstone Submission doctype was removed (no data). Uploaded by/on come from the
File record.

- Saving the round refuses a file that is not a private PDF or whose type is not one of the round's
  submission types; a required type with no file only warns while the round is open.
- Staff may record when the group actually submitted and how many days late it was; both are optional
  and for the record only (no effect on scores).
- Evaluator sheets show a badge per file (Report, Slides); files are private and served only through
  the evaluator's link (`download_submission`, checked against the rounds on that sheet) or to
  logged-in staff.
- The final report of each passed Final round is listed in the Capstone portfolio evidence.
- **Large files:** upload limit 100 MB (site setting `max_file_size`; Frappe's default is 10 MB).
- **Compression is site-wide, in `ie_custom`** (decided 2026-12-16), not part of capstone: see
  "Site-wide PDF compression" below.

### Site-wide PDF compression (`ie_custom`)

A nightly job (`daily_long`, `ie_custom.pdf_compress.run`) compresses every PDF attachment of the
site, whatever document it belongs to, ported from the user's script (`docs/_no_commit/pdf_compress.sh`):
Ghostscript `pdfwrite`, `-dPDFSETTINGS=/ebook`, `-dCompatibilityLevel=1.4`, written to a temporary file.

- Goes through Frappe's **File** records (public and private), one physical file at a time (several
  File records can share one file); after replacing a file it updates the size and content hash of
  every File record that points at it.
- **PDF Compression Log** (IE Custom module): file URL, status (Compressed / Not Smaller / Skipped /
  Failed), pages, sizes before and after, % saved, note, original and current content hash. A file is
  processed once; a changed file (new hash) is processed again. No custom fields on File.
- **Rules:** digitally signed PDFs (a signature dictionary, `/ByteRange`) and encrypted ones are
  skipped; the result replaces the original only when Ghostscript succeeds within 300 s, the output is
  smaller and has the same number of pages; otherwise the original stays. No minimum size. The
  original is not kept.
- Each run stops after a time budget (60 minutes), so a backlog is worked through over several nights.
- **Tested** on generated files (2026-12-16): a 3-page scan-like PDF went from 5.7 MB to 1.7 MB
  (71 % saved, 3 pages); a "signed" PDF was skipped. Test files deleted.
- **On ic2-dev the scheduled job is paused** (Scheduled Job Type `ie_custom.pdf_compress.run`,
  stopped) until the user decides to let it run on the existing PDFs (60 files, about 34 MB), because
  the originals are replaced. Every site with `ie_custom` gets the job once migrated.

### Group changes

Members are copied into each round when it is created, so later changes to the group do not rewrite
past rounds.

- **A member leaves or joins during a round:** staff cancel the round, change the group's members, and
  restart the round; everyone evaluates it again (see Phase 5 as built).
- **A member leaves between rounds:** nothing changes in finished rounds; the group's next rounds copy
  the new member list.
- **A new group forms mid-term:** staff create the group and its rounds (any round type, in a project
  track). It needs its own Complexity Review, since it is a new project.
- **Advisor changes:** the round keeps the advisor at creation; staff can reassign a pending advisor
  evaluation to the new advisor.
- **Withdrawn students (W):** same as leaving, with reason "withdrawn".

CLO scores are calculated per student, not per group: a student's CLO score uses their own rounds,
whichever group they were in. When a student has more than one passed round of the same type (for
example a Proposal with the old group and again with the new one), only the latest counts.

### CLO score per student

For each CLO, in each passed round:

1. μ = mean of the group scores from every committee member who scored the CLO, departmental and
   external alike (an external member counts as one more committee member).
2. r_i = advisor weight × advisor score (mean of advisor and co-advisor when both scored) + peer weight ×
   mean peer score + self weight × self score
   (weights in the year's Capstone Plan, first year 80% / 15% / 5%, must total 100). Only the
   evaluators the plan ticks for the CLO in that round count; when a ticked score is missing (for
   example no self-rating), the remaining weights are scaled back to 100%.
3. s_i = μ + k · (r_i − mean r), as in `clo_scoring.md`.
4. No committee score for the CLO → s_i = r_i.
5. CLO marked **same for the whole group** → s_i = μ for every member.

A CLO assessed in several rounds = mean of its round scores. Scores stay decimal in the capstone
evaluations, which are the evidence. The portfolio uses the whole-number level floor(s_i)
for both the counts at 0–4 and the average, exactly like regular courses, so TABEE_2 reads the same for
every course. Rounding down also keeps "% at level 2 or above" equal to "% with s_i ≥ 2".

### Evaluator sheets

IE-Project and TABEE columns sit side by side, so each evaluator fills one sheet.

| Evaluator              | Rows                               | Columns                                                                                         |
| ---------------------- | ---------------------------------- | ----------------------------------------------------------------------------------------------- |
| Departmental committee | one per group                      | Group, Project, Advisor, Pass/Fail, Grade, Report (0–5), Comment, one column per CLO (0–4)      |
| External committee     | one per group                      | Group, Project, one column per assigned CLO (0–4), Comment                                      |
| Advisor                | one per student, grouped by group  | Group, Student, Grade (each student), one column per CLO (0–4) |
| Student                | one per groupmate, plus a self row | Groupmate (or Self), one column per peer/self-evaluated CLO (0–4)                               |

Columns come from the round's evaluations, so a Capstone Plan change adds or removes columns for rounds created after it.

### Decisions

- Pass/fail per round by departmental committee majority; staff enter the decision after the committee agrees.
- Peers give one 0–4 score per peer-evaluated CLO per groupmate, and each student rates themself on the
  same CLOs (self-evaluation counts).
- Advisor / peer / self weights 80% / 15% / 5% in the first policy year.
- Capstone CLO results use whole-number levels (rounded down) for counts and average, same as regular
  courses.
- Evaluator sheet layouts as above.
- Departmental committee evaluates TABEE and IE-Project; external committee evaluates TABEE only, on a
  chosen subset of CLOs, and counts as committee members for those CLOs. Both can be assigned to any
  round.
- External committee in the Complexity Review: allowed by the Capstone Plan, usually not used.
- One Capstone Plan per curriculum and year replaces the Round Template and the CLO assessment plan;
  capstone weights and complexity settings move there from the TABEE Assessment Policy; rounds copy the
  plan when created; advisor limit and group size stay in Capstone settings per year.
- Complexity Review result: majority of reviews; an even split is undecided.
- Group changes: members are copied per round and fixed; no member change while a round is open (cancel
  the round, change members, restart it; everything is evaluated again); when a student has repeated a
  round type, only the latest passed round counts.
- One project track per group of projects, for the whole run; tracks never mix runs.
- Committee per project = the track's committee for that round + (optionally) the other projects'
  advisors and co-advisors, never a project's own advisors. Their pass/fail votes count in the majority.
- The co-advisor is treated like the advisor: individual TABEE scores (averaged with the advisor's),
  IE-Project grade (both recorded, not averaged), complexity review, and committee for other projects.
- The advisor grades **each student** (IE-Project Grade, Applies To "Each Student", required), so the
  advisor thinks about every member; repeating one grade takes a copy or a drag in the sheet. Applies To
  has only Group and Each Student (the earlier "Group, per member optional" was removed 2026-12-15, and
  ic2-dev's plan, rounds and evaluations were converted). No Reason column.
- **Results wait for every group.** A staff action "Compute Capstone CLO Scores" on the 255491 portfolio
  can run at any time: it scores students whose required rounds have all passed, lists the pending
  ones, and recalculates the CLO counts on each run. Submit Results is refused while any
  student is pending; the completeness line shows "students pending: n". Held groups are normally
  resolved quickly, so this keeps the rule simple.

### Open questions

- [ ] Real rubrics for CLOs 5 to 13 of CP-BA-IEL-2023-2569 (now "[Mock]" placeholders), and a review
      of CLOs 1 to 4 (old English rubric, no Thai yet) against the new CLO wording.

## Groups, advisors and sections

Draft as of 2026-12-13. Today students form a group, contact an advisor, and tell staff when the advisor
agrees; a staff member tracks this in Excel. The capstone course (255491) has one section per group, or
more for a large group (a group of 6 uses 2 sections so faculty load is counted correctly). On paper a
run of the course is one semester; groups on "hold" finish later but stay in their run.

### Advisors

Advisors and co-advisors link to `IE Faculty` (app `ie_custom`), whose name is the two-letter `ie_code`.
`ie_edu` therefore lists `ie_custom` in `required_apps`. The import and all sheets use `ie_code`.

### Groups and sections

- A group has 2–6 students and one or more sections, **assigned by staff by hand** (ranges differ by
  curriculum and program, so there is no automatic assignment).
- Each member row holds the section that student registers in; with one section, it fills itself.
- The group is shown by its sections, for example `701` or `706-707`.
- A group belongs to one run of the course (academic year + semester), as decided under Capstone rounds.
- Checks: 2–6 active members; no student in two groups in one year; a section belongs to only one group
  per curriculum and year; each member's section is one of the group's sections.

### Capstone settings per year

One record per academic year, across curricula: advisor soft limit (typically 3 groups; changes
yearly), group size minimum 2 and maximum 6. How capstone is assessed is in the Capstone Plan.

### Import (first release)

Paste-and-preview grid, one row per student:
`Student ID | Section | Project title | Advisor ie_code | Co-advisor ie_code`.

- Rows with the same project title form one group; its sections are the distinct sections in its rows.
- Checks before saving: student in the registrar list and in the curriculum; advisor code exists; the
  group checks above.
- Re-import updates by section: changed members follow the group-change rules (existing rounds keep their
  copy).

### Advisor load report (first release)

Per advisor and academic year: groups, students, and the year's soft limit. The import preview warns
when an advisor goes over the limit.

### Later

- **Registration check:** compare the registrar's class list for 255491 with the system (wrong section,
  no section, registered but in no group). Postponed.
- **Advisor Matching module:** a separate module in `ie_edu`, not TABEE-specific, so Master/PhD thesis
  matching can reuse it. Advisor capacity per year, advisor requests from groups (ranked choices;
  requested / approved / declined), an availability board visible to all, emailed links for students
  (same token mechanism as the Exit Survey), one-button approval by the advisor. Its output is the same
  Capstone Group as the import; staff still assign sections.

### Open questions

- [ ] None open.
