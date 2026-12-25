# Quickstart: Validating Access Requests

Prerequisites: a dev instance (`occ maintenance:install`), apps `files`, `files_sharing`, `notifications`, `activity`, `admin_audit` enabled, a mail catcher (e.g. mailpit) configured as SMTP, users `alice` (owner), `bob` (no access), `carol` (group member), a second server for federation (optional).

## 1. Automated tests

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/AccessRequest
NOCOVERAGE=0 ./autotest.sh pgsql apps/files_sharing/tests/Controller
npm run test -- apps/files_sharing/src
./build/autoloaderchecker.sh
```

Behat: `build/integration/run.sh sharing_features/access_requests.feature`.

## 2. Manual scenarios (map to spec stories)

1. **US1** Log in as `bob`, open `/f/<alice file id>`: card appears; send View request; pending state; withdraw. Trashed/unknown ID → "This item no longer exists".
2. **US2/US3** Re-request; check notification and mail for `alice`; from the mail open "Approve" while logged out: confirm page shows requester/item/level, DB unchanged until confirm; confirm → share exists in Alice's Sharing tab. Edit `level=` in the URL to exceed the request → capped. Use the requester's status link on the decide URL → rejected.
3. **US4** Logged out, open `/f/<id>` → login page shows "Request access" → public form; submit with email, then Federated Cloud ID; approve both and check share types. Verify path is not shown anonymously.
4. **US4 federated safety** Add a trusted CIDR in admin settings; request from a host inside it succeeds; from an unlisted private host no outgoing connection (check access log) and the request is still accepted.
5. **US5/US6** Status page content; expiry via `occ background-job:execute <ExpireAccessRequestsJob id>` after shortening expiry; View-share user clicks "Request edit access", approve, one share raised.
6. **US7** Add group and domain rules; verify View-only grant, verification requirement, `valmont-legal.com.evil.example` not matching, creator losing Share stops rule.
7. **US8** Toggle each admin setting; with master switch off `/f/` behaves as before; check Activity and audit log for the lifecycle.
8. **Concurrency** Fire two approve POSTs in parallel: exactly one 200, one 409.

Security review of credential, SSRF and access-control code must be done by the human contributor before submission.
