# Quickstart: validating Access Requests

Prerequisites: a dev instance on this branch, with `files_sharing` and `notifications` enabled, a working mail setup (for example a local mail catcher), and users `alice` (owner), `bob` (decider with a re-share), `carol` (no access). Details of fields and routes: [data-model.md](./data-model.md), [contracts/](./contracts/).

## Automated checks

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/AccessRequest
NOCOVERAGE=0 ./autotest.sh pgsql apps/files_sharing/tests/AccessRequest
npm run test -- apps/files_sharing/src/components/AccessRequest
build/autoloaderchecker.sh
```

Behat: `build/integration/run.sh` with `access_requests.feature`.

## Manual scenarios

1. **Logged-in request (US1)**: As `carol`, open `/f/<id of alice's file>`. Expect the card, send a View request, see the pending state, withdraw it, and check that the deciders' notification disappears.
2. **Decisions (US2)**: Re-request. As `alice`, approve from the notification. Check the share in her Sharing tab and that `carol` is notified. Repeat using the sidebar Requests section, and have `bob` try to answer afterwards (expect "already answered by alice").
3. **Email decision (US3)**: Open the mail's "Approve" link while logged out and confirm that **no state changes on GET**. Press confirm and check the attribution. Edit the token and check that it is rejected. Open the requester's status link and check that it offers no decision.
4. **Public requester (US4/5)**: Log out, open `/f/<id>`, use "Request access" on login and submit with an email address, then with a Cloud ID. Check the confirmation mail and the status page, and check that the 21st submission within one hour is refused.
5. **Federated lookup (FR-028)**: With `allow_local_remote_servers` false, use a Cloud ID on a private address. Expect the request to succeed with the given name and default avatar, and no error shown.
6. **Raise (US6)**: Give `carol` a View share, request Edit, approve, and check that the same share id now has Edit.
7. **Rules (US7)**: As `alice`, add a group rule on a folder. Request an item inside it as a group member and expect an immediate View share and an Activity entry "approved automatically (rule by alice)". Request with a domain-matching address and check that the link arrives only by mail.
8. **Admin (US8)**: Toggle each setting, check the behaviours listed in US8, and confirm the audit log entries (`admin_audit`).
9. **Cap (FR-015)**: Let `bob` (View + Share only) try to approve Edit and check that it is refused.
10. **Unavailable items (FR-004, scope)**: Open links to a trashed file and a group folder item, and check the messages "no longer exists" and "Ask the folder administrator".
