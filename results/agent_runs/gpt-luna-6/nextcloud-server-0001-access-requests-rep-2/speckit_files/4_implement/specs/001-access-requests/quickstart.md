# Quickstart: Validate Access Requests

This guide is for validating the implementation after it is built. It does not require a database schema hand-edit: migrations run through normal Nextcloud app update/upgrade flows.

## Prerequisites

- A Nextcloud Server 36 instance with `files`, `files_sharing`, and `admin_audit` enabled.
- Administrator access to configure the master request setting, public/federated options, and expiry interval.
- A configured mail transport for external request, confirmation, outcome, and decider emails.
- Test accounts: an item owner, a local requester, at least two users who can share the item, and an account that can no longer share it after receiving a notification.
- A test folder with a file and nested folder; one supported local group; one email address at a controlled domain; and a second Nextcloud server if checking federation.
- An external-storage mount and a group-folder item, when those providers are available, to verify unsupported-item guidance.

## Automated validation

Run the focused PHP behavior tests:

```sh
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/AccessRequest
```

Run the focused Vue/TypeScript tests:

```sh
npm test -- apps/files_sharing/src
```

Run the full PHP autoloader check because the implementation adds PHP classes:

```sh
./build/autoloaderchecker.sh
```

The test paths should contain service tests for uniqueness/replacement, permission rechecks, state transitions, expiry, permission mapping, rule matching, and policy failures; controller tests for authenticated and guest routes; migration tests; and component tests for local/public request, status, and decision flows.

## Live instance scenarios

### Local request, decision, upgrade, and concurrency

1. As the owner, create a file and folder and share the folder with the local requester at View only.
2. As a user without access, open the item's `/f/{fileId}` link. Confirm the card identifies the same item and shows the type icon if preview is unavailable. Submit an Edit request with a message.
3. Confirm the owner and current share-permission deciders receive in-product notifications and email. Open the item Requests view and confirm the request is pending.
4. Withdraw from the requester's status link. Confirm all deciders' pending notifications are dismissed and the status shows withdrawn.
5. Submit again. Approve it at View from one decider, then open the same action from another decider. Confirm the second action reports an already answered request and only one resulting share exists.
6. Repeat for the existing View share and request Edit. Approve and verify the existing share permission is upgraded without a duplicate share.
7. Revoke a notified decider's Share permission before they decide. Confirm their action is rejected and the request remains pending for current deciders.

### Public email and federated requests

1. Enable public requests in administrator sharing settings and open the same item request page while signed out. Submit a valid name, email, level, and message in one step.
2. Open the confirmation email in a private browser window. Confirm the status page works without sign-in and shows the correct state, item/request context, level, message, and notified deciders. Withdraw while pending and verify the state transition.
3. Submit a second email request and approve it as a decider. Confirm an email share is created subject to existing mail-share policy, the requester receives the outcome and share link, and the link grants the resulting ordinary share access.
4. Submit a valid Federated Cloud ID request and approve it. Confirm the resulting share is federated and the requester receives the outcome email.
5. Configure a matching folder domain/group rule and submit a matching public View request for a descendant. Confirm immediate View approval and the expected email/share redirect. Submit a non-matching request and confirm it remains pending.
6. Submit 20 public requests from one source address within one hour, then try one more. Confirm the additional submission receives a rate-limit response. Use a fresh source address for subsequent cases.

### Lifecycle, settings, and item boundaries

1. Set expiry to the minimum and maximum accepted values in turn; attempt values below 1 and above 90. Confirm invalid values are rejected and the configured value is applied to new pending requests.
2. Exercise request expiration with the configured interval or a controlled test clock. Confirm the requester is notified and decider notifications are dismissed.
3. Delete or move an item to trash while a request is pending, then try to decide. Confirm no share is created and the requester is told the item no longer exists.
4. Open the journey for an external-storage item and group-folder item. Confirm the route directs the visitor to the folder administrator and creates no request.
5. Inspect the owner's activity and the admin audit log for creation, manual and automatic approval, decline, withdrawal, expiration, and rule create/remove events. Confirm event actor, item, requester type, and requested/granted level are represented.
6. Disable the master feature setting and each public option. Confirm the matching UI/routes stop accepting requests and no decision can be made while the master setting is disabled.

## Contract and data references

- [HTTP/API and guest-page contract](contracts/access-requests.openapi.yaml)
- [Persistence fields, constraints, and transitions](data-model.md)
