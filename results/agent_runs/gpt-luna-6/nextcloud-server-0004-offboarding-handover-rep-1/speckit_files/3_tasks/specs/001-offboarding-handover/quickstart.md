# Quickstart: Validate Offboarding and Handover

This guide is for implementation validation after the app and its integration points are available. Use a disposable Nextcloud instance with synthetic accounts and data; do not run destructive cutoff scenarios against production data.

## Prerequisites

- Nextcloud Server 36 checkout with PHP 8.3, configured database, and a working background-job runner.
- Offboarding app enabled with its migrations applied.
- Three synthetic accounts: an enabled leaver, enabled successor, and user outside the leaver's groups. Add an administrator and a subadmin who controls only one test group.
- Synthetic files including nested folders, a marked personal folder, a deleted file, an older file version, user/group/public shares, a note, and an incoming share from both an in-group and out-of-group user.
- HR test connector pointed at a controlled HTTPS callback receiver. Store the one-time secret securely. Use a non-production callback host allowed by the instance's egress policy.

## Automated Validation

Run from the repository root after implementation:

```sh
NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding/tests
npm test -- apps/offboarding/src
npm run build
```

Run the live-instance scenarios below in addition to the automated suite. Review [data-model.md](data-model.md) for persistence/state invariants and [contracts/ocs-api.md](contracts/ocs-api.md) plus [contracts/hr-webhook.md](contracts/hr-webhook.md) for HTTP behavior.

## Live-Instance Scenarios

1. **Create and update a plan**: As a subadmin, create a future-dated plan for a user in the managed group with a different enabled successor. Confirm the cutoff uses instance timezone and defaults to 18:00, both people receive notices, and the successor sees the read-only preview. Create the plan a second time and confirm only one open plan exists. Attempt the same operation for an unrelated leaver and confirm the request reveals no plan data.
2. **Check roles and private data**: As successor and administrator, confirm personal folder names/content are hidden while count and size are visible. As leaver, mark/unmark nested folders, add/update a folder note, and export one archive. Confirm the successor sees notes in matching folders and cannot write/delete preview items. Test the preview in Files list, relevant public/embedded contexts, deleted items, and versions.
3. **Check collaboration transfer**: Share a preview item with a test colleague before cutoff. After cutoff, confirm the share resolves to the corresponding transferred item. Include user/group/mail/federated/public share fixtures and record unsupported or invalid outcomes distinctly.
4. **Exercise cutoff and retry**: Create a plan due today in the disposable instance. Confirm the leaver is disabled; sessions, app passwords and remembered logins are rejected; devices receive wipe requests; marked personal data and versions are absent from both successor content and deleted files; remaining files appear under the dated handover folder; groups/subadmin roles transfer except `admin`; and the open-ended replacement message is active. Inject a controlled failure at one cutoff step, verify later steps stay pending, then retry and confirm earlier completed effects are not duplicated.
5. **Verify completion report**: Confirm the creator and successor receive in-app/email notifications. Open the authorized report, print/save as PDF, and verify it includes every required count/category/retry without exposing personal folder names. Confirm an unauthorized account cannot open the report route.
6. **Verify HR authentication/idempotency**: In setup, submit an unsigned valid event and confirm it is preview-only and cannot mutate a plan. Submit a valid signed event and confirm the connector becomes live and a plan is created/updated. Replay the same event ID and confirm no second mutation or callback event. Try absent, altered, invalid and older-than-five-minute signatures; all are rejected. Test zero and multiple email matches and confirm they are visible as unmatched without applying a plan.
7. **Verify HR lifecycle and callbacks**: Pause a connector and confirm new events are not processed; rotate the secret and confirm the old secret stops working; cancel/update before cutoff and confirm plan state follows. Make the callback receiver fail, confirm attempts/backoff persist, then poll and confirm HR sees the latest callback result and plan status. Verify callback HTTPS/egress restrictions.
8. **Verify audit and cancellation boundaries**: Review audit entries for creation, edit, cancellation, cutoff start, every step result/retry, connector pause/rotation and state changes. Cancel a future plan and confirm it never runs. Once cutoff starts, confirm edits/cancellation are denied and only an authorized administrator can retry a failed plan.

## Expected Outcomes

- Every management and data route enforces object-level authorization before loading protected details or executing side effects.
- A unique open-plan invariant and HR event idempotency hold under duplicate requests.
- Cutoff makes durable ordered progress, stops on first failure, and resumes safely.
- Reports account for the required handover categories, and every private folder name/content remains hidden from roles other than the leaver.
- Live tests confirm actual Nextcloud Files, sharing, device, group and DAV behavior; mocked unit tests alone are insufficient for those integrations.
