# Quickstart: Validating Access Requests

## Prerequisites
- Dev instance on this branch with `files_sharing` migrated: `php occ upgrade`.
- Users `owner`, `alice` (no access), `bob` (has Share permission via a share), a configured mail catcher (e.g. mailpit) and `occ config:app:set files_sharing access_requests_enabled --value=1`.
- File shared by `owner`; note its id (`php occ files:scan owner`, then check `/f/{id}`).

## Automated
```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/AccessRequests
npm run test -- apps/files_sharing/src/access-request
cd build/integration && ./run.sh sharing_features/access_requests.feature
build/autoloaderchecker.sh
```

## Manual scenarios (map to spec stories)
1. **US1** As `alice` open `/f/{id}`: card appears; send View request; card shows pending; resubmit leaves one pending request.
2. **US2/US3** Owner and `bob` receive notification + mail. Open the mail button logged out: landing page, press confirm; `alice` gets a user share. Other decider's notification disappears; second attempt shows "Already answered by …". Repeat with decline and "approve as View".
3. **US4** Logged out, open `/f/{id}`→login shows "Request access"; submit with an email, then a Federated Cloud ID (allow a private host via `occ config:app:set files_sharing access_requests_allowed_hosts …`). Check non-allowed internal host is not contacted.
4. **US5** Give `alice` a View share; request Edit from the share entry; approve; share is raised, still one share.
5. **US6** Open status link from the confirmation mail without login; withdraw; notifications vanish. Set expiry to 1 day and run `php occ background-job:execute <ExpireRequestsJob id>`.
6. **US7** Add group rule on a folder; a group member requests an inner file and receives View immediately. Domain rule requires verifying the mailbox first.
7. **Security** Using only the status link, attempt to POST to `decide/…`: must fail. Fetch a decide link with `curl -X GET`: state must not change. Master switch off: pages and endpoints 404, `/f/` behaves as before.

Expected: all activity/audit entries present; every approved request is visible and revocable in the owner's Sharing tab.
