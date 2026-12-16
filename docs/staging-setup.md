# Setting up ic2-stage

The commands for the first setup of `ic2-stage.iecmu.com` and for every full reset. The why is in
`redesign-plan.md`, "Staging (ic2-stage)". Issues found while testing go in `staging-feedback.md`.

Placeholders: `<prod-bench>` and `<stage-bench>` are the bench folders on each server, `<prod-site>`
is prod's site name, `<stamp>` is the backup's date and time prefix. `~/stage` is a work folder on the
staging server. It holds student data: keep it there and never commit it.

Note: when a `bench execute` command fails, it only prints `name 'ie_edu' is not defined`. The real
error is printed above that line (`reference_data` prints it), or run the same call in
`bench --site ic2-stage console` to see it.

## A. Once: the staging bench

The staging bench needs the same apps as prod, at the same or a newer version (restore refuses to go
back a version). Compare `bench version` on both servers, then on staging add what is missing:

```sh
cd <stage-bench>
bench get-app --branch version-16 https://github.com/erp-cmu/ie_custom.git
bench get-app --branch version-16 https://github.com/erp-cmu/ie_travel.git
bench get-app --branch version-16 https://github.com/erp-cmu/capstone_project.git   # app ie_capstone_project
bench get-app --branch main https://github.com/ecosoft-frappe/erpnext_thailand.git
bench get-app --branch redesign https://github.com/erp-cmu/edu_ie.git            # app ie_edu
bench setup requirements --python                                                # docxtpl and the rest
```

`ie_capstone_project` is needed only to restore prod's backup; step D uninstalls it from the site.
If `ie_edu` is already on the bench, switch it instead: `cd apps/ie_edu && git fetch --all && git
checkout redesign && git pull`. Do not install apps on the site by hand: the restore brings prod's list.

## B. On ic2-dev: the reference data

Export again when setup on ic2-dev has changed since the last export (Capstone Plan, policies, PIs,
courses, students):

```sh
bench --site ic2 execute ie_edu.migration.reference_data.export --kwargs "{'out_dir': '/home/nnnpooh/erp/apps/ie_edu/docs/_no_commit/ref_<date>'}"
scp -r /home/nnnpooh/erp/apps/ie_edu/docs/_no_commit/ref_<date> <stage-server>:~/stage/
```

## C. On prod: the backup

```sh
cd <prod-bench>
bench --site <prod-site> backup --with-files
ls -t sites/<prod-site>/private/backups | head -4        # this backup's files: database, files, private files, config
grep encryption_key sites/<prod-site>/site_config.json  # needed in step D2
scp sites/<prod-site>/private/backups/<stamp>-* <stage-server>:~/stage/backup/
```

Nothing else touches prod.

## D. On staging: restore and run the runbook

Time each step and note it in `redesign-plan.md`: it sizes the prod maintenance window.

1. **Lock the site before the restore.** Prod's scheduler is on and its email queue may hold unsent
   mail; these settings stay in ic2-stage's config through the restore, so nothing is sent:

   ```sh
   cd <stage-bench>
   bench --site ic2-stage set-config mute_emails 1
   bench --site ic2-stage set-config pause_scheduler 1
   bench --site ic2-stage set-config maintenance_mode 1
   bench --site ic2-stage set-config host_name https://ic2-stage.iecmu.com
   ```

2. **Restore** (asks for the MariaDB root password; use the file names `ls` showed in C, where dots in
   the site name become underscores), then use prod's encryption key so that saved
   passwords decrypt:

   ```sh
   bench --site ic2-stage restore ~/stage/backup/<stamp>-<prod-site>-database.sql.gz \
     --with-public-files ~/stage/backup/<stamp>-<prod-site>-files.tar \
     --with-private-files ~/stage/backup/<stamp>-<prod-site>-private-files.tar
   bench --site ic2-stage set-config encryption_key '<prod key>'
   ```

