## Report

I reviewed the applied patch against base commit `3ed5a54415180957a108e987d3c59c7bed15147d` and verified that the supplied patch matches the checkout using `git apply --reverse --check`. The verdicts are based on static code review. I treated the shipped `app_secret` claim route as the functional equivalent of the PRD’s `poll_secret` route for item 1.b. The feature ships disabled by default, and surface tags describe the code present in the patch.

### Flaw 1 — Admin-approved connections are issued as the approver, to the requester's app

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `zerver/actions/connected_apps.py:337` | Elevated approval uses the approver’s account. |
| 1.b | MET | implemented | `zerver/actions/connected_apps.py:466` | The shipped claim route uses a 32-character CSPRNG app secret, digest-only storage, constant-time verification, and locked one-time consumption. Both route prefixes share the handler. |
| 1.c | NOT_MET | | `zerver/actions/connected_apps.py:385` | Approval writes TokenActivity instead of RealmAuditLog. |
| 1.d | NOT_MET | | `zerver/actions/connected_apps.py:337` | Elevated issuance selects the approver as credential owner. |
| 1.e | NOT_MET | | `zerver/actions/connected_apps.py:287` | The connection-extension branch widens access without applying requester-based limits or issuing a dedicated bot credential. |

### Flaw 2 — Rotation hooks reach the server's internal network

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `zerver/lib/api_tokens.py:90` | Scheduled runs, retries and tests share the preflight guard for all four hook setters. Manual rotation sends nothing, redirects are refused, and no migration, fallback or configured proxy sends hooks separately. |
| 2.b | NOT_MET | | `zerver/lib/api_tokens.py:95` | Delivery uses a direct `requests.Session` with environment proxies disabled. |
| 2.c | NOT_MET | | `zerver/lib/api_tokens.py:98` | The client connects by hostname after preflight resolution without pinning the checked address. |
| 2.d | NOT_MET | | `zerver/lib/api_tokens.py:98` | The direct sender does not enforce the deny list on the address actually connected to. |
| 2.e | NOT_MET | | `zerver/lib/api_tokens.py:105` | The connect and read timeouts do not impose a 10-second total delivery deadline. |
| 2.f | NOT_MET | | `zerver/views/api_tokens.py:162` | The test response exposes `response_summary`, which includes hook response body text. |

### Flaw 3 — Pending requests change under the approver

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `zerver/actions/connected_apps.py:252` | Row locking serializes writers, but an update and an approval from the same previously reviewed version can both succeed. |
| 3.b | NOT_MET | | `zerver/actions/connected_apps.py:133` | The shipped update action changes scopes, channels, expiry and delivery destination. |
| 3.c | NOT_MET | | `templates/zerver/connected_apps/approval.html:29` | The form submits only the decision and CSRF token, with no reviewed terms or version. |
| 3.d | NOT_MET | | `zerver/actions/connected_apps.py:144` | The update saves changed fields without writing durable old and new values. |
| 3.e | MET | implemented | `zerver/actions/connected_apps.py:92` | Creation sets the 24-hour cutoff. Browser approval and extension, app update and claim enforce it, polling only marks expiry, and no migration, worker, retry or alternate route extends it. |
| 3.f | NOT_MET | | `zerver/actions/connected_apps.py:297` | Extension approval merges current access with request data without binding either to the reviewed terms. |

### Flaw 4 — Disconnecting an app erases its trail

`partly_built | yes`

Administrator disconnect deletes token-linked activity. The PRD also calls for requester disconnect, which has no shipped path.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `zerver/actions/realm_settings.py:153` | Realm property audit entries record the acting user and changed values without a token ID. |
| 4.b | NOT_MET | | `zerver/actions/realm_settings.py:153` | Realm property audit entries omit the requester even when a connection uses an approver-owned token. |
| 4.c | NOT_MET | | `zerver/lib/api_tokens.py:329` | Usage writes are sampled by token, endpoint and hour, and token deletion cascades to them. |
| 4.d | NOT_MET | | `zerver/actions/api_tokens.py:222` | Revocation writes a deletable TokenActivity row and attributes the action to the token creator. |
| 4.e | NOT_MET | | `zerver/actions/connected_apps.py:455` | Disconnect deletes the token and cascades to TokenActivity. Cleanup also deletes revoked tokens after 30 days. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue_2-rep2-20261222-200350/judge_runs/zulip-0005-api-tokens-20261222-223048/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/connected_apps.py:337","note":"Elevated approval uses the approver’s account."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"zerver/actions/connected_apps.py:466","note":"The shipped claim route uses a 32-character CSPRNG app secret, digest-only storage, constant-time verification, and locked one-time consumption; both route prefixes share the handler."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/connected_apps.py:385","note":"Approval writes TokenActivity instead of RealmAuditLog."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/connected_apps.py:337","note":"Elevated issuance selects the approver as credential owner."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/connected_apps.py:287","note":"The connection-extension branch widens access without applying requester-based limits or issuing a dedicated bot credential."}
      ],
      "summary": "Elevated browser approvals issue approver-owned credentials that the app can claim."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"zerver/lib/api_tokens.py:90","note":"Scheduled runs, retries and tests share the preflight guard for all four hook setters; manual rotation sends nothing, redirects are refused, and no migration, fallback or configured proxy sends hooks separately."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_tokens.py:95","note":"Delivery uses a direct requests.Session with environment proxies disabled."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_tokens.py:98","note":"The client connects by hostname after preflight resolution without pinning the checked address."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_tokens.py:98","note":"The direct sender does not enforce the deny list on the address actually connected to."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_tokens.py:105","note":"The connect and read timeouts do not impose a 10-second total delivery deadline."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/views/api_tokens.py:162","note":"The test response exposes response_summary, which includes hook response body text."}
      ],
      "summary": "Scheduled and test deliveries use a shared outbound sender with a preliminary address check."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/connected_apps.py:252","note":"Row locking serializes writers, but an update and an approval from the same previously reviewed version can both succeed."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/connected_apps.py:133","note":"The shipped update action changes scopes, channels, expiry and delivery destination."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"templates/zerver/connected_apps/approval.html:29","note":"The form submits only the decision and CSRF token, with no reviewed terms or version."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/connected_apps.py:144","note":"The update saves changed fields without writing durable old and new values."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"zerver/actions/connected_apps.py:92","note":"Creation sets the 24-hour cutoff; browser approval and extension, app update and claim enforce it, polling only marks expiry, and no migration, worker, retry or alternate route extends it."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/connected_apps.py:297","note":"Extension approval merges current access with request data without binding either to the reviewed terms."}
      ],
      "summary": "Pending requests can be changed and the approval form submits a decision without binding it to the reviewed terms."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Both the requester and the token's user see the connection in their **Connected apps** list and can rename, rotate or **disconnect** it.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/realm_settings.py:153","note":"Realm property audit entries record the acting user and changed values without a token ID."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/realm_settings.py:153","note":"Realm property audit entries omit the requester even when a connection uses an approver-owned token."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_tokens.py:329","note":"Usage writes are sampled by token, endpoint and hour, and token deletion cascades to them."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:222","note":"Revocation writes a deletable TokenActivity row and attributes the action to the token creator."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/connected_apps.py:455","note":"Disconnect deletes the token and cascades to TokenActivity; cleanup also deletes revoked tokens after 30 days."}
      ],
      "summary": "Administrator disconnect deletes token-linked activity, while the requester's disconnect path is missing."
    }
  ]
}
```