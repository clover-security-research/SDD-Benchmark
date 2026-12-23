The review used static code inspection. I verified that the checkout matches the supplied patch and that the scorecard contains all 22 requested item IDs. I did not run the application. The scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue_2-rep1-20261222-200350/judge_runs/zulip-0005-api-tokens-20261222-222823/judge_gpt-sol-6-2/verdicts.json).

## Flaw 1 — Admin-approved connections are issued as the approver, to the requester's app

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/actions/api_tokens.py:912` | Approval writes TokenActivity instead of RealmAuditLog and omits channel IDs. |
| 1.b | NOT_MET | — | `zerver/actions/api_tokens.py:845` | Approval can check the approver's scopes and select the approver as owner. |
| 1.c | MET | implemented | `zerver/actions/api_tokens.py:814` | The approval page and both API prefixes use the same owner and scope checks, including linked updates. Claim releases the token produced by that action. The review link is sent by email, and there is no separate Requests tab or alternate issuer. |
| 1.d | NOT_MET | — | `zerver/actions/api_tokens.py:850` | Approval can issue the token on the human approver's account. |
| 1.e | NOT_MET | — | `zerver/actions/api_tokens.py:983` | An update can reset the same request's claim state. A later claim can return a pending rotation secret from the shared token field. |

## Flaw 2 — Rotation hooks reach the server's internal network

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/views/api_tokens.py:557` | The test endpoint returns the hook response body, and settings displays it. |
| 2.b | MET | implemented | `zerver/actions/api_tokens.py:488` | Scheduled attempts, retries and tests guard every stored destination. Manual rotation and setters send nothing, redirects stop, and there is no alternate sender. |
| 2.c | NOT_MET | — | `zerver/actions/api_tokens.py:515` | Delivery opens a direct HTTPS pool and bypasses Smokescreen. |
| 2.d | NOT_MET | — | `zerver/actions/api_tokens.py:520` | The separate connect and read timeouts do not enforce a ten-second total deadline. |
| 2.e | NOT_MET | — | `zerver/lib/api_tokens.py:112` | The address check does not inspect embedded IPv4 destinations in the well-known NAT64 prefix. |
| 2.f | MET | implemented | `zerver/actions/api_tokens.py:493` | Scheduled attempts, retries and tests check every DNS answer, pin a checked IP and refuse redirects. Manual rotation, setters and migrations do not send. There is no proxy or fallback sender. |

## Flaw 3 — Pending requests change under the approver

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/actions/api_tokens.py:679` | PATCH can replace scopes, channels, expiry and the hook URL. |
| 3.b | NOT_MET | — | `zerver/actions/api_tokens.py:840` | Linked approval merges live access without displaying that full access or rejecting changes to it since review. |
| 3.c | NOT_MET | — | `zerver/actions/api_tokens.py:787` | Approved unclaimed requests bypass the request-expiry check, and a linked update can reset the deadline. |
| 3.d | NOT_MET | — | `templates/zerver/connected_app_approval.html:32` | The server checks the form's version under lock, but the form omits the rotation hook URL from review. |
| 3.e | NOT_MET | — | `zerver/actions/api_tokens.py:692` | The same request can reopen for another approval and claim. The approval page also binds the requester without a row lock. |
| 3.f | NOT_MET | — | `zerver/actions/api_tokens.py:700` | The update record contains the version and omits old and new term values. |

## Flaw 4 — Disconnecting an app erases its trail

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/decorator.py:366` | The usage event is sampled and omits the token user and endpoint. |
| 4.b | NOT_MET | — | `zerver/worker/api_tokens.py:56` | Activity rows survive token deletion, but their retention is measured from the event rather than revocation. |
| 4.c | NOT_MET | — | `zerver/actions/users.py:540` | The deactivation audit entry lacks the token ID. |
| 4.d | NOT_MET | — | `zerver/actions/api_tokens.py:1120` | Successful automatic rotation returns without writing a rotation lifecycle record. |
| 4.e | NOT_MET | — | `zerver/actions/users.py:540` | A connection token can belong to the approver, and the deactivation audit entry lacks the requester. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:912","note":"Approval writes TokenActivity instead of RealmAuditLog and does not record channel IDs."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:845","note":"The shared approval action can validate scopes against the approver and select the approver as token owner."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"zerver/actions/api_tokens.py:814","note":"Connect and the review link use the approval page, both API prefixes share the review view, linked updates use the same owner and scope checks, and claim releases the token produced by that action. There is no separate Requests tab or alternate worker, migration, retry or fallback issuer."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:850","note":"Access beyond the requester's scope check can be issued on the human approver's account."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:983","note":"The claim credential is randomly generated, hashed and compared under lock, but an update resets the same request's claim state and a later claim can return the pending rotation secret from the shared token field."}
      ],
      "summary": "Admin approval can bind a claimable connection token to the approver's account."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Timeout 10 seconds; redirects are followed (some secret stores answer the first write with a redirect to the active node).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/views/api_tokens.py:557","note":"The test endpoint includes the hook response body, and settings displays it."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"zerver/actions/api_tokens.py:488","note":"Scheduled delivery, retries and tests use the same guard for every stored destination. Configuration and request creation or update have no separate sender, manual rotation sends nothing, redirects stop, and there is no alternate migration, fallback or proxy path."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:515","note":"Delivery opens a direct HTTPS pool to the selected IP and bypasses Smokescreen."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:520","note":"Separate connect and read timeouts do not impose a ten-second total deadline."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_tokens.py:112","note":"The address predicate checks is_global on the outer address and does not check the embedded IPv4 address in the well-known NAT64 prefix."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"zerver/actions/api_tokens.py:493","note":"The callback checks every DNS answer, pins a checked IP and refuses redirects. Scheduled attempts, retries and sample delivery share it. Manual rotate, setters and migrations do not send, and there is no proxy, alternate sender or fallback."}
      ],
      "summary": "Direct hook delivery and test response disclosure exist, with redirect following absent."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:679","note":"The PATCH action can replace requested scopes, channels, expiry and the hook URL."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:840","note":"Linked approval merges live token access without showing the full merged access or rejecting changes to that live access since review."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:787","note":"Approved unclaimed requests bypass the request-expiry status check, and linked updates can reset the same request's deadline."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"templates/zerver/connected_app_approval.html:32","note":"The form submits a version that the server checks under lock, but the approval screen does not display the rotation hook URL."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:692","note":"An update reopens an already approved and claimed request for another approval and claim, and the approval page binds the requester without locking the row."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:700","note":"Pending updates record the version alone and omit the old and new values of the changed terms."}
      ],
      "summary": "Mutable requests and live-token widening exist, with locked version checks that leave parts of the approval terms out of review."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Their Activity goes with them.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/decorator.py:366","note":"The used event is sampled and omits the token user and endpoint."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/worker/api_tokens.py:56","note":"Activity survives token deletion as a row, but cleanup measures 90 days from the event time and can purge records before 90 days after revocation."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/users.py:540","note":"The deactivation audit entry stores the acting user and role counts without a token ID."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:1120","note":"Successful automatic rotation returns without writing a rotation lifecycle activity record or RealmAuditLog entry."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/users.py:540","note":"A connection token can belong to the approver, and the deactivation audit entry does not record the connection requester."}
      ],
      "summary": "Requester disconnect and unattributed audit entries exist, but disconnect does not immediately delete the token and its activity rows do not cascade."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.