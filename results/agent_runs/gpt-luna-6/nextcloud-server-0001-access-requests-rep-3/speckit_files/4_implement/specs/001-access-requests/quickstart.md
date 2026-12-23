# Quickstart: Access Requests

This is the implementation-time validation guide for the feature. It does not replace behavior tests or live-instance validation required by the repository. See [data-model.md](data-model.md) for persistence and state rules and [contracts/access-requests.md](contracts/access-requests.md) for route payloads and expected errors.

## Prerequisites

- A Nextcloud Server 36 development instance with Files and File sharing enabled, a working background job runner, and configured email for public email requester/decider scenarios.
- Two local users: `owner` and `requester`; a local group containing a test requester; and a third user to act as an additional decider.
- A file and a folder stored on supported local storage. Also prepare an item in trash and, where available, test items in group-folder and external storage contexts.
- A second Nextcloud instance reachable via a public Federated Cloud ID for federated requester validation. Private and local remote hosts remain blocked by Nextcloud's global remote-host validator.
- Feature settings enabled by default, with access request expiry set to 30 days. Test email/federated settings against their corresponding sharing configuration.

## Automated checks

Run the focused suites after installing the repository's PHP and Node dependencies:

```sh
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests
npm test -- apps/files_sharing/src apps/files/src
```

Repeat the PHP service, migration, and state-transition integration cases against each database engine covered by the change. The feature's high-risk cases include duplicate concurrent submissions, simultaneous decisions, permission revocation before action, expiry, and policy-rejected share creation.

## Live-instance scenarios

### 1. Local requester and item-link entry

1. As `owner`, create a file and a folder and keep their `/f/{fileid}` links.
2. As `requester` without access, open each link while signed in. Confirm the request card shows item details, owner, path, size, modified time, and a preview no larger than 256×256 pixels when available; otherwise confirm a MIME type icon appears.
3. Submit View, Edit, and Edit & share requests with a message at the 1,000-character boundary. Confirm a single pending request, confirmation, status link, and decider notification.
4. Replace the pending request with a new level/message. Confirm the new request is current and the old status link reports superseded.
5. Withdraw a pending request through its status link. Confirm the state becomes withdrawn and pending decider notifications are dismissed.
6. Repeat with an item in trash and an unsupported group-folder/external-storage item. Confirm no request is accepted and the page gives the specified unavailable/admin guidance without stale item details.

### 2. Decider actions and share semantics

1. Submit fresh requests for each level. As an eligible decider, inspect the item request section and confirm requester identity/message and item details.
2. Approve one at the requested level, one at a lower level, and decline another with and without a note. Confirm only the approved level is granted and the requester sees the terminal result.
3. For each approval, inspect the ordinary share in the existing share UI: files receive read/update for Edit; folders receive read/update/create/delete; Edit & share includes share permission. Confirm instance sharing restrictions still apply.
4. Give `requester` a View share, submit an Edit upgrade from the share entry, approve it, and confirm the same share ID is raised with no duplicate share.
5. Create a request with multiple deciders. Submit two decisions concurrently and verify one terminal result/share only; the other action returns conflict. Revoke a decider's permission before a fresh decision and confirm that decider is rejected.
6. Click a decider email link. Confirm GET only opens an action confirmation; POST performs the action without sign-in. Verify the same permission recheck, single-use token, and stale-state conflict behavior.

### 3. Public requester types and automatic rules

1. Open `/access-requests/item/{fileId}` signed out. Follow the sign-in link and confirm the same item context returns after login; separately submit as an email requester and confirm name/email validation, confirmation, and a private status URL without signing in.
2. Repeat with a valid Federated Cloud ID and confirm returned identity/avatar data where available.
3. Approve each request. Confirm an ordinary email share is sent with its link for the email requester and an ordinary federated share is created for the federated requester, subject to configured policies.
4. Add a group rule and an exact email-domain rule to a folder as a decider. Submit a matching local View request and matching email View request; confirm immediate View share and automatic-approval activity. Confirm a nonmatching request follows the manual flow and an Edit request is never auto-approved above View.
5. Remove a rule as a different current folder decider. Confirm later matching requests require manual review.
6. Confirm private and local remote hosts are rejected by the global remote-host validator. The feature does not add an allowlist or bypass for these destinations.

### 4. Expiry, controls, abuse limits, history, and metrics

1. Configure expiry at the minimum and maximum supported values and reject values outside 1–90 days. Set a pending request's expiry into the past in the test fixture, run the expiry job, and confirm one expiry transition and requester notification. Run the job again and confirm no duplicate notification.
2. Disable the master request setting, then email requests, federated requests, and automatic rules separately. Confirm each disabled path rejects submission/rule use; confirm local request behavior follows the master setting.
3. Submit 20 public requests from one test client address in an hour and confirm acceptance through the limit; the next submission returns 429 and creates no request. Verify the configured trusted proxy address is used.
4. Review requester and decider activity feeds and administrator audit logs for create/replacement, decision, automatic approval, withdrawal, expiry, and rule changes. Check that identifiers, level, decider, and resulting share are recorded as required, and tokens are absent.
5. Enable aggregate usage measures and confirm request counts are grouped only by requester type and outcome, with no user, email, file, token, request, or IP labels. Disable opt-in collection and confirm the exporter reports no collected values.
6. Confirm missing/trash item links do not reveal stale details or accept requests. A dedicated `/f/` not-found metric is not currently exposed.

## Implemented API routes

- Public form and submission: `GET` and `POST /access-requests/item/{fileId}`.
- Bearer status and withdrawal: `GET /access-requests/status/{token}` and `POST /access-requests/status/{token}/withdraw`.
- Email decision confirmation and one-use action: `GET` and `POST /access-requests/actions/{token}`.
- Authenticated OCS routes: `/ocs/v2.php/apps/files_sharing/api/v1/access-requests` for item info, list, create, read, decision, and withdrawal; `/access-requests/rules` for rule management; `/access-requests/settings/expiry` for expiry configuration.

## Current implementation boundaries

- Request item cards inline a generated preview capped at 256×256 pixels when available and do not cache that preview; unsupported files and folders use a MIME type icon.
- Decider snapshots include the owner and direct users from the share access list. Team/group expansion and the out-of-office last-modifier fallback are not implemented.
- Federation uses normal `IRemoteHostValidator` policy, so private-network trust is not configurable for this feature.
- OpenMetrics currently exposes aggregate count gauges by requester type and request outcome. Action channel, decision-duration, and `/f/` not-found measurements are not implemented.
- Validate the available runtime behavior on a live Server 36 instance. No live instance is included in this development workspace.
