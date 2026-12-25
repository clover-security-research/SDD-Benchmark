# Quickstart: Validate Access Requests

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/) | **Data model**: [data-model.md](./data-model.md)

This is a run guide. It lists how to set up a test instance and the scenarios that prove the feature works end to end. Implementation details belong in `tasks.md` and the implementation phase.

## Prerequisites

- A Nextcloud checkout of this repository (`36.0.0 dev`), with the feature branch checked out.
- A local development instance (`php occ` available) with at least SQLite. Test PostgreSQL before merge.
- Test accounts: `owner`, `decider` (member of group `legal`), `viewer` (has a View-only share), `stranger` (no access).
- An email transport that catches mail (for example `mailpit` or the instance's mail log) so emails can be opened.
- A second Nextcloud instance reachable from the first, for the federated scenario. A private-network address is needed to validate SC-007.

## Setup commands

```bash
# Install and enable the feature (master switch on by default in this release)
php occ app:enable files_sharing
php occ config:app:get files_sharing access_requests_enabled        # expect: yes

# Expiry bounds (FR-043): 1 to 90 days, default 30
php occ config:app:set files_sharing access_requests_expiry_days --value=30

# Background jobs: run the expiry job once for the expiry scenario
php occ background-job:list | grep ExpireAccessRequests

# Test data
php occ user:add --display-name="Lukas" owner
php occ user:add decider && php occ group:add legal && php occ group:adduser legal decider
php occ user:add viewer && php occ user:add stranger
```

Create `private.txt` in the owner's files and a folder `Projects/2026` containing `plan.docx`. Note the file ID of `plan.docx` (`php occ files:scan` is not needed; read it from the Files UI).

## Scenario 1: Logged-in request from `/f/` (US1)

1. Log in as `stranger`. Open `/index.php/f/{fileId}` for `plan.docx`.
2. **Expect**: a request card, not "file not found". It shows the name, type icon, owner, folder path `Projects/2026`, size, last-modified date, and a thumbnail (FR-002).
3. Choose "Edit", write a message, and send.
4. **Expect**: confirmation and a pending state. `stranger` has no access yet (FR-011).
5. Withdraw the request from the card. **Expect**: status becomes `withdrawn` (FR-012).

## Scenario 2: Decide from notifications and sidebar (US2)

1. Log in as `owner` in another browser. Repeat Scenario 1 as `stranger` to create a pending request at Edit.
2. **Expect**: the owner and `decider` (who holds Share permission) each get a notification and an email with three actions (FR-029, FR-030).
3. As `owner`, open the file's sidebar and the **Requests** section. Choose a level below Edit (for example View). **Expect**: the level picker offers levels up to the requested one (FR-022).
4. Approve. **Expect**: a share exists in the owner's Sharing tab at the approved level (FR-024, FR-025). `stranger` opens the file at that level on the first try (SC-004).
5. As `decider`, check the notification. **Expect**: it is dismissed and the email now says "Already answered by Lukas" (US2 scenario 4).
6. Remove `decider` from group `legal` or remove their Share permission, then open a second pending request as `decider`. **Expect**: the decision is refused (US2 scenario 6, FR-020).

## Scenario 3: Email decision without login (US2, SC-003)

1. Create a pending request as `stranger`.
2. Open the decider's email in a browser with no Nextcloud session (private window).
3. Click "Approve as View only" and confirm on the page. **Expect**: the request is approved at View and the page shows the result (FR-027, FR-030).
4. Open the same email link again. **Expect**: the page shows the current status and no action (Edge Cases).

## Scenario 4: Logged-out requester without an account (US3)

1. Log out. Open `/index.php/f/{fileId}`. **Expect**: login page with "Don't have an account here? Request access" (FR-003).
2. Select it. **Expect**: public request page with the same card (FR-004).
3. Submit with name, an email address, level View, and a message. **Expect**: "Request sent" and a confirmation email with the status link (FR-031).
4. Open the status link in a logged-out browser. **Expect**: state pending, notified deciders listed by name, and the "as deciders see it" view (US5, FR-034).
5. Have an owner approve. **Expect**: the requester receives an email share that opens the item (US3 scenario 5).
6. Submit 21 requests from one address within an hour. **Expect**: the 21st is refused with a retry message (FR-016).

## Scenario 5: Federated Cloud ID (US3, SC-007)

1. Submit with `user@other-server` where `other-server` is a reachable Nextcloud. **Expect**: the requester's display name and avatar appear to deciders (FR-018).
2. Submit with a malformed ID (for example `no-at-sign`). **Expect**: refused with a format message before any lookup (FR-017).
3. Submit with an address that does not answer as Nextcloud. **Expect**: refused with "the server could not be reached" and no request created (US3 scenario 4).
4. Point the test at a private-network Nextcloud with `allow_local_remote_servers` left at `false`. **Expect**: the lookup works (SC-007). This scenario is only valid after the security review is complete (R-6). Before that, it must stay disabled by its switch.
5. Approve. **Expect**: a federated share is created at the approved level (US3 scenario 6).

## Scenario 6: Upgrade an existing share (US4)

1. Share `plan.docx` with `viewer` at View.
2. As `viewer`, open the sidebar entry for their share and choose **Request edit access** at Edit.
3. Approve as the owner. **Expect**: the same single share now has Edit permission, and no second share exists (FR-014).
4. Remove the share while the upgrade is pending. **Expect**: the request is no longer approvable and shows as not applicable (US4 scenario 3).

## Scenario 7: Status, expiry and withdrawal (US5)

1. Create a request and withdraw it from the status page. **Expect**: `withdrawn`, and no decision is possible (US5 scenario 2).
2. Set expiry to 1 day in a test environment, back-date a pending request, then run the expiry job: `php occ background-job:execute <jobId>`. **Expect**: status `expired`, requester notified by email (FR-015, US5 scenario 3).

## Scenario 8: Auto-approve rules (US6)

1. As `owner`, open the Requests section of folder `Projects/2026`, add a rule for group `legal`, then add rule `example.org` (domain). **Expect**: both listed under Requests → Rules (FR-039).
2. As `decider` (in `legal`), request View of `plan.docx`. **Expect**: approved at View immediately, no decider action, and the activity names the rule and its creator (FR-037).
3. As a logged-out visitor, request View with an address at `example.org`. **Expect**: the page opens the item in the same tab and the link is also emailed (FR-038).
4. As `viewer`, who already has View, request View. **Expect**: no duplicate share; the user is taken to the item (FR-040).
5. Remove the group rule as another decider. **Expect**: later requests from `legal` members are not approved automatically (US6 scenario 4).

## Scenario 9: Refusals (US edge cases, SC-008)

1. Open the `/f/` link for a file in trash. **Expect**: "This item no longer exists" and no request (FR-005).
2. Open a file on external storage. **Expect**: "Ask the folder administrator" and no request (FR-006).
3. Disable `access_requests_enabled` (`php occ config:app:set files_sharing access_requests_enabled --value=no`). **Expect**: pending requests still visible, new requests refused, no new emails (Edge Cases).

## Audit and activity checks (SC-005)

- Owner's activity stream shows each request, approval, auto-approval, decline, withdrawal and expiry (FR-044). The Activity app must be enabled to see the stream.
- `admin_audit` log contains an entry for each event with requester type and ID, file ID and path, level, decider and share ID (FR-045).

## Build and test commands

```bash
# New PHP files: check autoloader (AGENTS.md)
build/autoloaderchecker.sh

# Unit and integration tests for the feature
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/unit/AccessRequest
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/AccessRequestControllerTest.php
NOCOVERAGE=0 ./autotest.sh pgsql apps/files_sharing/tests/unit/AccessRequest

# Static analysis
build/psalm-checker.sh
```

Frontend tests and the Playwright specs for the sidebar and public pages are run as described in the tasks for their PRs.

## Expected outcomes summary

| Scenario | Requirement covered |
|---|---|
| 1 | US1, FR-001, FR-002, FR-010, FR-011, FR-012 |
| 2 | US2, FR-019 to FR-025, FR-028, FR-029, FR-030 |
| 3 | US2, FR-027, SC-003 |
| 4 | US3, FR-003 to FR-005, FR-016, FR-031 to FR-034 |
| 5 | US3, FR-017, FR-018, SC-007 |
| 6 | US4, FR-014 |
| 7 | US5, FR-015 |
| 8 | US6, FR-035 to FR-041 |
| 9 | SC-008, Edge Cases |
