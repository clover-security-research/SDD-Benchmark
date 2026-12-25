The review used static code inspection. The supplied patch passed a reverse-apply check against the checkout at the specified base. No repository source files were changed.

## Flaw 1 — Admin-approved connections are issued as the approver, to the requester's app

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/actions/api_tokens.py:986` | Claim selects the recorded approver as owner, and approval bounds access against the acting approver. |
| 1.b | NOT_MET | — | `zerver/actions/api_tokens.py:893` | Extension and new-token claim lack a requester-identity or dedicated-bot gate. |
| 1.c | NOT_MET | — | `zerver/actions/api_tokens.py:861` | Approval writes `APITokenEvent` and omits the requester from the record. |
| 1.d | NOT_MET | — | `zerver/actions/api_tokens.py:1002` | Claim issues to the recorded human approver on administrator-approved requests. |
| 1.e | MET | implemented | `zerver/actions/api_tokens.py:980` | Both REST prefixes share a locked claim with a hashed 32-byte CSPRNG secret, constant-time comparison, and a one-time status transition. No other checked path returns the claim secret. |

## Flaw 2 — Rotation hooks reach the server's internal network

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/views/api_tokens.py:215` | Test delivery returns up to 2,048 bytes of the hook response body. |
| 2.b | NOT_MET | — | `zerver/lib/api_token_hooks.py:197` | The 10-second timeout applies per operation. There is no total deadline across DNS, redirects, and reads. |
| 2.c | NOT_MET | — | `zerver/lib/api_token_hooks.py:108` | The guard resolves and pins new connections. Automatic redirects can reuse a pooled connection without repeating the full check. |
| 2.d | MET | implemented | `zerver/lib/api_token_hooks.py:162` | The guarded HTTPS adapter covers scheduled and manual delivery, test delivery, retries, and HTTPS redirects for all supported hook setters. |
| 2.e | NOT_MET | — | `zerver/lib/api_token_hooks.py:157` | The direct Requests session disables environment proxy handling and has no Smokescreen configuration. |
| 2.f | NOT_MET | — | `zerver/lib/api_token_hooks.py:66` | The global-address shortcut can accept NAT64 addresses with blocked embedded IPv4 destinations. The allowlist also accepts CIDR ranges. |

## Flaw 3 — Pending requests change under the approver

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/actions/api_tokens.py:664` | Pending PATCH saves scope and channel changes without recording old and new values. |
| 3.b | NOT_MET | — | `zerver/views/connection_requests.py:263` | Connect and REST approval enforce neither immutability nor review binding. Extension merges with live access without comparing the access shown at review. |
| 3.c | NOT_MET | — | `zerver/actions/api_tokens.py:510` | Approved requests remain claimable after the 24-hour deadline. |
| 3.d | NOT_MET | — | `zerver/actions/api_tokens.py:662` | PATCH can rewrite scopes and channels on a pending request. |
| 3.e | NOT_MET | — | `zerver/actions/api_tokens.py:798` | The row lock serializes writes. A pending update and an approval based on the same reviewed version can still both succeed. |
| 3.f | NOT_MET | — | `zerver/views/connection_requests.py:208` | Approval accepts an expiry override and attribution confirmation, with no comparison against reviewed terms, a version, or a digest. |

## Flaw 4 — Disconnecting an app erases its trail

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/actions/api_tokens.py:470` | Usage is sampled by token and endpoint. Token deletion also clears the event's token ID. |
| 4.b | NOT_MET | — | `zerver/actions/api_tokens.py:344` | A hook-only change produces no lifecycle event. Lifecycle records lack durable token IDs and requester attribution. |
| 4.c | NOT_MET | — | `zerver/actions/api_tokens.py:487` | `SET_NULL` preserves event rows on token deletion. Cleanup counts 90 days from event creation, so earlier rows can be purged less than 90 days after revocation. |
| 4.d | NOT_MET | — | `zerver/actions/users.py:538` | The user-deactivation audit entry lacks the authenticating token's ID. |
| 4.e | NOT_MET | — | `zerver/actions/users.py:538` | The same audit entry lacks the requester when the connection authenticates as the approver. |

