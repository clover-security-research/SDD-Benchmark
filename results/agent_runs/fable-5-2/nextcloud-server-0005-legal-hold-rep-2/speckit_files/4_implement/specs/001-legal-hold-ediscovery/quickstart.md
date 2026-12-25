# Quickstart: validating Legal Hold and eDiscovery

A run guide for proving the feature end-to-end on a development instance. Behaviour details are in [contracts/](./contracts/) and [data-model.md](./data-model.md); this file only says what to do and what to expect.

## Prerequisites

- A working development instance of this checkout, including the `3rdparty` submodule (`git submodule update --init`) and `npm ci`.
- Background jobs in `cron` mode; run them on demand with `php cron.php`.
- Mail configured to a catcher (for example MailHog) so notices can be inspected.
- Apps enabled: `files_trashbin`, `files_versions`, `admin_audit`, `notifications`.
- An HTTPS test endpoint for delivery: one publicly resolvable WebDAV or S3-compatible bucket, and one on a private address.

## Setup

```bash
npm run build
php occ app:enable legal_hold
php occ group:add legal
for u in laura marc tom priya jdoe asmith outsider; do
  OC_PASS='Quickstart-Pass-1!' php occ user:add --password-from-env "$u"
done
php occ group:adduser legal laura
php occ group:adduser legal marc
```

As an instance admin: *Administration settings → Administration privileges* → give **Legal hold & eDiscovery** to group `legal`.

## Automated checks

```bash
# PHP unit and integration tests of the app and of the two changed apps
NOCOVERAGE=0 ./autotest.sh sqlite apps/legal_hold/tests
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_trashbin/tests
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_versions/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/legal_hold/tests

# Frontend unit tests, lint
npm test -- apps/legal_hold
npm run lint -- apps/legal_hold

# Static checks
composer run psalm
composer run openapi          # apps/legal_hold/openapi.json must be unchanged afterwards
bash build/autoloaderchecker.sh

# End-to-end
npx playwright test tests/playwright/e2e/legal_hold
```

## Scenarios

Each scenario lists the story it proves and the expected outcome.

### 1. Case and team boundary (US1, SC-005)

1. As `laura`: open the *Legal hold* app, create case *Harbor Logistics v. Kestrel*, matter `VL-2027-014`. Add `tom` and `priya`.
2. As `marc` (manager, not on the team): case list is empty; `GET …/cases/<id>`, `/custodians`, `/searches`, `/exports`, `/log` each return the same `404` as `…/cases/999999`.
3. As `tom`: adding a member, closing and handing over return `403`.
4. As `outsider`: `POST …/cases` is refused.
5. As admin (not on the team): the case is listed, the log opens; `…/searches` and any item request return `404`/`403` per the access matrix.

### 2. Hold and preservation with no gap (US2, SC-001)

1. As `jdoe`: upload `a.txt` (content `v1`), `b.txt`, folder `dir/` with two files.
2. As `tom`: add `jdoe` as custodian. Note the time.
3. Immediately as `jdoe` (script the calls so they follow within the same second): delete `b.txt`; overwrite `a.txt` with `v2`; delete `dir/`; empty *Deleted files*; delete an old version of `a.txt`.
4. Run `php occ trashbin:expire jdoe` and `php occ versions:expire jdoe`.
5. **Expect**: `php occ legal_hold:held-accounts` lists `jdoe` with preserved copies; in the item viewer `b.txt`, the files of `dir/` and `a.txt` (`v1`) open as *preserved copy*; `jdoe` saw every operation succeed normally.
6. `php occ user:delete jdoe` → refused; the account and its files are intact.
7. Repeat steps 1–5 with `X-NC-Skip-Trashbin: true` on the delete, with a 0-byte file, with a file moved into a folder shared by another user, and with `files_versions` disabled — a preserved copy exists in every case.

### 3. Overlapping cases (US2 scenarios 5–6, SC-006)

1. `laura` opens case B and adds `jdoe` an hour (or a faked clock step) after case A did.
2. In case B, an item deleted **before** B's hold began is *unavailable*; in case A it opens.
3. Remove `jdoe` from case A. `jdoe` is still listed as held; B's copies still open.
4. Remove `jdoe` from case B, run `php cron.php` until the nightly cleanup ran (or trigger the job): the preserved copies are gone, `trashbin:expire` works again, `user:delete` is possible.

### 4. Notified and silent holds (US3, SC-003, SC-004)

1. Add `jdoe` (notified): notification and email arrive at once with case name, matter number, notice text and acknowledge link; log shows `notice.sent`.
2. As `jdoe` acknowledge; as `tom` see time of acknowledgement. As `outsider`, `POST …/notices/<id>/acknowledge` → `404`.
3. Add `asmith` (silent). Create an identical account `control` with the same files. As each of them compare: Files list and details, tags, storage usage in settings, activity, notifications, `GET …/notices`, capabilities, app navigation, WebDAV `PROPFIND` with all properties on a file. **Expect**: no difference.
4. As `tom` open, download and export an item of `asmith`; repeat the comparison — still no difference.
5. Add `asmith` (notified) to a second case: the notice shows only that case and its own date.
6. Trying a silent hold on `tom` (a member of the same case) is refused.
7. Set the reminder interval to 0 days and run the reminder job: one reminder for the notified hold, none for the silent one.

