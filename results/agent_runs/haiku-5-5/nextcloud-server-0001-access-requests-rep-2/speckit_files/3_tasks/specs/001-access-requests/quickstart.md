# Quickstart: Validating Access Requests

**Feature**: 001-access-requests | **Date**: 2026-12-24 | **Plan**: [plan.md](plan.md)

This guide proves the feature works end to end. It refers to the contracts and data model rather than
repeating them. Implementation detail belongs in `tasks.md`.

## 1. Prerequisites

- A checkout of this repository on the feature branch, with PHP 8.3, Node.js and Composer available.
- A Nextcloud 36 development instance from this checkout. SQLite is enough for most checks; PostgreSQL
  is needed for the decision-race test (R7).
- Users: `owner` (has files), `colleague` (will be given Share permission), `viewer` (will be given View
  share), `stranger` (no shares), and a group `Course A` with `colleague` as a member.
- Mail: `sharebymail` and mail delivery configured so emails can be read (a local mail catcher is enough).
- A second Nextcloud instance reachable as `remote.example` for federated checks (the private-network
  case needs it on a private address).
- An item in a folder `Shared` owned by `owner`, shared with `colleague` (Share permission) and
  `viewer` (View). A file `trashed.txt` put in the trashbin. A group folder or external storage mount
  for the group-folder check (FR-006).

## 2. Setup

```bash
# from the repository root
composer install
npm ci
npm run build
php occ app:enable files_sharing
php occ app:enable sharebymail
php occ app:enable federatedfilesharing
php occ upgrade   # applies the access request table migration
```

Confirm settings and defaults:

```bash
php occ config:app:get files_sharing access_requests_enabled     # expect: true
php occ config:app:get files_sharing access_requests_expiry_days # expect: 30
```

## 3. Automated checks

```bash
# new PHP files must be registered with the autoloader
build/autoloaderchecker.sh

# PHP unit and integration tests for the feature
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/AccessRequest
NOCOVERAGE=0 ./autotest.sh pgsql apps/files_sharing/tests/AccessRequest

# frontend unit tests and lint
npm test
npm run lint
npm run stylelint
```

Expected: all pass. Any failing test in `apps/files_sharing/tests/AccessRequest` blocks the change.

## 4. Scenarios

Each scenario lists the spec reference it proves, the steps, and the expected result.

### S1. Request card from a link (US1, FR-001, FR-002, FR-007–FR-009, FR-012)

1. As `stranger`, open `/f/{id}` for an item in `Shared`.
2. Expect: request card with name, type icon, owner display name and avatar, folder path, size,
   last-modified date and a thumbnail. No "not found" text.
3. Choose "Edit", add a message, press "Request access".
4. Expect: "Request sent", card shows a pending state.
5. Confirm `stranger` has no access (the file does not appear in their Files).

### S2. Withdraw (US1 scenario 3, FR-033)

1. Withdraw the request from the card.
2. Expect: state withdrawn, deciders' notifications dismissed, the decision link in the decider email
   shows "no longer open" and changes nothing.

### S3. Missing or trashed items (FR-005)

1. Open `/f/{id}` for `trashed.txt` (in trash) and for an unused ID.
2. Expect: "This item no longer exists" on both the card and the public page, and no request form.

### S4. Group folder or external storage (FR-006)

1. Open `/f/{id}` for an item inside the group folder or external mount.
2. Expect: "Ask the folder administrator" and no request form.

### S5. Decide from the sidebar (US2 scenario 3, FR-019, FR-017)

1. As `owner`, open the item's sidebar. Expect a Requests section with the pending request.
2. The level picker defaults to "Edit" and offers View and Edit.
3. Approve as View. Expect the requester's share to be View, and the share in `owner`'s Sharing tab.

### S6. Decide from email while signed out (US2 scenarios 1–2, FR-018, SC-003)

1. As `colleague`, open the decider email on a phone-sized window, signed out.
2. Press "Approve (Edit)". Expect a confirmation page, then after the POST, "Approved", and the
   requester receives the share.
3. Edit the `d` parameter in the URL (set another UID) and submit. Expect refusal and no change (FR-018).

### S7. First decision wins (US2 scenario 4, FR-020, edge case)

