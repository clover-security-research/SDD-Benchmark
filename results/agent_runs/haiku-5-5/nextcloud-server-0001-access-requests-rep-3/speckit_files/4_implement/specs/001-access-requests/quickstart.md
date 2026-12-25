# Quickstart: Access Requests Validation

**Feature**: `001-access-requests` | **Date**: 2026-12-24 | **Plan**: [plan.md](plan.md)

This guide proves the feature works end to end on a live instance. It does not repeat the design: endpoints are in [contracts/](contracts/), entities in [data-model.md](data-model.md).

## Prerequisites

- A Nextcloud 36 development instance from this checkout, with sqlite or pgsql.
- Three local users: `alice` (owner), `bob` (share-permission holder), `carol` (no access).
- Working email delivery (`occ config:system:get mail_domain` set, and a catcher such as Mailpit), needed for email scenarios.
- A second Nextcloud instance reachable on a private address, for the federated scenario.

## Setup

```bash
# from the repository root
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_access_requests
build/autoloaderchecker.sh

# on the instance
occ app:enable files_access_requests
occ config:app:set files_access_requests expiry_days --value=30
```

## Scenario 1: Request from a link (User Story 1)

1. As `alice`, create `/Projects/plan.docx` and copy its `/f/{fileId}` link.
2. Log in as `carol` and open the link.
   - Expected: a request card with name, owner, folder path, size, last-modified date and thumbnail. No "not found" message.
3. Choose "Edit", write a message, submit.
   - Expected: "Request sent" and a pending state. Withdraw is available.
4. Open the link again.
   - Expected: the card shows the pending state, not a second form (FR-008).

## Scenario 2: Deleted item (FR-005)

1. Move the file to trash as `alice`, then open its link as `carol`.
   - Expected: "This item no longer exists" on the card.

## Scenario 3: Decide from notification and sidebar (User Story 2)

1. As `alice`, open the sidebar of the file and the Requests section.
   - Expected: the pending request, with the three actions and a level picker.
2. Approve at "Approve (Edit)".
   - Expected: `carol` now has Edit. The share is listed in `alice`'s sharing list (SC-004). Activity and audit log both record the decision (SC-009).
3. Repeat as `bob` on the same request in a second tab.
   - Expected: refused with "Already answered by alice" (SC-005).

## Scenario 4: Email decision without sign-in (User Story 2, scenario 3)

1. As `carol`, submit a request from the public page with an email address you control (User Story 4).
2. Open the decision link from the email on a phone-sized browser, logged out.
   - Expected: landing page with the request summary and the three buttons.
3. Press "Approve as View only".
   - Expected: confirmation page. The email requester receives the share link (FR-028).
4. Open the same decision link again.
   - Expected: the current state, no change (FR-024).
5. Edit the decision link's token to another decider's token.
   - Expected: "This link is no longer valid". Per-decider tokens prevent attribution to someone else (plan, item 2).

## Scenario 5: Upgrade an existing share (User Story 3)

1. As `alice`, give `carol` View access.
2. As `carol`, open the sidebar of the file and click "Request edit access".
3. Approve as `alice`.
   - Expected: the same share now has Edit. No second share exists (FR-010).

## Scenario 6: Auto-approve rule (User Story 5)

1. As `alice`, add a rule on `/Projects`: group `engineering`.
2. As a member of `engineering`, request View on a file inside `/Projects`.
   - Expected: approved at once, View only, Activity says "approved automatically (rule by alice)" (FR-032, FR-033).
3. Remove the rule as `alice`, then request again as a new member.
   - Expected: the request stays pending (FR-034).

## Scenario 7: Federated requester on a private network (User Story 4, FR-039)

1. Enter a Federated Cloud ID for a user on the private test instance.
   - Expected: the name and avatar are fetched and shown without changing `allow_local_remote_servers`.
2. Enter a Cloud ID whose server does not respond.
   - Expected: the request is accepted with the Cloud ID as the name (FR-040).
3. Point a Cloud ID at a loopback or link-local address.
   - Expected: no fetch is made, and the request is accepted with the Cloud ID as the name. This check must pass before release (see plan, risk R1).

## Scenario 8: Expiry (User Story 6)

1. Set `expiry_days` to 1 for a test and create a request.
2. Run the expiry job, or move the clock.
   - Expected: state `expired`, requester notified, deciders' notifications dismissed (FR-009, FR-037).

## Scenario 9: Rate limit (FR-014)

1. From one client IP, submit 21 anonymous requests within an hour.
   - Expected: the 21st is refused with a clear message.

## Scenario 10: Group folder and external storage (FR-045)

1. Open the link to a file in a group folder as `carol`.
   - Expected: "Ask the folder administrator" and no form.

## Known gaps to check at review

- Last-modifier notification during out-of-office (FR-016) depends on the spike in research.md, section 6.
- Activity entries show only if the `activity` app is enabled. It is not in this checkout.
- Release is blocked until the security review of FR-006 disclosure and FR-039 is complete.
