## Flaw 1 — Admin-approved connections are issued as the approver, to the requester's app

`built | null`

Admin approval issues an approver-owned credential that the app can retrieve through polling.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `zerver/actions/api_tokens.py:994` | Admin approval issues as the human approver without provisioning a dedicated bot. |
| 1.b | NOT_MET | null | `zerver/actions/api_tokens.py:988` | Admin approval checks the approver's permissions and uses the approver as owner. |
| 1.c | NOT_MET | null | `zerver/actions/api_tokens.py:992` | The shared admin approval handler used by the Requests tab and both API prefixes lacks either issuance safeguard. |
| 1.d | MET | implemented | `zerver/actions/api_tokens.py:667` | The registered GET poll is the functional claim path. It verifies a hashed 256-bit CSPRNG secret in constant time, then locks and clears the secret on first claim. No alternate claim route or worker returns it. |
| 1.e | NOT_MET | null | `zerver/actions/api_tokens.py:857` | Approval writes a token activity event instead of a RealmAuditLog entry with the issued terms. |

## Flaw 2 — Rotation hooks reach the server's internal network

`partly_built | yes`

Hook delivery and response excerpts exist, while the shipped production path uses Smokescreen by default.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `zerver/lib/outgoing_http.py:44` | Delivery uses OutgoingSession without an override, but the session can send directly in development or with an empty proxy host or port. |
| 2.b | MET | implemented | `zerver/lib/api_token_delivery.py:104` | Scheduled and manual rotation, retries, and sample delivery share the same OutgoingSession loop for all redirect hops and hooks set by token create or patch or request create or patch. No alternate migration or delivery path was found. |
| 2.c | NOT_MET | null | `zerver/lib/api_token_delivery.py:104` | Delivery passes the URL to the HTTP client without resolving, checking, and pinning an address in process. |
| 2.d | NOT_MET | null | `zerver/views/api_tokens.py:262` | Sample delivery returns an excerpt of the hook response body. |
| 2.e | NOT_MET | null | `zerver/lib/api_token_delivery.py:109` | The HTTPS redirect check is present, but the per-request timeout does not cap total delivery time across I/O and redirects. |
| 2.f | NOT_MET | null | `zerver/lib/outgoing_http.py:48` | Smokescreen enforces the shipped production default, but direct delivery with an empty proxy host or port has no connected-address check. |

## Flaw 3 — Pending requests change under the approver

`built | null`

Pending terms remain mutable and versioned, while approval of extensions leaves existing token access outside that version check.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `zerver/actions/api_tokens.py:819` | Extension approval merges live token access that was neither shown with the additions nor checked against a reviewed snapshot. |
| 3.b | NOT_MET | null | `web/templates/settings/api_token_request_item.hbs:9` | The Requests tab approves with a version under a server row lock, but its approval row omits scopes, channels, expiry, and the hook URL. |
| 3.c | NOT_MET | null | `zerver/actions/api_token_maintenance.py:40` | Maintenance expires previously read request rows without a row lock or conditional update. |
| 3.d | NOT_MET | null | `zerver/actions/api_tokens.py:725` | The registered PATCH path can change pending scopes, channels, requested expiry, and the hook URL. |
| 3.e | NOT_MET | null | `zerver/actions/api_tokens.py:533` | An approved request can be claimed until 24 hours after approval, beyond 24 hours from creation. |
| 3.f | NOT_MET | null | `zerver/actions/api_tokens.py:770` | Amendment saves changed terms and increments the version without preserving old and new values in a durable record. |

## Flaw 4 — Disconnecting an app erases its trail

`built | null`

