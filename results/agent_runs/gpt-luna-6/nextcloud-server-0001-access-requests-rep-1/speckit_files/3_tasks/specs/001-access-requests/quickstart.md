# Quickstart: Validate Access Requests

This guide is for implementation validation on a disposable Nextcloud 36 instance with `files_sharing`, `activity`, and `admin_audit` enabled. Configure a working mail transport for email and a second reachable Nextcloud instance for federated-share scenarios. Use test accounts and files with no production data.

## Prerequisites

- A development checkout with the feature migrations applied and `files_sharing` enabled.
- One item owner, one local requester without access, and one eligible decider with Share permission.
- An ordinary local folder and a folder mounted through group-folder or external storage for exclusion checks.
- A test SMTP/mail catcher and a public requester's email address. For federation checks, a reachable test instance and a host configured in the access-request private federation allowlist if it uses a private address.
- Browser access to both authenticated and private/incognito sessions.

## Automated checks

Run the Files Sharing PHP suite and frontend unit tests from the repository root:

```sh
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests
npm test -- --run apps/files_sharing/src
```

The suite should cover request identity matching, permission presets, replacement of pending requests, conditional first-decision wins, current decider revalidation, share-policy rejection, rule ancestry/matching, token purpose/expiry, throttling, migration schema, and UI request/decision states.

## Local request and ordinary share

1. As the local requester, open `/f/{fileid}` for a live item they cannot access. Confirm the request card shows the specified owner and item details, a 256-pixel thumbnail when available, the three levels, and the optional 1,000-character message field.
2. Submit an Edit request. Confirm the requester sees a pending receipt, the request message does not exceed the limit, and no ordinary share or content access has been created.
3. As the owner and another eligible decider, confirm notification and email identify the requester, requested level, and message. Open the request in Files details and approve at View.
4. Confirm the request is approved, the requester sees the lower granted level, the existing ordinary user share has View permissions, and the other decider's pending notification is dismissed or shown as already answered.
5. Repeat with an existing user share and verify approval upgrades it without a duplicate share. Attempt a share blocked by ordinary policy and verify the request remains pending with a clear failure outcome.

## Public email and federated requesters

1. Open the same item request link in a signed-out browser. Submit an email request and confirm the one-step form requires a name and exactly one identity, then delivers confirmation/status and decider mail.
2. Open an email decision link as an eligible decider while signed out. Verify the GET page does not change state. Submit its confirmation form and confirm an email share is created only after POST; the email requester receives the resulting share link.
3. Repeat with a valid Federated Cloud ID. Approve and verify an ordinary remote share is created and the requester receives email.
4. Repeat from a configured private-network federated host. Confirm verification targets only the configured host, rejects redirects, times out safely, and succeeds without changing instance-wide remote connection settings.
5. Submit 20 public requests from one source IP during a UTC hour and verify they are accepted according to feature policy; the next submission returns a retry time. Verify another IP is not affected.

## Request lifecycle, rules, and administration

1. Submit a request and open its status page from the confirmation email. Confirm state, requested level, notified deciders, and identity as shown to deciders are visible without sign-in. Withdraw while pending and verify notification dismissal. Verify subsequent withdrawal is rejected.
2. Create a group rule and an email-domain rule on a folder. Submit matching and non-matching requests for its descendants and for an item outside the folder. Only matching requests under the configured folder should immediately create View-only ordinary shares; Activity/audit should attribute the rule and creator.
3. Remove each rule as a different eligible decider and verify only future requests return to manual review.
4. In admin settings, disable each category and the master switch, verify the corresponding request flow is unavailable, then restore defaults. Set expiry to one day, create a pending request, advance the test clock or run the expiry job, and confirm it becomes expired and the requester receives email.
5. Review owner/decider Activity and admin audit records for creation, decision, decline, withdrawal, expiry, automatic approval, and rule add/remove. Confirm no capability, raw IP, email, or federated identity is present in metric labels.

## Missing and unsupported targets

Open links for a deleted item, an item in trash, a group-folder item, and an external-storage item. Missing/trash targets must explain that the item no longer exists; unsupported storage targets must direct the requester to the folder administrator. Confirm no request can be submitted for any of these cases.

## Expected outcome

Each valid request reaches an approved, declined, withdrawn, or expired state with requester-visible status and the configured notifications. Approval creates or updates only the matching ordinary share type. No path reports access as granted when the ordinary sharing policy rejects the share.
