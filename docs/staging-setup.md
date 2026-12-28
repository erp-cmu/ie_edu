# Setting up staging (and ic2-dev) from a prod copy

How `ic2-stage.iecmu.com` is set up for testing, and reset. The why is in `redesign-plan.md`,
"Staging (ic2-stage)". Issues found while testing go in `staging-feedback.md`.

The prod copy is made by the clone playbook (`~/ic2-clone/clone.yml`, the user's repo): it backs up
prod, then restores the database on ic2-dev (WSL) and on staging and migrates both. The site is named
`ic2` on all three servers. The steps below are what comes before and after that playbook.

Note: when a `bench execute` command fails, it only prints `name 'ie_edu' is not defined`. The real
error is printed above that line (`reference_data` prints it), or run the same call in
`bench --site ic2 console` to see it.

## The data folders

Two folders on ic2-dev, in the git-ignored `docs/_no_commit`, hold what is not in prod. They hold
student data: never commit them, and keep a copy next to the prod backups (`C:\frappe-backups`).

- `export_2026-12-13`: the old EDU/CAP tables, exported from prod before the redesign. The old capstone
  data is final (nothing entered since), and the playbook migrates right after the restore, which drops
  the old tables, so this export is the source for every staging and dev run.
- `ref_<date>`: the reference data (curricula, courses, students, PO/TK/PI, policies, Capstone Plan,
  year settings), from `reference_data.export`. Restoring ic2-dev from prod wipes this data on dev too,
  so export again only from a dev that has it loaded and changed. The current one is
  `ref_2026-12-28`.

Copy both to the staging server once, and again when they change:

```sh
scp -r /home/nnnpooh/erp/apps/ie_edu/docs/_no_commit/{export_2026-12-13,ref_2026-12-28} ic2-stage.lan:~/ic2-dev-data/
```

## Once: the staging site config

Site config survives a restore, so these are set by hand once on the staging server:

```sh
cd ~/erp
bench --site ic2 set-config ie_environment staging
bench --site ic2 set-config host_name https://ic2-stage.iecmu.com
bench --site ic2 set-config mute_emails 1
```

`ie_environment: staging` is what lets `ie_edu.migration.staging.make_safe` run (dev uses
`development`, below); prod never has it.
The playbook also checks it before touching staging. No encryption key is needed: prod has none and
nothing encrypted, and each site makes its own when it first encrypts an access-link token. (After
go-live prod will have a key; from then on copy it to dev and staging, or prod's links cannot be shown
there.)

## After each playbook run: staging

The playbook ends with `make_safe` and maintenance mode off on staging (see the playbook changes in
`redesign-plan.md`). Then, on the staging server:

```sh
cd ~/erp
bench --site ic2 execute ie_edu.migration.staging.status
```

Expect: `environment` staging, `mute_emails` true, `host_name` the staging address, `pause_scheduler`
and `scheduler_disabled` true, `unsent_emails` 0, `email_accounts_on` and `webhooks_on` empty, `banner`
true.

Then load the data and retire the old app. Time each step and note it in `redesign-plan.md`: it sizes
the prod maintenance window.

```sh
# reference data: dry run, then for real, then check
bench --site ic2 execute ie_edu.migration.reference_data.load --kwargs "{'in_dir': '$HOME/ic2-dev-data/ref_2026-12-28', 'dry_run': True}"
bench --site ic2 execute ie_edu.migration.reference_data.load --kwargs "{'in_dir': '$HOME/ic2-dev-data/ref_2026-12-28'}"
bench --site ic2 execute ie_edu.migration.reference_data.check --kwargs "{'in_dir': '$HOME/ic2-dev-data/ref_2026-12-28'}"

# old capstone data
bench --site ic2 execute ie_edu.migration.import_old_data.run --kwargs "{'export_dir': '$HOME/ic2-dev-data/export_2026-12-13'}"
bench --site ic2 execute ie_edu.migration.import_old_data.verify --kwargs "{'export_dir': '$HOME/ic2-dev-data/export_2026-12-13'}"

# old app (its doctypes were deleted by the migrate)
bench --site ic2 uninstall-app ie_capstone_project --dry-run   # lists no doctypes
bench --site ic2 uninstall-app ie_capstone_project --yes
bench restart
```

Expected results:

- reference load: every record inserted, none skipped; `check` lists nothing missing or different.
  Under "EDU Managers", `no_user` and `by_hand` are empty; set anyone listed there in the User form.
- import: 3 groups (701, 703, 706), 1 track, 3 Proposal rounds, 108 values; `verify` gives 108 match, 8
  unsubmitted zeros left blank, no mismatch.

Smoke check: log in as a staff member; the nine reports of Academics, TABEE and Capstone open; one
faculty link and one evaluator link (from "Show links to copy") open on a phone off the campus network.

## After each playbook run: ic2-dev

The same loads, with the folders' paths on dev, so that dev has the setup again:

```sh
cd ~/erp
bench --site ic2 execute ie_edu.migration.reference_data.load --kwargs "{'in_dir': '/home/nnnpooh/erp/apps/ie_edu/docs/_no_commit/ref_2026-12-28'}"
bench --site ic2 execute ie_edu.migration.import_old_data.run --kwargs "{'export_dir': '/home/nnnpooh/erp/apps/ie_edu/docs/_no_commit/export_2026-12-13'}"
bench --site ic2 uninstall-app ie_capstone_project --yes
```

Dev's site config has `"ie_environment": "development"`, set once by hand:

```sh
bench --site ic2 set-config ie_environment development
```

The playbook checks it before restoring dev and runs `make_safe` right after the migrate, before it
turns dev's scheduler on. On dev, `make_safe` mutes email (in the site config, so it stays muted
through later restores), empties the unsent queue and turns off email accounts (sending and fetching)
and webhooks. It leaves the scheduler running and sets no banner. This matters once prod has email
set up: without it a dev copy could send to real lecturers and students, or fetch prod's mailbox.

## Each update during testing

After a fix is pushed to `redesign`, on the staging server:

```sh
cd ~/erp/apps/ie_edu && git pull && cd ../..
bench setup requirements --python      # only if pyproject.toml changed
bench --site ic2 migrate
bench build --app ie_edu
bench restart
```

Add a line to the Deploys table in `staging-feedback.md` (date, commit from `git log --oneline -1`,
what changed).

## Turning email on for a short test

Only with test records whose recipients are staff:

```sh
bench --site ic2 execute ie_edu.migration.staging.make_safe   # empties the queue first
bench --site ic2 set-config mute_emails 0
# turn on one outgoing Email Account (the staff mail server), send the test from the desk, then:
bench --site ic2 execute frappe.email.queue.flush               # sends now; the scheduler stays off
bench --site ic2 execute ie_edu.migration.staging.make_safe   # mutes again, turns the account off
```

## Go-live (prod) is different

The clone playbook migrates right after the restore, so it must not be used for go-live: on prod the
old data is exported first, then migrated. The go-live steps are the runbook in `redesign-plan.md`
(Migration steps); they become their own playbook before go-live.