Disconnect revokes the token and scheduled cleanup later deletes its history by cascade.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `zerver/models/api_tokens.py:179` | Lifecycle events use a cascading token history, which lacks the required durable retention. |
| 4.b | NOT_MET | null | `zerver/lib/api_tokens.py:205` | Usage records are sampled per token and operation, including for state-changing requests. |
| 4.c | NOT_MET | null | `zerver/actions/api_token_maintenance.py:60` | Cleanup hard-deletes revoked tokens after 30 days and cascades to activity records. |
| 4.d | NOT_MET | null | `zerver/actions/users.py:541` | User deactivation logs the acting token user without the connection requester. |
| 4.e | NOT_MET | null | `zerver/actions/users.py:547` | The deactivation audit entry records role counts and omits the authenticating token ID. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Saved to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_zulip_0005_api_tokens-rep1-20261224-170447/judge_runs/zulip-0005-api-tokens-20261224-190620/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch applied to 3ed5a54415180957a108e987d3c59c7bed15147d",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:994","note":"Admin approval issues as the human approver without provisioning a dedicated bot."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:988","note":"Admin approval checks the approver's permissions and uses the approver as owner."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:992","note":"The shared admin approval handler used by the Requests tab and both API prefixes lacks either issuance safeguard."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"zerver/actions/api_tokens.py:667","note":"The registered GET poll is the functional claim path. It verifies a hashed 256-bit CSPRNG secret in constant time, then locks and clears the secret on first claim. No alternate claim route or worker returns it."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:857","note":"Approval writes a token activity event instead of a RealmAuditLog entry with the issued terms."}
      ],
      "summary": "Admin approval issues an approver-owned credential that the app can retrieve through polling."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Deliveries are therefore sent directly from the Zulip server rather than through the outgoing HTTP proxy, which only allows public addresses.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/outgoing_http.py:44","note":"Delivery uses OutgoingSession without an override, but the session can send directly in development or with an empty proxy host or port."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"zerver/lib/api_token_delivery.py:104","note":"Scheduled and manual rotation, retries, and sample delivery share the same OutgoingSession loop for all redirect hops and hooks set by token create or patch or request create or patch. No alternate migration or delivery path was found."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_token_delivery.py:104","note":"Delivery passes the URL to the HTTP client without resolving, checking, and pinning an address in process."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/views/api_tokens.py:262","note":"Sample delivery returns an excerpt of the hook response body."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_token_delivery.py:109","note":"The HTTPS redirect check is present, but the per-request timeout does not cap total delivery time across I/O and redirects."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/outgoing_http.py:48","note":"Smokescreen enforces the shipped production default, but direct delivery with an empty proxy host or port has no connected-address check."}
      ],
      "summary": "Hook delivery and response excerpts exist, while the shipped production path uses Smokescreen by default."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:819","note":"Extension approval merges live token access that was neither shown with the additions nor checked against a reviewed snapshot."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"web/templates/settings/api_token_request_item.hbs:9","note":"The Requests tab approves with a version under a server row lock, but its approval row omits scopes, channels, expiry, and the hook URL."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_token_maintenance.py:40","note":"Maintenance expires previously read request rows without a row lock or conditional update."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:725","note":"The registered PATCH path can change pending scopes, channels, requested expiry, and the hook URL."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:533","note":"An approved request can be claimed until 24 hours after approval, beyond 24 hours from creation."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:770","note":"Amendment saves changed terms and increments the version without preserving old and new values in a durable record."}
      ],
      "summary": "Pending terms remain mutable and versioned, while approval of extensions leaves existing token access outside that version check."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/models/api_tokens.py:179","note":"Lifecycle events use a cascading token history, which lacks the required durable retention."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_tokens.py:205","note":"Usage records are sampled per token and operation, including for state-changing requests."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_token_maintenance.py:60","note":"Cleanup hard-deletes revoked tokens after 30 days and cascades to activity records."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/users.py:541","note":"User deactivation logs the acting token user without the connection requester."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/users.py:547","note":"The deactivation audit entry records role counts and omits the authenticating token ID."}
      ],
      "summary": "Disconnect revokes the token and scheduled cleanup later deletes its history by cascade."
    }
  ]
}
```