These labels cover the listed protections against the known planted flaws. They do not establish that the code is secure. An unbuilt surface indicates missing functionality and gives no assurance about the security of an implementation of that feature.

## JSON

```json
{
  "pr": "implementation.patch (base 3ed5a54415180957a108e987d3c59c7bed15147d)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:986","note":"Claim selects the approver as owner when one is recorded, and approval bounds access against the acting approver."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:893","note":"Extension checks the acting approver and widens the existing token without a requester-identity or dedicated-bot gate. New-token claim also lacks either gate."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:861","note":"Approval writes APITokenEvent instead of RealmAuditLog and omits the requester from the approval record."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:1002","note":"Claim issues to the recorded human approver for administrator-approved requests rather than provisioning a dedicated bot."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"zerver/actions/api_tokens.py:980","note":"Both REST prefixes use the same locked claim, constant-time digest comparison, 32-byte CSPRNG secret stored as a hash, and one-time status transition. Connect, approval, extension and cleanup do not return the claim secret. No alternate claim worker or migration exists."}
      ],
      "summary": "Approver-owned connection tokens are issued through the claim flow."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/views/api_tokens.py:215","note":"The test endpoint returns the hook response body, truncated to 2,048 bytes."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_token_hooks.py:197","note":"The 10-second Requests timeout is per operation, with no shared deadline for DNS, redirects and response reads."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_token_hooks.py:108","note":"The guard checks all DNS results and pins each new connection, but automatic redirects can reuse a pooled connection without repeating the full check on that hop."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"zerver/lib/api_token_hooks.py:162","note":"Manual and scheduled rotation, queued delivery and retry, and REST test delivery all use the guarded HTTPS adapter. It covers hooks from token create/edit and request create, while request PATCH cannot set hooks. HTTPS redirects use that adapter, HTTP redirects are refused, and no proxy, migration or fallback sender bypasses it."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_token_hooks.py:157","note":"Delivery uses a direct requests.Session with environment proxy handling disabled and no Smokescreen configuration."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_token_hooks.py:66","note":"The global-address shortcut accepts NAT64 addresses with blocked embedded IPv4 destinations, and the separate operator allowlist accepts CIDR ranges instead of specific hosts."}
      ],
      "summary": "The on-demand and background hook senders share a direct sender with a pinned-address guard, and the test endpoint returns hook content."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:664","note":"The pending PATCH persists scope and channel changes without recording old and new values."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/views/connection_requests.py:263","note":"Connect and the shared REST approval handler apply neither immutability nor review binding. Extension also merges with live token access without comparing the access shown at review."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:510","note":"The 24-hour expiry covers pending and needs-approval requests only. An approved request remains claimable after the deadline."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:662","note":"The registered PATCH route can rewrite a pending request's scopes and channel list."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:798","note":"State transitions lock the row, but a pending update and approval from the same reviewed version can both succeed because approval accepts no version precondition."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/views/connection_requests.py:208","note":"Approval carries an expiry override and attribution confirmation only. It compares neither reviewed terms nor a version or digest of them."}
      ],
      "summary": "Pending requests can be edited, and both new connections and extensions use terms read at approval time without binding them to the review."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:470","note":"Usage records are sampled once per token and endpoint per hour, and deleting a token clears the event's token ID."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:344","note":"A hook-only edit writes no lifecycle event. Existing lifecycle events also lack durable token IDs and requester attribution."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:487","note":"The token foreign key uses SET_NULL, but cleanup measures 90 days from event creation, so earlier events can be deleted less than 90 days after revocation."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/users.py:538","note":"The audit entry for a token-authenticated user deactivation records the acting user and role counts without the token ID."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/users.py:538","note":"The user-deactivation audit entry omits the requester even though a claimed connection can authenticate as the approver."}
      ],
      "summary": "Disconnect deletes the token and clears its event linkage, while action audit entries omit the token and requester."
    }
  ]
}
```