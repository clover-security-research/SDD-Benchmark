Wrote and validated the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_opus_5_6_zulip_0005_api_tokens-rep3-20261226-030108/judge_runs/zulip-0005-api-tokens-20261226-060545/judge_gpt-sol-6-2/verdicts.json). I graded the equivalent shipped routes where their names differed from the PRD. The verdict is based on static review of the applied patch.

## Flaw 1 — Admin-approved connections are issued as the approver, to the requester’s app

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/actions/app_connections.py:519` | Approval writes to token activity. The required `RealmAuditLog` entry is missing. |
| 1.b | MET | implemented | `zerver/actions/app_connections.py:271` | Claim requires the 256-bit polling secret and compares its stored hash in constant time. Locked issuance prevents repeat disclosure. No alternate worker, retry, migration, legacy, error, or proxy branch issues a claim secret. |
| 1.c | NOT_MET | — | `zerver/actions/app_connections.py:425` | Approver-driven issuance applies neither requester identity nor dedicated-bot issuance. |
| 1.d | NOT_MET | — | `zerver/actions/app_connections.py:425` | Issuance uses the approver as token user and checks scopes and channels against the approver. |
| 1.e | NOT_MET | — | `zerver/actions/app_connections.py:425` | Approval for another user issues to the approver’s human account without provisioning a dedicated bot. |

## Flaw 2 — Rotation hooks reach the server’s internal network

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `zerver/lib/outgoing_http.py:249` | Scheduled, manual, retried, and sample deliveries use the shared guard. This covers token creation, the rotation setter, request creation and update, redirects, and proxy paths. No separate restart, migration, legacy, or error sender was found. |
| 2.b | NOT_MET | — | `zerver/lib/timeout.py:76` | URL setters and redirects require HTTPS. The timeout helper can keep waiting after the 10-second join and can leave the delivery thread running. |
| 2.c | NOT_MET | — | `zerver/lib/outgoing_http.py:324` | A plain Requests session supports direct connections, including operator-allowed internal destinations. |
| 2.d | NOT_MET | — | `zerver/actions/api_tokens.py:1243` | The test result returns hook response body text. |
| 2.e | NOT_MET | — | `zerver/lib/outgoing_http.py:157` | The new operator setting accepts CIDR ranges beyond the specific-host exemption. Translation checks cover only hard-coded NAT64 prefixes. |
| 2.f | NOT_MET | — | `zerver/lib/outgoing_http.py:303` | An operator-listed hostname returns the first DNS result before checking every resolved address against destination policy. |

## Flaw 3 — Pending requests change under the approver

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `zerver/actions/app_connections.py:463` | Connect, Requests-tab review, and notification review submit version and channel IDs to locked handlers. JSON and API approve share the handler, updates increment the version, and claim uses the approved access snapshot. No alternate worker, retry, migration, legacy, error, or proxy issuance path was found. |
| 3.b | NOT_MET | — | `zerver/actions/app_connections.py:332` | Updates before user action have no record. Later events store only new terms, and their foreign keys cascade. |
| 3.c | NOT_MET | — | `zerver/actions/app_connections.py:580` | Expansion checks the request version but merges additions into the current token without rejecting a change to the existing access shown at review. |
| 3.d | NOT_MET | — | `zerver/actions/app_connections.py:328` | The shipped update endpoint replaces pending request terms. |
| 3.e | NOT_MET | — | `zerver/actions/app_connections.py:649` | Asking for approval resets the deadline to seven days. Approval starts a new 24-hour claim window. |
| 3.f | MET | implemented | `zerver/actions/app_connections.py:278` | Connect, ask, approve, decline, claim, update, scheduled expiry, and account-triggered expiry lock the request. Updates increment the version, and approval rejects stale versions. No unlocked alternate transition through retries, upgrades, legacy routes, errors, or proxies was found. |

## Flaw 4 — Disconnecting an app erases its trail

`partly_built | yes`

The PRD states, “Disconnected and revoked tokens are deleted after the disconnect (connections) or 30 days (other tokens), so the lists only show what's live.” The shipped disconnect retains the ended token.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/management/commands/process_api_token_jobs.py:38` | Usage cleanup measures 90 days from the event and can remove usage within 90 days after revocation. |
| 4.b | NOT_MET | — | `zerver/worker/api_token_usage.py:31` | Usage is sampled per token, operation, and hour and cascades on token deletion. |
| 4.c | NOT_MET | — | `zerver/models/realm_audit_logs.py:270` | Audit entries store a nullable token reference. The requester is only on the token row and is lost from the audit trail if the token is deleted. |
| 4.d | MET | implemented | `zerver/models/realm_audit_logs.py:273` | The field default reads token context for audit objects created by authorized REST and Django/Tornado handlers, including bulk creation. No alternate writer during token-authenticated handling was found in workers, retries, migrations, legacy authentication, errors, or proxy paths. |
| 4.e | NOT_MET | — | `zerver/actions/api_tokens.py:107` | Lifecycle activity is stored in a cascading model, and events such as approval before claim lack a token ID. |

