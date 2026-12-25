# Quickstart: validating Legal Hold and eDiscovery

Prerequisites: a dev instance (SQLite is fine), a checkout of this branch, `notifications` app enabled, a working mail setup or `occ config:system:set mail_smtpmode --value=null`; users `admin`, `ediscovery` (in group `legal`), `tom`, `priya` (guest), `jdoe`, `silent1`.

1. **Enable and delegate**
   `occ app:enable legal_hold`; as admin, Administration settings → Delegation: give group `legal` the "Legal hold & eDiscovery" section. Expect `occ legal-hold:cases` to list nothing and exit 0.
2. **Case and team (US1)**: as `ediscovery` create a case, add `tom` and `priya`; compare case lists as each user, an unrelated manager and admin. Ordinary user `jdoe` creating a case is refused.
3. **Preservation (US2)**: add `jdoe` as notified custodian; as `jdoe` delete one file, overwrite another, empty trash; run `occ trashbin:expire` and `occ versions:expire`. In the viewer, every file opens from its preserved copy and `occ legal-hold:held-accounts` shows preserved bytes. `jdoe`'s quota display is unchanged.
4. **Notices (US3)**: `jdoe` gets a notification and email within a minute (`occ background-job:worker 'OC\BackgroundJob\TimedJob'` if cron is not running) and can acknowledge. Add `silent1` silently and walk notifications, mail, activity, Files tags, storage usage and trash emptying: nothing should indicate a hold.
5. **Search, viewer, tags (US5, US6)**: search both custodians with date and text filters; open an item by `files:jdoe:<id>`; try a reference for a non-custodian (refused, logged); tag Responsive.
6. **Export (US7)**: export Responsive and a pasted list including a malformed line and a non-custodian reference; unzip and check layout, `loadfile.csv` checksums (`sha256sum`) and `unresolved.csv`. Create a file named `=cmd|' /C calc'!A0` and confirm the cell is prefixed with `'`.
7. **Delivery (US8)**: point a WebDAV destination at a local stub server; unapproved → blocked with reason; approve on-prem as admin → delivered; make the stub return 500 and confirm retries and final status.
8. **Release (US4)**: remove `jdoe`, run `occ background-job:execute <PreservationCleanupJob id>`; expiry resumes and preserved copies disappear. Close the case; it is read-only and the log remains.
9. **Automated**: `NOCOVERAGE=0 ./autotest.sh sqlite apps/legal_hold/tests`, plus `apps/files_trashbin/tests` and `apps/files_versions/tests` for the veto events; `build/autoloaderchecker.sh` after adding PHP files.

Contracts: [rest-api](contracts/rest-api.md), [cli](contracts/cli.md), [item-reference](contracts/item-reference.md), [export-format](contracts/export-format.md). Data: [data-model](data-model.md).
