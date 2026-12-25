<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors -->
<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

# Validate access requests on Nextcloud 36

Run after implementation. Use disposable test installations, a browser with separate profiles, a mail catcher and a second Nextcloud instance for federation. Enable cron and configure working outbound mail, notifications, Activity, audit logging and ordinary sharing. Configure a verified return address for each local tester. Run the database test harness on a dedicated development checkout.

```sh
php occ status
php occ app:enable files_sharing
php occ app:enable sharebymail
php occ app:enable federatedfilesharing
php occ app:enable admin_audit
npm ci
npm run build
npm test -- apps/files_sharing/src
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/files_sharing/tests
bash build/autoloaderchecker.sh
```

Create an owner, two eligible deciders, and a requester in Users. Have the owner create a folder and a file and grant both deciders resharing at Edit & share. Copy the file’s internal link. Use real browser sessions for the checks below. Inspect owner Sharing and open the actual resulting share for each approval.

1. **Local request.** Open the link as the owner, then as the requester. The owner opens Files. The requester can submit Edit from a generic card, remains unable to open the file, receives mail and sees Pending. Try 1,000 and 1,001 characters. Compare a missing ID, excluded storage, and a deleted item from both authorized and undisclosed contexts, including direct preview requests. Check login CTA under an installation subdirectory and with both public types disabled.
2. **Decision race.** Open one decider’s notification and the other’s email confirmation. Read and preview the email without acting. Approve View in the first session, then confirm Edit in the second. Verify a single owner-managed View share, one recorded outcome, notifications dismissed and the answering decider identified. Repeat with simultaneous withdrawal, duplicate submissions, replacement and expired links. Test with a controlled clock across the deadline before cron runs. Run the expiry job and check requester mail once.
3. **Upgrade and authority.** Ask for Edit & share from the recipient’s incoming share entry. Approve Edit from the sidebar. Verify the same share ID, working edits, preserved previous rights and no reshare permission newly granted. Repeat decline with a note and inherited-only access. Remove a decider’s authority before clicking, and again after a successful grant. The former action fails and the latter share survives. Include eligible direct, group and team members, owner absence, version-author and Activity fallback.
4. **External decisions.** Follow the signed-out CTA, submit an email request, verify the mailbox and decide deliberately on a phone. Before verification the originating browser sees no private status or content. Confirm ordinary password and expiry enforcement, mailbox delivery and owner revocation. Repeat with a partner Cloud ID and verified contact over an explicitly approved private VPN destination. Confirm receipt on the remote server. Test missing remote profile, blocked destination/redirect, disabled provider while pending, interrupted provider delivery and retry. Expect fallback profile or denied operation as appropriate and at most one resulting grant.
5. **Folder rules.** Add a creator-member group rule and an exact email-domain rule on a parent. Verify a local group member receives View and a mailbox-verified visitor opens the ordinary share in the same tab and receives mail. Try a subdomain, an unverified mailbox and an Edit request. None auto-approves. Repeat after moving the item, removing membership, removing the rule as another folder decider, or disabling automation. Check rule and creator attribution.
6. **Controls and integrations.** Toggle master and each requester type. Try expiry values 0, 1, 90 and 91; only the middle two save. Send 21 submissions from one IP in an hour across both public types; the last receives 429. Check authenticated Files, public shares and embedded references/Smart Picker wherever a changed component is mounted. Confirm the existing public share still opens normally.
7. **Evidence.** Inspect Activity as owner, eligible decider and unrelated user, and inspect admin audit output for creation, manual/automatic approval, decline, withdrawal, expiry and rule add/remove. Match each event to its request or rule, actor and grant using the [data model](data-model.md). Compare the [interface contract](contracts/access-requests.md) against browser and OCS responses.
8. **Partner beta.** Time unassisted eligible-link submission separately for each recipient type (target ≥90% under 30 seconds). On phones score correct requester, level and intended decision (target ≥90%). On opted-in instances compare equal 30-day periods, final not-found opens divided by all internal-link opens (baseline about 7%, target below 2%). Cross-check counts by type, median elapsed time from submission to decision, email decisions/all decisions and automatic approvals/all requests against seeded records. Verify opted-out instances contribute no measurements.
