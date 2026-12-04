# Known issues

## EDU Course CI: moving attachments into `edu_ie/` can break them

Status: open, not fixed.

File: `ie_edu/edu_ie/doctype/edu_course_ci/edu_course_ci.py`, methods `change_filenames` and
`change_filename_field`.

### What the code does

On save, each attachment field (`abet1_file`, `raw_score_1` to `raw_score_4`,
`student_work_1` to `student_work_6`, etc.) is moved on disk from
`/private/files/<name>` to `/private/files/edu_ie/EDU_<doc>_<field>_<random>.<ext>`.
The code then updates the `File` record and the field to the new URL.

### Bug 1: the file moves even when the save fails

`before_save` calls `change_filenames()` before `check_cso_mapping()` and `check_rubric()`.
Both checks can call `frappe.throw`. When they do, the database rolls back, but the file has
already moved on disk. The `File` record and the field keep the old URL, which no longer exists.
The attachment is broken.

Fix: do the move only after the transaction commits. Use `frappe.db.after_commit.add(...)` from
`on_update`, or run the validations before the move.

### Bug 2: it can delete a file that other records use

Frappe stores identical uploads only once. If a new upload has the same `content_hash` as an
existing file, the new `File` record gets the existing `file_url` (see `save_file` in
`frappe/core/doctype/file/file.py`). `change_filename_field` then moves that shared file with
`os.remove`. Every other `File` record with that URL, possibly on another document, now points to
a missing file.

This happens when two people attach the same PDF, or one person attaches it twice.

Fix: before moving, check whether another `File` record has the same `file_url`. If one does, copy
the file and leave the original in place.

### Option: remove the move

The subfolder only tidies the disk. The desk File Manager uses the `File.folder` field
(for example "Home/Attachments"), not the disk path. Frappe opens files by exact path, so file
count in one folder is not a performance problem at this scale. Another option is to remove
`change_filenames` and, if grouping is wanted, set `File.folder` instead. That is a database-only
change and rolls back with the save.