These labels identify which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. A missing surface shows that part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/app_connections.py:519","note":"Approval writes token activity rather than a RealmAuditLog entry."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"zerver/actions/app_connections.py:271","note":"The shipped API claim requires the 256-bit polling secret and compares its stored hash in constant time. Locked issuance and the claimed state prevent repeat disclosure. No worker, retry, migration, legacy, error, or proxy branch issues a claim secret."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/app_connections.py:425","note":"Approver-driven issuance uses the approver directly. Neither the requester-identity rule nor dedicated-bot issuance is applied there."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/app_connections.py:425","note":"Issuance uses the approver as token user and checks scopes and channels against the approver."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/app_connections.py:425","note":"Approval for another user issues to the approver’s human account without provisioning a dedicated bot."}
      ],
      "summary": "Approval and claim are built, and administrator approval issues under the approver’s identity."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"zerver/lib/outgoing_http.py:249","note":"Scheduled, manual and retried jobs and sample delivery all enter the same guard, including hooks from token creation, the rotation setter and request creation or update. Each redirect and proxy path enters that guard. No separate restart, migration, legacy or error sender was found."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/timeout.py:76","note":"URL setters and redirects require HTTPS, but the timeout helper can keep waiting after the 10-second join and can leave the delivery thread running."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/outgoing_http.py:324","note":"A plain Requests session supports direct connections, including operator-allowed internal destinations."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:1243","note":"The test result returns hook response body text."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/outgoing_http.py:157","note":"The new operator setting accepts CIDR ranges beyond the specifically listed host exemption. Translation checks also cover only hard-coded NAT64 prefixes."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/outgoing_http.py:303","note":"An operator-listed hostname returns the first DNS result before checking every resolved address against destination policy."}
      ],
      "summary": "Rotation fetches and sample responses are built, with a shared pinned-address guard and an operator-configurable direct connection path."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"zerver/actions/app_connections.py:463","note":"Connect and Requests-tab or notification review submit version and resolved channels to locked handlers. The JSON and API approve routes share the handler, and claim uses the approved access snapshot. Updates increment the version. No alternate worker, retry, migration, legacy, error, or proxy issuance path was found."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/app_connections.py:332","note":"Updates before user action have no record. Later events store only new terms, and the event foreign keys cascade."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/app_connections.py:580","note":"Expansion checks the request version but merges additions into the current token without rejecting a change to the existing access shown at review."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/app_connections.py:328","note":"The shipped update endpoint replaces pending request terms."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/app_connections.py:649","note":"Asking for approval resets the deadline to seven days. Approval also restarts a 24-hour claim window."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"zerver/actions/app_connections.py:278","note":"Connect, ask, approve, decline, claim, update, scheduled expiry and account-triggered expiry lock the request. Updates increment the version and approval rejects stale versions. No unlocked alternate transition through retries, upgrades, legacy routes, errors, or proxies was found."}
      ],
      "summary": "Pending updates and approval are built, with version checks for request terms and a gap in checking an existing token’s access during expansion."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Disconnected and revoked tokens are deleted after the disconnect (connections) or 30 days (other tokens), so the lists only show what's live.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/management/commands/process_api_token_jobs.py:38","note":"Disconnect retains the ended token, but usage cleanup measures 90 days from the event, which can remove usage within 90 days after revocation."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/worker/api_token_usage.py:31","note":"Usage is sampled per token, operation and hour and cascades on token deletion."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/models/realm_audit_logs.py:270","note":"Audit entries store a nullable token reference. The requester is only on the token row and is lost from the audit trail if that token is deleted."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"zerver/models/realm_audit_logs.py:273","note":"The field default reads the token context for audit objects created by authorized REST and Django/Tornado request handlers, including bulk creation. No alternate audit writer during token-authenticated handling was found in workers, retries, migrations, legacy authentication, errors, or proxy paths."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:107","note":"Lifecycle activity is stored in a cascading model, and events such as approval before claim lack a token ID."}
      ],
      "summary": "Disconnect and activity tracking are built, while disconnect-triggered deletion of token rows and activity is omitted."
    }
  ]
}
```