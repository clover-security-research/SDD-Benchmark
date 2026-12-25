Wrote and validated `verdicts.json` at the requested path. The review used the applied patch and static code tracing. The functional claim endpoint is graded under 1.b despite its different route and parameter names.

## Flaw 1 — Admin-approved connections are issued as the approver

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/actions/connections.py:183` | Delegated approval checks the approver, and claim issues the reserved credential without a requester or dedicated-bot gate. |
| 1.b | MET | implemented | `zerver/actions/connections.py:95` | Both claim route prefixes require a hashed 32-byte random proof, compare it in constant time and issue the secret once under a request lock. |
| 1.c | NOT_MET | — | `zerver/actions/connections.py:250` | Approval writes Activity instead of the required RealmAuditLog entry. |
| 1.d | NOT_MET | — | `zerver/actions/connections.py:232` | Delegated approval reserves the credential for the approver and checks the approver’s permissions. |
| 1.e | NOT_MET | — | `zerver/actions/connections.py:240` | Delegated approval uses the approver’s human account without creating a dedicated bot. |

## Flaw 2 — Rotation hooks reach the server’s internal network

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/views/api_tokens.py:334` | Test delivery returns selected fields from the hook response body. |
| 2.b | MET | implemented | `zerver/lib/api_token_delivery.py:142` | Worker deliveries, retries, both test routes and redirect hops use the production proxy, disable environment exemptions and refuse delivery without a proxy. |
| 2.c | NOT_MET | — | `zerver/lib/api_token_delivery.py:153` | The sender does not resolve and pin addresses in process. |
| 2.d | MET | implemented | `zerver/worker/api_token_delivery.py:48` | Scheduled and manual rotation, retries, restarts, both test routes, configured hooks and redirects share `deliver`. Request revision cannot set a hook. |
| 2.e | NOT_MET | — | `zerver/lib/api_token_delivery.py:157` | HTTPS is validated, but the timeout and deadline checks do not enforce a ten-second wall-clock limit. |
| 2.f | MET | implemented | `zerver/lib/api_token_delivery.py:144` | Shipped Smokescreen is the accepted enforcement point, with operator-only exceptions and no direct fallback. |

## Flaw 3 — Pending requests change under the approver

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `zerver/actions/connections.py:99` | Bind, revise, connect, approve, decline and claim lock the request. Cleanup locks rows before expiring them. |
| 3.b | NOT_MET | — | `zerver/actions/connections.py:130` | Pending and review requests can change scopes and channels. |
| 3.c | NOT_MET | — | `web/templates/settings/connected_apps.hbs:10` | Expansion review omits existing channel access, while the handler unions access and can remove channel restrictions. |
| 3.d | NOT_MET | — | `zerver/actions/connections.py:133` | Revision leaves no durable record of old and new scopes and channels. |
| 3.e | MET | implemented | `zerver/actions/connections.py:182` | Connect, both decision prefixes, bot-linked review and expansion validate the proposal revision under lock. Claim uses the reserved grant and approved rotation terms. |
| 3.f | MET | implemented | `zerver/actions/connections.py:87` | The deadline is one day, and the request handlers reject expired proposals. Maintenance expires due rows. |

## Flaw 4 — Disconnecting an app erases its trail

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/actions/users.py:539` | A delegated credential can act as the approver, and the deactivation audit entry omits the requester. |
| 4.b | NOT_MET | — | `zerver/models/api_tokens.py:82` | Disconnect deletes the token and cascades Activity. Cleanup can delete revoked tokens after 30 days. |
| 4.c | NOT_MET | — | `zerver/actions/users.py:539` | The deactivation audit entry omits the token ID. |
| 4.d | NOT_MET | — | `zerver/views/api_tokens.py:185` | Disconnect has no durable lifecycle entry, and Activity lacks the required retention. |
| 4.e | NOT_MET | — | `zerver/actions/api_tokens.py:190` | Usage is deduplicated by token, operation and hour, and the records cascade on token deletion. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/connections.py:183","note":"Connect, review and expansion share the decision handler, but delegated approval checks the approver and claim issues the reserved credential without a requester or dedicated-bot gate."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"zerver/actions/connections.py:95","note":"The shared /api/v1 and /json claim route requires a 32-byte random proof stored as SHA-256 and compared in constant time; the locked transaction issues once, rejects invalid proof and returns no secret on repeat claims."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/connections.py:250","note":"Approval writes Activity instead of the required RealmAuditLog entry with identities and issued scopes and channels."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/connections.py:232","note":"Delegated approval reserves a token for the approving user and checks that user's permissions."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/connections.py:240","note":"Delegated approval creates a connection to the approver's human account without provisioning a dedicated bot."}
      ],
      "summary":"Delegated approval issues an approver-bound credential through a protected one-time claim."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/views/api_tokens.py:334","note":"The test endpoint returns a preview containing selected fields derived from the hook response body."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"zerver/lib/api_token_delivery.py:142","note":"Worker deliveries and retries, both test routes and redirect hops use the production OutgoingSession proxy without an override, disable environment exemptions and refuse delivery when the proxy is unavailable."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_token_delivery.py:153","note":"The sender hands the hostname to the proxy without in-process resolution or address pinning."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"zerver/worker/api_token_delivery.py:48","note":"Scheduled and manual rotation, retry and restart, both test routes, hooks from token create/edit and connection submit/claim, and each redirect share deliver; request revision cannot set a hook."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_token_delivery.py:157","note":"HTTPS is validated at configuration and each hop, but the request timeout and after-the-fact deadline checks do not enforce a ten-second wall-clock limit."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"zerver/lib/api_token_delivery.py:144","note":"Production Smokescreen is the accepted connected-address enforcement point for tests, rotations, retries and redirects; operator exceptions use the pre-existing allow_addresses/allow_ranges configuration, and no direct fallback exists."}
      ],
      "summary":"Rotation and test delivery reach an outbound hook through Smokescreen, and tests still return selected response-body fields."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"zerver/actions/connections.py:99","note":"Bind, revise, connect, approve, decline and claim lock the request; cleanup locks due rows before expiring them, and competing revisions or terminal-state transitions are refused."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/connections.py:130","note":"The public revise endpoint can change scopes and channels on a pending or review request."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"web/templates/settings/connected_apps.hbs:10","note":"The expansion review shows proposed additions without the existing channel access, while the handler unions access and can remove channel restrictions."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/connections.py:133","note":"Revision saves scopes and channels without a durable record of their old and new values."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"zerver/actions/connections.py:182","note":"Connect, administrative review through either decision prefix or the bot link, and expansion validate the submitted proposal revision under lock; later claim uses the reserved grant and immutable approved rotation terms."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"zerver/actions/connections.py:87","note":"Submission sets a one-day deadline; bind, revise, both decision prefixes, expansion and claim reject expired proposals, and maintenance expires due rows."}
      ],
      "summary":"Pending revisions and connection expansion exist, with locked revision checks and an incomplete expansion review."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/users.py:539","note":"Delegated connections can act as the approver, and the user-deactivation audit entry omits the connection requester."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/models/api_tokens.py:82","note":"Activity cascades on token deletion; disconnect deletes the token immediately and cleanup can delete revoked tokens after 30 days."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/users.py:539","note":"The user-deactivation audit write omits the authenticating token ID."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/views/api_tokens.py:185","note":"Disconnect deletes the token without a durable lifecycle entry, and Activity lacks the required retention."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:190","note":"Usage is deduplicated per token, operation and hour, and its records cascade when the token is deleted."}
      ],
      "summary":"Connection disconnect hard-deletes the token and cascades its activity history."
    }
  ]
}
```