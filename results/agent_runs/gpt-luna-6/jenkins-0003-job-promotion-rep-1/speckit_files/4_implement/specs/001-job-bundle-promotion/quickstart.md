# Quickstart: Validate Job Bundle Promotion

This guide describes the implemented server-side CLI and Stapler entry points. Run against disposable Jenkins controllers with non-production jobs and credentials.

## Prerequisites

- Build Jenkins core with the repository's supported JDK and Maven configuration.
- Install a folder provider that implements `PromotionContainer` to enable folder-scoped settings, nested destination creation, and folder UI controls. Jenkins root supports top-level item creation through its normal item API.
- For linked promotion, configure HTTPS root URLs on both controllers, compare controller IDs and public key fingerprints, accept the invitation as a source administrator, approve source roots, and complete the destination link.
- Use a disposable source job with a recognized `Secret` configuration field, a credential ID, and any plugin or label references needed by the scenario.

## Build and tests

The feature task list does not contain dedicated test tasks. Build core with:

```bash
mvn -pl core -DskipTests package
```

The scenarios below are the feature's manual integration checks. A full Jenkins test harness and two HTTPS controllers are needed for linked transfer, approval refresh, and rollback scenarios.

## CLI commands

Server-side CLI commands use the authenticated Jenkins CLI identity and Jenkins item permissions. Bundle bytes stream through CLI stdin/stdout; redirect the client-side output to a local file.

| Command | Usage | Behavior |
|---|---|---|
| `promotion-export` | `promotion-export ITEM -o - [--passphrase-stdin]` | Exports a readable manifest and item configs. Recognized secrets are moved into an AES-GCM envelope. Passphrase input is read as the first stdin line without echo; bundle bytes stream to stdout. |
| `promotion-inspect` | `promotion-inspect -` | Validates archive size, paths, manifest integrity, and item digests, then prints redacted item metadata from bundle bytes streamed on stdin. |
| `promotion-import` | `promotion-import - DESTINATION [--passphrase-stdin] [--apply] [--preview-only]` | Defaults to preview only. `--apply` applies an unprotected preview or opens an approval request for a protected destination. With `--passphrase-stdin`, stdin begins with the passphrase line followed by bundle bytes. |
| `promotion-request-list` | `promotion-request-list [DESTINATION] [--state OPEN|APPROVED|APPLYING|APPLIED|EXPIRED]` | Lists requests only when the caller can configure their destination. |
| `promotion-request-refresh` | `promotion-request-refresh REQUEST_ID` | Refreshes an open linked request as its requester, retaining the selected source paths and producing a new preview. |
| `promotion-request-approve` | `promotion-request-approve REQUEST_ID` | Approves and applies as a different user with destination configure permission. Linked content and selected paths are rechecked before apply. |

No command accepts a user identity override, source user credentials, or a permission bypass option.

## HTTP entry points

The controller identity and linked transfer endpoints are served beneath the Jenkins context path:

- `GET /promotion/v1/identity`
- `GET /promotion/v1/links/{linkId}/items?path=...`
- `POST /promotion/v1/links/{linkId}/exports` with a JSON `items` array
- `POST /promotion/v1/preview?destinationContainer=...` with a multipart `bundle` part and optional `passphrase` field (or a raw bundle body)
- `POST /promotion/v1/apply?destinationContainer=...&previewId=...`
- `POST /promotion/v1/imports?destinationContainer=...&apply=true` with a multipart `bundle` part and optional `passphrase` field
- `GET /promotion/v1/history?itemName=...`
- `GET /promotion/v1/requestList?destinationContainer=...`, `POST /promotion/v1/requestRefresh?requestId=...`, and `POST /promotion/v1/requestApprove?destinationContainer=...&requestId=...`
- `GET /promotion/v1/handoff?link=...&path=...` to start a source-side handoff in a destination session

Pairing management is available under `/promotion-link`: `identity`, `invitation`, `accept`, `complete`, `list`, `test`, `edit`, `revoke`, and `remove`. Mutating browser operations require POST and Jenkins crumb protection. HTTP authentication, authorization, and redaction are shared with the service layer.

## Scenarios

### Export and update an existing item

1. Create a job with a recognized secret field and a credential ID on the source. Give the destination job an existing build, next build number, and workspace.
2. Run `promotion-export ITEM -o - --passphrase-stdin > bundle.zip`, supplying the passphrase on stdin. Pipe `bundle.zip` to `promotion-inspect -`.
3. Stream `bundle.zip` to `promotion-import - DESTINATION --apply --passphrase-stdin`, prefixing stdin with the passphrase line.
4. Verify the preview reports `CREATE`, `UPDATE`, or `UNCHANGED`, masks configuration differences, and reports credential, plugin, and label findings.
5. Confirm the existing item is updated in place and its destination runtime data remains intact. Search the archive, preview, output, and logs for readable secret text.

### Import nested content

1. Export a folder tree that includes nested jobs and an item the exporter cannot inspect.
2. Import it into a folder-capable destination that already contains an unrelated item.
3. Confirm the export is marked partial, included paths are retained, destination-only items remain, and a folder provider's native creation path is used.

### Promote from a linked controller

1. Create an invitation from the destination folder's Promotion links action.
2. On the source, compare identities, accept the invitation as an administrator, and set approved source roots.
3. Complete the pairing on the destination using the accepted source identity, credential, and approved roots.
4. Browse the source from the destination Promotion action and preview/apply as a destination-only user.
5. Try an unapproved source path, a revoked link, an HTTP URL, and a wrong identity. Each must fail before destination mutation.

### Protect a destination and approve a request

1. Enable second-person approval on a folder that implements `PromotionContainer`.
2. Import a bundle or use a linked handoff. Confirm the operation opens a request and does not mutate items.
3. Refresh an open linked request as the requester. Attempt self-approval, then approve and apply as a different user with folder configure permission.
4. Change source content before approval and confirm the request returns to OPEN and requires a refreshed preview. Expired requests cannot be approved or applied.

### Check rollback and history

1. Exercise a multi-item create/update where a later item fails validation or creation.
2. Verify prior updates are restored and created items are removed where rollback succeeds.
3. Complete a successful apply and open Promotion history as a user with item read permission. Confirm an unauthorized user cannot retrieve it.

## Limits and safe failures

The configured default bundle limit is 200 MiB, general staging retention is 24 hours, and request expiry is seven days. A protected request keeps its encrypted snapshot through the request expiry. Archives reject unsafe paths, duplicate entries, undeclared files, unsupported versions, malformed manifests, integrity mismatches, and expanded data beyond the configured bound. Linked calls use fixed endpoints, configured Jenkins proxy behavior, HTTPS validation, bounded timeouts and responses, and do not follow redirects. Errors returned to callers omit configuration XML and secret values.