1. Create a request. Open the same email link as `owner` and `colleague`.
2. `owner` approves. Then `colleague` submits. Expect `Already answered by owner`, no second share.
3. Optional (PostgreSQL): submit both decisions from two sessions at the same moment. Exactly one share
   is created.

### S8. Lost permission (US2 scenario 5, FR-021)

1. Remove `colleague`'s Share permission. Open a pending decision link for `colleague`.
2. Expect refusal, no change.

### S9. Public request with email (US3, FR-003, FR-004, FR-011, FR-013)

1. Sign out. Open `/f/{id}`, follow "Don't have an account here? Request access".
2. Enter name and email, pick a level, submit. Expect "Request sent" and a confirmation email with a
   status link.
3. Open the status link signed out. Expect state, level, notified deciders, requester name, avatar and
   message.
4. As `owner`, approve. Expect an email share at the approved level and the decision email with the
   link (US3 scenario 4).

### S10. Federated request (US3 scenario 3 and 5, FR-011, FR-025, FR-026, SC-007)

1. On the public page, enter a name and a Federated Cloud ID in the form `user@remote.example`.
2. Expect a malformed ID to be rejected with a message (try `user remote`).
3. Submit a valid ID. Expect the display name and avatar stored with the request (FR-025).
4. With `remote.example` on a private address and the allowlist empty, expect the lookup refused and
   the request still accepted with the typed name and a default avatar (A-11).
5. Add `remote.example` to the allowlist. Expect the lookup to succeed without
   `allow_local_remote_servers`. Confirm that another private host is still refused.
6. Approve. Expect a federated share for the Cloud ID at the approved level.

### S11. Upgrade an existing share (US4, FR-010)

1. As `viewer` (View share), open the item and request Edit from the share entry.
2. Approve as Edit. Expect the existing share to be Edit and the total number of `viewer` shares on the
   item unchanged.
3. Request Edit again. Expect "You already have this access" and no request.

### S12. Auto-approve rules (US5, FR-027–FR-031)

1. As `owner`, add a group rule for `Course A` on the folder `Shared`.
2. As `colleague` (member of `Course A`), request Edit on a file in the folder. Expect automatic approval
   at View, Activity text "approved automatically (rule by owner)", and a View-only share.
3. Add a domain rule `valmont-legal.com`. Submit a public request from `Someone@Valmont-Legal.COM`.
   Expect the visitor to be taken straight to the item, and an email with the same link.
4. Remove the rule. Repeat. Expect a normal pending request.

### S13. Second request replaces the first (FR-009, edge case)

1. As `stranger`, request View, then request Edit.
2. Expect the first to be superseded and deciders to see only the second.

### S14. Expiry (US6 scenario 4, FR-032)

1. Set `access_requests_expiry_days` to 1 and create a request. Move its expiry into the past in the test
   database, then run the background job.
2. Expect state expired and the requester emailed.

### S15. Out-of-office fallback (FR-015)

1. Set `owner` out of office. Create a request on a file last edited by `colleague`.
2. Expect `colleague` to receive the decider notification as well as `owner`.

### S16. Master switch and channels (US7, FR-038, FR-039)

1. Turn `access_requests_enabled` off. Open `/f/{id}` for an item `stranger` cannot see.
2. Expect the normal "not found" page, and no card or public page.
3. Turn it on, then turn the guests channel off. Expect no public request form for new visitors.

### S17. Activity and audit (US7 scenario 3, FR-036)

1. Run S1, S5 and S12 once each.
2. Expect matching entries in the owner's and deciders' Activity and in the admin audit log, with
   requester type, identifier, file, level, decider and resulting share.

### S18. Public rate limit (FR-013, SC-008)

1. From one IP, submit 21 public requests within an hour.
2. Expect the 21st refused with a message to try again later.

## 5. Sign-off checklist for the contributor

- [ ] Sections 3 and 4 run on a live instance, with the outcomes above.
- [ ] Results recorded in the PR description, with the Assisted-by trailer on commits and an AI-use
      disclosure in the PR (AGENTS.md).
- [ ] Security team has reviewed R6 (decider links), R11 (private-network lookups) and R13 (rate limits, A-5).