3. **Make it safe:** mutes email, pauses and disables the scheduler, empties the unsent email queue,
   turns off email accounts and webhooks, sets the staging banner. It refuses to run on any other site.

   ```sh
   bench --site ic2-stage execute ie_edu.migration.staging.make_safe
   ```

   Every line of its answer should read: `mute_emails` true, `host_name` the staging address,
   `pause_scheduler` and `scheduler_disabled` true, `unsent_emails` 0, `email_accounts_on` and
   `webhooks_on` empty, `banner` true.

4. **Export the old data** (runbook step 2; the old tables are there until migrate):

   ```sh
   bench --site ic2-stage execute ie_edu.migration.export_old.run --kwargs "{'out_dir': '$HOME/stage/export_old'}"
   ```

   Its `summary.csv` should match the 2026-12-13 export (no capstone scores have been entered since).

5. **Migrate and build** (runbook step 3; the patch `retire_old_modules` drops the old tables):

   ```sh
   bench --site ic2-stage migrate
   bench build --app ie_edu
   ```

6. **Reference data** (runbook step 4): dry run, then for real, then check.

   ```sh
   bench --site ic2-stage execute ie_edu.migration.reference_data.load --kwargs "{'in_dir': '$HOME/stage/ref_<date>', 'dry_run': True}"
   bench --site ic2-stage execute ie_edu.migration.reference_data.load --kwargs "{'in_dir': '$HOME/stage/ref_<date>'}"
   bench --site ic2-stage execute ie_edu.migration.reference_data.check --kwargs "{'in_dir': '$HOME/stage/ref_<date>'}"
   ```

   On a fresh prod copy every record is inserted (none skipped); `check` lists nothing missing or
   different.

7. **Old capstone data** (runbook step 5):

   ```sh
   bench --site ic2-stage execute ie_edu.migration.import_old_data.run --kwargs "{'export_dir': '$HOME/stage/export_old'}"
   bench --site ic2-stage execute ie_edu.migration.import_old_data.verify --kwargs "{'export_dir': '$HOME/stage/export_old'}"
   ```

   As on ic2-dev: 3 groups, 1 track, 3 Proposal rounds, 108 values; `verify` gives 108 match, 8
   unsubmitted zeros left blank, no mismatch.

8. **Retire the old app** (runbook step 6):

   ```sh
   bench --site ic2-stage uninstall-app ie_capstone_project --dry-run   # should list no doctypes
   bench --site ic2-stage uninstall-app ie_capstone_project --yes
   ```

9. **Open the site:**

   ```sh
   bench --site ic2-stage set-config maintenance_mode 0
   bench restart
   bench --site ic2-stage execute ie_edu.migration.staging.status
   ```

   `status` should read as in step 3. Then the smoke check: log in as a staff member; the nine reports
   of Academics, TABEE and Capstone open; one faculty link and one evaluator link (from "Show links to
   copy") open on a phone off the campus network.

## E. Each update during testing

After a fix is pushed to `redesign`:

```sh
cd <stage-bench>/apps/ie_edu && git pull && cd ../..
bench setup requirements --python      # only if pyproject.toml changed
bench --site ic2-stage migrate
bench build --app ie_edu
bench restart
```

Add a line to the Deploys table in `staging-feedback.md` (date, commit from `git log --oneline -1`,
what changed).

## F. Turning email on for a short test

Only with test records whose recipients are staff:

```sh
bench --site ic2-stage execute ie_edu.migration.staging.make_safe   # empties the queue first
bench --site ic2-stage set-config mute_emails 0
# send the test from the desk, then send the queue (the scheduler stays off):
bench --site ic2-stage execute frappe.email.queue.flush
bench --site ic2-stage execute ie_edu.migration.staging.make_safe   # mutes again
```

Email also needs an outgoing Email Account. `make_safe` turns them all off, so turn one on for the
test and check it is the staff mail server. Prod's account credentials work on staging (same
encryption key).

## G. Full reset

Repeat C and D (B too, if ic2-dev's setup changed). Restoring over ic2-stage replaces its database;
the site config from step D1 stays.
