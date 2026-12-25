<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors -->
<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

# Validate access requests on Nextcloud 36

Run this guide after implementation. Use a disposable development checkout with submodules, PHP 8.3+, the repository's Composer dependencies, Node 24 and npm dependencies installed. Prepare separate installed instances for live acceptance and an approved federation partner, HTTPS, working cron, mail capture, Activity and notifications. Configure users with distinct deliverable mailboxes, including the reviewer on a phone.

## Automated checks

From the repository root, run the following in the test checkout. Configure the PostgreSQL test service before the second database run.

```sh
git submodule update --init --recursive
composer install
npm ci
bash build/autoloaderchecker.sh
NOCOVERAGE=0 ./autotest.sh sqlite ../apps/files_sharing/tests
NOCOVERAGE=0 ./autotest.sh pgsql ../apps/files_sharing/tests
npm test -- apps/files_sharing/src
(cd build/integration && bash run.sh sharing_features)
```

Extend and run the changed provider, settings, Files and core suites as well. Run competing decision/withdrawal/replacement/expiry transactions on independent database connections. Assert one winner, at most one grant, coherent notifications and no grant after rollback. Simulate mail retries and ambiguous remote delivery, checking the stable provider ID. The Behat runner changes instance rate-limit and networking settings. Use separate, normally protected instances for the live cases below.

## Live acceptance

On the live instance, use `php occ status` and `php occ app:list` to confirm the version and providers. Enable files_sharing, sharebymail, federatedfilesharing and admin_audit. In Sharing settings confirm defaults for requests and rules, provider-derived external switches and 30 days. Configure mail delivery and send a test email. Create a personal folder and file as Owner. Give Reviewer Share access and give Reader View on a separate file. Copy the numeric internal links from Files.

| Exercise | Expected evidence |
|---|---|
| Open the link as Owner, as a signed-out visitor and as a local user without access. Also open an unknown ID. Try a disclosed card with no thumbnail. | Owner reaches the item. Signed-out visitor sees the external option when enabled. Generic cards disclose no existence, thumbnail or path. Authorized fields and fallback icon render correctly. |
| Request Edit locally with a message. Check both recipients' mail and notifications, pending status and withdrawal control. Approve as View on a phone, then answer from Files as the other decider. | One owner-managed View share. Later reviewer sees who answered. Both pending notifications disappear, requester sees the decision, owner can revoke. |
| Submit a replacement, then try the previous status and email actions. Decline the current request with a note, request again and withdraw. Open status and decision links without confirming. | Previous actions are stale. Status shows the note or withdrawn state. Opening a link makes no change. No grant is created. |
| As Reader request Edit & share from the existing entry. Approve Edit. Repeat with inherited group View. Remove Reviewer’s Share permission. | Existing direct share ID survives. Group access is unchanged, personal upgrade grants only the additional effective access. Owner retains control and access survives reviewer removal. |
| Submit once by email, once as a partner Cloud ID. Confirm each identity and approve. Repeat with missing profile and unverifiable delivery. | Ordinary email/federated grants reach intended users. Profile fallback renders. Unverified delivery receives guidance and no access. Private partner succeeds with the global network protections active. |
| Add group and exact-domain rules to the folder. Request a nested item as a group member, a verified domain mailbox and an unrelated visitor. Also request Edit, move an item away and remove a rule. | Only eligible View requests auto-approve. Verified browser opens its email share in the same tab and receives mail. A new browser needs mailbox proof. Removal affects future approvals. Inspect rule/creator attribution. |
| Exercise absence, group/team overlap, removal of Share, transfer of ownership, trash, unsupported mounts and disabled outgoing providers. Test expiry at the deadline with a fixture clock and again after cron. Submit 21 public requests from one IP in an hour. | Distinct eligible deciders only, fresh policy checks, unavailable context only where authorized, zero invalid grants. Expiry informs the requester and clears actions. Submission 21 is throttled. |
| Inspect Activity, admin audit and opt-in report after each outcome. Toggle telemetry off and repeat. | Events show expected actor, item, level and grant where applicable. Off-period activity contributes no telemetry. Totals, decision median and channel fractions agree with the known fixture. |

Use the [contract](contracts/access-requests.md) for response and authorization assertions and the [data model](data-model.md) for state and permission assertions. Include tests for 1,000 versus 1,001 characters, expiry bounds 1 and 90, out-of-range settings, passwords, share expiry and recipient-specific policy.

For beta sign-off, time first attempts separately for local, email and partner participants (90% within 30 seconds in each group). Observe phone decisions across mail, notification and Files (90% complete unaided and explain the grant). Verify all grants and non-grant outcomes and all matching verified View rules. Compare opted-in 30-day not-found proportions against the approximately 7% baseline and below-2% target. Record missing baseline coverage separately. The human contributor repeats the live checks before submission.
