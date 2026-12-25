# Quickstart: Validating Legal Hold and eDiscovery

Run on a dev instance. Data-model and API details are in [data-model.md](data-model.md) and [contracts/](contracts/).

## Prerequisites

- Working checkout with a dev instance (SQLite is enough). `files_trashbin`, `files_versions`, `notifications` and `dav` enabled.
- Users: `admin`, `laura` (in group `legal`), `tom`, `priya` (guest), `jdoe` (custodian), `quiet` (silent custodian).

## 1. Enable and delegate

```bash
php occ app:enable legal_hold
```

In Administration settings → Delegation, give group `legal` the *Legal hold & eDiscovery* section. Expect: `laura` sees the app, `tom` does not.

## 2. Case and custodians (US1, US2)

1. As `laura`: create a case, add `tom` and `priya`, add `jdoe` (notified) and `quiet` (silent).
2. Expect: the case is listed for laura, tom, priya and admin only. `jdoe` receives a notification and an email. `quiet` sees nothing.
3. As `jdoe`: delete a file, overwrite another, empty the deleted files. Expect: all content is retrievable as preserved copies from the case, and `php occ legal-hold:held` lists `jdoe` and `quiet`.
4. As `quiet`: confirm nothing visible (notifications, activity, Files, quota).

## 3. Search, review, export (US3–US5)

1. Run a search on files and calendars with a date and text filter. Expect a result set grouped by custodian with references like `files:jdoe:<id>`.
2. Open `/apps/legal_hold/cases/<id>/items/<ref>`, tag *Responsive*, download. Delete the file as `jdoe` and reopen: the preserved copy is shown.
3. Export by tag, download the ZIP and check `loadfile.csv` SHA-256 values against the natives and that `caselog.csv` is present. Paste a list with a malformed ref and a ref of a non-custodian: both are in the report and not exported.

## 4. Destinations (US6)

Create a WebDAV destination pointing at a local WebDAV server. Expect refusal while unapproved. Add the host in admin settings and mark the destination *On-premises platform*, then Test connection and Deliver succeed. Make it fail to see retries and the last response message.

## 5. Close and release (US7)

Put `jdoe` in a second case, close the first (still held, nothing purged), close the second, then run:

```bash
php occ background-job:execute <PurgeReleased job id>
```

Expect copies gone, trash and version expiry resumed, and the case log intact.

## 6. Automated checks

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/legal_hold/tests
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_trashbin/tests
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_versions/tests
bash build/autoloaderchecker.sh
composer run psalm
```
