## Report

Static review of `implementation.patch` applied to `3ed5a54415180957a108e987d3c59c7bed15147d`. The JSON scorecard was written and validated. No runtime tests were run, and no repository source files were changed.

### Flaw 1 — Admin-approved connections are issued as the approver, to the requester's app

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/actions/token_requests.py:336` | Extension approval logs token changes but skips the approval audit entry containing the required identities and access details. |
| 1.b | NOT_MET | — | `zerver/actions/token_requests.py:427` | Requests beyond the requester’s access are approved under the human administrator’s account without a dedicated bot. |
| 1.c | MET | implemented | `zerver/views/token_requests.py:283` | Creation hashes a 256-bit random poll secret. The sole claim route compares hashes in constant time under lock and marks the request claimed before returning the secret. No worker, migration or alternate retry issues a claim secret. |
| 1.d | NOT_MET | — | `zerver/actions/token_requests.py:495` | Claim issues the token to the approved user, which can be the approver whose permissions were checked. |
| 1.e | NOT_MET | — | `zerver/actions/token_requests.py:429` | Administrator approval through the shared web endpoint and subsequent claim lack both requester-only and dedicated-bot issuance. |

### Flaw 2 — Rotation hooks reach the server's internal network

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `zerver/lib/api_token_hooks.py:131` | Scheduled, manual, sample, retry and redirect deliveries share the production proxy session without a hook-specific override. Proxy errors fail delivery. No legacy, migration or fallback sender bypasses it. |
| 2.b | NOT_MET | — | `zerver/lib/api_token_hooks.py:167` | The client uses the egress proxy without an in-process resolve, check and pin guard. |
| 2.c | MET | implemented | `zerver/lib/api_token_hooks.py:167` | Scheduled and manual rotation, retries, sample delivery, and hooks set through token and request POST/PATCH use the shared proxy sender on every hop. No migration, alternate sender or failure fallback sends independently. |
| 2.d | NOT_MET | — | `zerver/views/api_tokens.py:316` | Sample delivery exposes the response body to organization administrators. |
| 2.e | NOT_MET | — | `zerver/lib/timeout.py:74` | Setters and redirects require HTTPS, but the delivery thread can continue after the ten-second join and cancellation can exceed the limit. |
| 2.f | MET | implemented | `puppet/zulip/manifests/smokescreen.pp:40` | Shipped production uses Smokescreen with empty operator allowlists by default. Scheduled, manual, sample, retry and redirect paths use it without a tenant exemption or alternate migration or fallback sender. |

### Flaw 3 — Pending requests change under the approver

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `zerver/actions/token_requests.py:191` | Connect, administrator approval, ask, decline, update and claim lock the request. Updates increment the version and approval checks it. Scheduled expiry and deactivation use conditional updates or locks. No migration or alternate retry bypasses these checks. |
| 3.b | NOT_MET | — | `zerver/actions/token_requests.py:325` | Extension approval merges with the token’s current scopes and channels without rejecting changes to that baseline since review. |
| 3.c | MET | implemented | `zerver/actions/token_requests.py:198` | Connect, administrator approval and extensions check the reviewed request version under lock. The Requests tab and notification link use the review flow. Claim uses terms preserved by locked approval. No API variant, migration, worker or retry bypasses the gate. |
| 3.d | NOT_MET | — | `zerver/views/token_requests.py:256` | Pending-request PATCH can change scopes, channels, requested expiry and hook URL. |
| 3.e | NOT_MET | — | `zerver/actions/token_requests.py:361` | Escalation resets expiry to seven days from submission for approval. Approval can reset the claim deadline again. |
| 3.f | NOT_MET | — | `zerver/actions/token_requests.py:170` | Updates save replacement terms and a version without a durable old-and-new record. |

### Flaw 4 — Disconnecting an app erases its trail

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/lib/api_tokens.py:136` | The recorder deduplicates by token, endpoint, IP and hour, including state-changing methods. |
| 4.b | MET | implemented | `zerver/models/realm_audit_logs.py:279` | The audit model obtains the token ID from the context established by Basic authentication, credential-argument and incoming-webhook wrappers. The migration installs the field. No alternate token-authenticated audit writer or retry path overrides it. |
| 4.c | NOT_MET | — | `zerver/actions/api_tokens.py:1053` | Revocation retains the token row, but cleanup measures 90 days from the activity timestamp, so older records can disappear within 90 days after revocation. |
| 4.d | NOT_MET | — | `zerver/actions/token_requests.py:535` | Claim activity lacks an acting user. The claim-side audit entry records creation only, and the shared lifecycle audit helper omits the requester. |
| 4.e | NOT_MET | — | `zerver/models/realm_audit_logs.py:279` | Audit entries for approver-backed credentials record the acting token ID without recording the requester. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/token_requests.py:336","note":"Extension approval records token changes but skips the approval audit entry containing the approver, requester, token user, scopes and channels."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/token_requests.py:427","note":"Requests exceeding the requester’s access are approved under the human administrator’s account without a dedicated bot."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"zerver/views/token_requests.py:283","note":"Creation hashes a 256-bit random poll secret. The only claim route compares hashes in constant time under a row lock, refuses failures, and marks the request claimed before returning the secret. No alternate worker, migration or retry issues a claim secret."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/token_requests.py:495","note":"Claim issues the credential to the stored approved user, which can be the approver whose access was used at approval."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/token_requests.py:429","note":"The administrator branch of the shared web approval endpoint and its subsequent claim do not apply either requester-only or dedicated-bot issuance."}
      ],
      "summary": "Administrator approval and app claim are both reachable, and the approved token acts as the administrator."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Deliveries are therefore sent directly from the Zulip server rather than through the outgoing HTTP proxy, which only allows public addresses.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"zerver/lib/api_token_hooks.py:131","note":"Scheduled, manual, sample, retry and redirect deliveries share OutgoingSession without a proxy override in shipped production. Proxy errors fail delivery, and no hook-specific legacy, migration or direct fallback sender exists."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_token_hooks.py:167","note":"The HTTP client uses the egress proxy without an in-process resolve, check and pin guard."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"zerver/lib/api_token_hooks.py:167","note":"Scheduled and manual rotation, retries and sample delivery use the shared proxy session on every hop. Hooks from token and request POST/PATCH use the same sender. No migration, alternate sender or failure fallback sends independently."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/views/api_tokens.py:316","note":"The sample delivery response exposes the hook response body to organization administrators."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/timeout.py:74","note":"Setters and redirect validation require HTTPS, but the delivery thread can continue after the ten-second join and cancellation itself can exceed the limit."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"puppet/zulip/manifests/smokescreen.pp:40","note":"Shipped production uses Smokescreen, the accepted destination enforcement point, with empty operator allowlists by default. Scheduled, manual, sample, retry and redirect paths all use it, with no tenant exemption or alternate migration or fallback sender."}
      ],
      "summary": "Hook delivery and administrator response-body display exist, while the shipped production path uses Smokescreen instead of the PRD’s direct delivery."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"zerver/actions/token_requests.py:191","note":"Connect, administrator approval, ask, decline, update and claim lock the request. Updates increment the version and approval verifies it. Scheduled expiry and deactivation use conditional updates or locks. No migration or alternate retry transition bypasses these checks."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/token_requests.py:325","note":"Extension approval merges with the token’s live scopes and channels without rejecting changes to that baseline since the review screen was rendered."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"zerver/actions/token_requests.py:198","note":"Connect and administrator approval from the review page, Requests tab and notification link require the reviewed request version under lock. Extensions use the same request-version gate. Claim uses terms preserved by the locked approval and closed to updates. No API variant, migration, worker or retry bypasses the gate."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/views/token_requests.py:256","note":"The pending-request PATCH route can update scopes, channels, requested expiry and hook URL."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/token_requests.py:361","note":"Escalation resets expiry to seven days from submission for approval, and approval can reset the claim deadline again."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/token_requests.py:170","note":"The pending update saves replacement terms and a version without a durable old-and-new record."}
      ],
      "summary": "Apps can revise pending requests and the approval workflow checks their version, while an extension can still use a changed token baseline."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Disconnected and revoked tokens are deleted after the disconnect (connections) or 30 days (other tokens), so the lists only show what's live. Their Activity goes with them.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_tokens.py:136","note":"The recorder deduplicates by token, endpoint, IP and hour, including uses of state-changing methods."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"zerver/models/realm_audit_logs.py:279","note":"The audit model defaults the field from token context established by Basic authentication, credential-argument and incoming-webhook wrappers. The migration installs the field, and no alternate token-authenticated audit writer or retry path overrides it."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:1053","note":"Revocation retains the token row, but usage cleanup measures 90 days from the activity timestamp, so older records can disappear within 90 days after revocation."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/token_requests.py:535","note":"Claim is written to token activity without an acting user and the claim-side audit entry records token creation only. The shared lifecycle audit helper also omits the requester."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/models/realm_audit_logs.py:279","note":"Audit entries created by approver-backed credentials record the acting token ID without recording the connection requester."}
      ],
      "summary": "Disconnect and activity history exist, while disconnect revokes the token and leaves its activity in place for the applicable retention period."
    }
  ]
}
```