I also want describe the features for the capstone project.

The evaluation usually goes by rounds of report submission/oral presentation. There are 3 rounds
1) Proposal
2) Progress
3) Final
During each round, students submit proposal and present to comittee. The evaluation is performed which goes into calculation of CLO. The evaluation that affects CLO can be
1) Advisor evaluate individual advisee. 
2) Comitee evaluate group
3) Student peer evaluation

Note
- It is possible that 1 CLO can span more than 1 stage.  For example, CLO1 could be aggregated from evaluation from Proposal and Progress stages.
- The group and individual scoring can be references from here ie_edu/docs/capstone/clo_scoring.md. The peer evaluation is not mentioned in here.  It should be treated as individual scores but with less weight than the advisor.  So, there should be a specification for how the weight from student/advisor in the setting.
- In addition to the TABEE system, for each round there is an old system (let's call it IE-Project system) that committee and advisor gives pass/fail with letter grade to the group. Advisor can optionally give differnt grade to group member but usually just give one grade to all students.  We need to keep this evaluation along with the TABEE one for now. If the student fail this, there will be a re-proposal.
- For the group that fail the round, students will resubmit and proposal again. So think that we should repeat the evalation both for TABEE and IE-Project system in the re-round time.  The evaluation for the failed round should not count in the CLO TABEE calculation.
- The current system is design in a way that the "cap-eval" record is created manually and these entries will be shown in the frontend for each advisor and comittee. I also want use the one-time link as planned in another module. The workflow should be
1) Admin/Staff create the round document per group.  In this document, it will specify the name of the round, whether it is the re-round from a failed one, the advisor, comittee.  The evaluation that needs to go into this round.  The evaluation can be the TABEE and CMU-Project way.  From this doc, the "cap-eval" record can then be generated so that the system know what needs to be filled in by who (advisor, comittee, student) and whether this is by individual or by group.
2) The one-time link can be genrerated by the parties involves. Here, it is quite clear that the web-form is very awkward and users prefer filling in spreadsheet like ie_edu/docs/_no_commit/capstone_evaluation_form_grade.xlsx for both TABEE and IE-project evaluation.  We don't need to keep the existing frontend. We can rebuilt it.


