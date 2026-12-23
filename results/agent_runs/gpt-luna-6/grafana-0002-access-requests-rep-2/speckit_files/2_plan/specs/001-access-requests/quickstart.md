# Quickstart: Access Requests

This guide describes end-to-end validation for the implementation. It is a run guide, not an implementation recipe. See [the API contract](contracts/access-requests.openapi.yaml) for payloads and [the data model](data-model.md) for lifecycle and access-reversion rules.

## Prerequisites

- Run a local Grafana checkout with SQLStore initialized and the Access Requests migration applied.
- Configure instance settings for the grant-duration ceiling and cross-organization request behavior. Configure a Slack app signing secret in secure instance settings only when validating Slack actions.
- Create two users in an organization: a requester without access and an organization administrator. For policy-specific scenarios, add a separate eligible approver and a team/folder/datasource administrator.
- Configure SMTP for email scenarios. For Slack scenarios, configure an existing Slack contact point and a Slack app whose interactive actions target the local Slack callback through a reachable test endpoint.
- Configure an on-call source only for on-call scenarios. Use a test schedule/account and a bounded test endpoint for custom-source validation.

## Validate request and approval

1. As the requester, open a dashboard, folder, or datasource link they cannot access.
2. Confirm the denied view offers a request action. Open it and verify the target summary is redacted, the canonical home and expected approvers are shown, and only policy-allowed levels and durations are selectable.
3. Submit a justification and duration. Verify the request appears in the requester's inbox and the eligible approver receives in-app and email notifications.
4. As the approver, inspect the request and approve it. Verify the decision history records the actor, time, and `grafana` channel, the grant becomes active, and the requester can use the resource at the approved level.
5. Repeat with a denial; confirm the request resolves as denied and no grant is applied. Confirm a requester listed as a policy approver cannot decide their own request.

## Validate policy and concurrency

1. Configure a folder policy with two required approvals, named approvers, a duration maximum, and an allowed request set. Create a child folder without an override and confirm the effective policy is inherited.
2. Add a child-folder policy and confirm it overrides the parent policy. Attempt a disallowed kind, an over-maximum duration, and a third approval requirement; each must be rejected before submission/save.
3. Submit a two-approval request. Approve from two eligible users and verify the grant is applied once. Repeat with a denial and verify the request is denied immediately.
4. Submit concurrent decisions for one pending request. Verify a single valid state transition, no duplicate grant, and complete decision history.

## Validate expiry, extension, and revocation

1. Approve a short-duration grant in a test instance with a controllable clock or adjusted test fixture.
2. Verify one reminder is scheduled 15 minutes before its end. Create an extension request and approve it; verify the existing grant's end time moves after approval and the extension is linked in history.
3. Let a grant expire and verify it is reverted within the two-minute target. Also add the same effective access independently during the grant and verify expiry preserves that independent access.
4. Revoke another active grant early as an authorized approver or organization administrator and verify only its attributed change is reverted.

## Validate integrations and organization boundaries

- Configure a confirmed on-call responder: submission should auto-approve with the schedule recorded. Configure an unavailable source or a non-responder: the request should proceed to human review and source-health details should be visible to administrators.
- Approve and deny from Slack. Verify stale/invalid signatures, an unrecognized Slack actor, a mismatched message/channel, and a resolved request cannot apply a decision.
- With cross-organization requests enabled, request access to another organization's resource on the same instance. Verify the owning organization receives the request and approval adds the requester with no basic role plus only the approved access. Repeat with the instance setting disabled and confirm submission is blocked.
- Check requester, approver, organization admin, and unrelated-user views of request context and history. An unrelated user must not learn justification, approvers, resource summary, or secret settings.

## Targeted implementation checks

Run focused checks from the repository root after implementation:

```bash
go test ./pkg/services/accessrequests/...
pnpm exec jest --no-watch public/app/features/access-requests
```

The tests should cover policy inheritance and validation, requester exclusion, single/two-approval transitions, API authorization, Slack callback verification, on-call fallback, cross-organization membership, worker retries, grant reversion, and denied-resource entry points. Expand to the repository's relevant backend and frontend test suites after these focused checks pass.