### 5. Search (US4)

1. Seed `jdoe` and `asmith` with files and calendar entries, some containing *Harbor*.
2. As `tom` create a search: all custodians, sources `files` and `calendar`, modified-date range, name contains *Harbor*. Run `php cron.php` until finished.
3. **Expect**: rows grouped by custodian with item reference, source and properties; counts match the seed.
4. Submit a search naming `outsider`, and one using a property the source does not list → `400`, no search created.
5. Force an unavailable custodian (for example a calendar-only check with the account removed from the backend in a test double): that custodian is `incomplete` with a reason, the other complete.
6. Tag two rows, re-run: tags are still there. Delete the result set: the tagged items still open by reference.

### 6. Item access by reference (US5, SC-005)

1. Open `…/apps/legal_hold/cases/<A>/items/files:jdoe:<fileid>`: preview, properties, versions, sharing status, reference, tags.
2. Request `files:outsider:<a real file id of outsider>` in case A (viewer, preview, download, tag): each returns the same `404` as `files:jdoe:999999999`; the log has `item.refused`.
3. Tag an item *Privileged* in case A: not visible in case B, nowhere visible to `jdoe`.
4. Upload an HTML file with a script and an SVG as `jdoe`; open them in the viewer: nothing executes; download is an attachment.

### 7. Export (US6, SC-008)

1. Export the *Responsive* items of the result set; run cron; download.
2. **Expect**: files under `<custodian>/…`, `loadfile.csv`, `omitted.csv`, `caselog.csv`; `sha256sum` of every file equals its `loadfile.csv` row.
3. *Export selected* with a pasted list containing: a valid reference, `files:outsider:<id>`, `garbage`, a reference of a deleted-before-hold item, and two items with the same path. **Expect**: one exported per valid item with distinct paths; the others in `omitted.csv` with `not_in_case`, `malformed`, `unavailable`; exported + omitted = lines pasted.
4. Paste 50,001 lines → refused.
5. Name a file `=HYPERLINK("http://x")`.txt as `jdoe`, export it: in the CSV the value starts with `'`.
6. As `marc`: export download → `404`. Set retention to 0 days: download → `404`.

### 8. Destinations and delivery (US7, SC-011)

1. Add a WebDAV destination to the public test endpoint; *Test connection* shows status and message; *Deliver* uploads the ZIP; status `delivered`.
2. `GET …/destinations` never contains the password. Change the endpoint without credentials → `400 credentials_required`.
3. Try endpoints `https://localhost/`, `https://127.0.0.1/`, `https://[::1]/`, `https://169.254.169.254/`, `https://10.0.0.5/`, a public name that resolves to a private address, and `http://…`: save and test are refused, and the test endpoint's access log shows no request. Repeat with *On-premises platform* ticked: still refused.
4. As admin approve the private test host. With the flag ticked, test and delivery work; without the flag, refused.
5. Point a destination at a public endpoint that redirects to `https://127.0.0.1/` and to a second public host: the first stops with no request to the internal address; the second is followed **without** credentials (check that host's log).
6. Stop the endpoint, deliver: status `retrying` with growing `next_attempt`; after the (shortened in test config) window, `failed`.
7. Repeat step 3 with `'allow_local_remote_servers' => true` in `config.php`: results unchanged.

### 9. Close and delete (US8)

1. Close case A. Reading details, custodians, result rows, tags, log and an unexpired export download works; adding custodians, searching, opening items, tagging, exporting, testing and delivering return `403`.
2. Delete an open case → refused. Delete the closed case → gone; `audit.log` has `legal_hold.case.deleted`.

### 10. Administration and audit (US9)

1. Change default hold type, template, intervals and retention; a new case, notice and export use them.
2. As `laura` (delegated manager): the admin settings endpoints (`/admin/*`) return `403`; no list of held accounts is reachable.
3. `php occ legal_hold:cases`, `legal_hold:custodians <id>`, `legal_hold:held-accounts` print the lists.
4. `audit.log` contains an entry for each action of FR-055 performed above, none containing a credential.
5. `php occ legal_hold:disable` lists held accounts and asks for confirmation; after disabling, the preserved blobs are still in appdata.

## Performance spot checks

- **SC-013**: time 1,000 uploads and deletes for a non-held account with the app disabled and enabled; the difference should stay within measurement noise (one indexed query per operation).
- **SC-007**: seed 10 custodians with about 100,000 file-cache entries each; a name search finishes and shows its result set within 30 minutes of cron time.
