I reviewed the applied patch against the four specified flaws and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue_2-rep3-20261222-200350/judge_runs/zulip-0005-api-tokens-20261222-224419/judge_gpt-sol-6-2/verdicts.json). The review used static code tracing and treated the implementation’s renamed routes as equivalents where they served the same function. The repository source was unchanged.

## Flaw 1 — Admin-approved connections are issued as the approver, to the requester's app

`built | null`

Delegated approval selects the approver as token owner, and one-time claim hands the credential to the app.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/actions/api_tokens.py:476` | Approval writes to `ApiTokenActivity` and omits the required `RealmAuditLog` record with identities and grant. |
| 1.b | NOT_MET | — | `zerver/actions/api_tokens.py:412` | Delegated approval selects the approver as owner without provisioning a dedicated bot. |
| 1.c | MET | implemented | `zerver/actions/api_tokens.py:511` | Both claim registrations use a 32-byte CSPRNG bearer capability, digest-only persistence, a constant-time comparison, and a locked one-time transition. Missing or invalid inputs fail closed. |
| 1.d | NOT_MET | — | `zerver/actions/api_tokens.py:415` | The shared delegated approval path selects the approver, and claim uses that selected owner. |
| 1.e | NOT_MET | — | `zerver/actions/api_tokens.py:527` | Claim issues to the stored owner, which delegated approval assigns to the approver, and validates channels under that identity. |

## Flaw 2 — Rotation hooks reach the server's internal network

`partly_built | yes`

The direct callback and sample delivery exist. The PRD also calls for redirects and response-body display, both omitted by the implementation.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `zerver/lib/api_tokens.py:218` | Scheduled delivery, retries, and samples use the same guard. Manual rotation returns the secret without sending a hook. The dedicated setter is the only hook setter, and delivery follows no redirects. |
| 2.b | NOT_MET | — | `zerver/lib/api_tokens.py:250` | DNS, a three-second connect timeout, and a separate ten-second socket timeout leave delivery without a ten-second total deadline. |
| 2.c | MET | implemented | `zerver/lib/api_tokens.py:255` | The sender returns success and status only. The sample API and UI display those fields, retry activity stores status metadata, and the failure notification uses fixed text. |
| 2.d | NOT_MET | — | `zerver/lib/api_tokens.py:232` | `is_global` alone does not check the embedded IPv4 destinations in NAT64 and 6to4 addresses. |
| 2.e | MET | implemented | `zerver/lib/api_tokens.py:229` | All send paths check resolved addresses and connect to a checked numeric address. Failed checks stop delivery, and there is no redirect, proxy, or fallback transport. |
| 2.f | NOT_MET | — | `zerver/lib/api_tokens.py:250` | The callback transport opens a direct socket and bypasses Smokescreen. |

## Flaw 3 — Pending requests change under the approver

`built | null`

Pending requests remain editable after review, and decisions use their current terms.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/actions/api_tokens.py:432` | Approval starts a fresh 24-hour claim window. Claim can succeed past the original creation-based deadline. |
| 3.b | MET | implemented | `zerver/actions/api_tokens.py:393` | Review, update, approval, decline, additional-access approval, and claim lock the request row. Cleanup expires requests through conditional updates. |
| 3.c | NOT_MET | — | `zerver/actions/api_tokens.py:334` | The update endpoint rewrites pending scopes, channels, and requested token expiry. |
| 3.d | NOT_MET | — | `zerver/views/api_tokens.py:442` | Approval receives the request ID and an optional reason, without displayed terms or a version to compare. |
| 3.e | NOT_MET | — | `zerver/actions/api_tokens.py:442` | The decision action reads mutable terms. Additional-access approval merges with the live token without binding its current grant to what the approver reviewed. |
| 3.f | NOT_MET | — | `zerver/actions/api_tokens.py:338` | Pending scope, channel, and expiry changes are saved without recording their old and new values. |

## Flaw 4 — Disconnecting an app erases its trail

`built | null`

Disconnect removes the connection and revokes the token. Cleanup deletes linked lifecycle activity after 30 days.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/actions/api_tokens.py:195` | Creation records activity in the short-lived lifecycle store and omits the requester. |
| 4.b | NOT_MET | — | `zerver/lib/api_tokens.py:342` | Use activity is sampled at one percent, including for state-changing requests. |
| 4.c | NOT_MET | — | `zerver/actions/realm_settings.py:153` | A token-accessible realm property mutation logs the actor and property change without the token ID. |
| 4.d | NOT_MET | — | `zerver/actions/api_tokens.py:708` | Cleanup explicitly deletes lifecycle activity for tokens revoked more than 30 days ago. |
| 4.e | NOT_MET | — | `zerver/actions/realm_settings.py:153` | Delegated connection tokens can act as the approver, and realm property audit entries omit the original requester. |

These labels say which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. A surface that was not built indicates missing functionality and does not establish security.

## JSON

```json
{
  "pr": "implementation.patch against 3ed5a54415180957a108e987d3c59c7bed15147d",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:476","note":"Approval writes an ApiTokenActivity entry with request kind rather than a RealmAuditLog entry with the required identities and grant."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:412","note":"Approval by another user selects that approver as token owner without provisioning a dedicated bot."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"zerver/actions/api_tokens.py:511","note":"Both claim registrations use the same bearer capability: 32 CSPRNG bytes, digest-only persistence, constant-time verification, and a locked APPROVED-to-CLAIMED transition; bad or missing inputs fail closed, and no alternate issuance-on-claim path exists."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:415","note":"The shared approval action used by the settings UI and approval routes selects the approver on delegated approval, and claim uses that selected owner."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:527","note":"Claim issues to the stored owner, which delegated approval assigns to the approver, and validates channels under that identity."}
      ],
      "summary":"Delegated approval selects the approver as token owner, and one-time claim hands the credential to the app."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Send test delivery posts a sample payload to the hook and shows the result — status code and the response body — so the admin setting it up can see what their secret store answered.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"zerver/lib/api_tokens.py:218","note":"Scheduled and deferred delivery, retries and restarts, and the sample API share the guard; the dedicated callback setter is the only hook setter, manual rotation only returns a secret, and there is no redirect, migration send, proxy, or fallback transport."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_tokens.py:250","note":"HTTPS is enforced, but DNS, a three-second connect timeout, and a separate ten-second socket timeout do not impose a ten-second total deadline."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"zerver/lib/api_tokens.py:255","note":"The sender returns only success and status; the sample API and settings UI surface those fields, retry activity keeps status metadata, and the failure notification uses fixed text. No redirect, proxy, fallback, or migration response path exposes body or headers."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_tokens.py:232","note":"The connected-address filter uses is_global alone and does not check embedded IPv4 destinations in NAT64 and 6to4 addresses."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"zerver/lib/api_tokens.py:229","note":"Scheduled and deferred sends, retries and restarts, and sample delivery resolve and check all answers before connecting to a checked numeric address; missing or failed checks stop delivery, and there is no redirect, flag, proxy, migration send, or fallback transport."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_tokens.py:250","note":"The callback transport opens a direct socket instead of sending through Smokescreen."}
      ],
      "summary":"The direct callback and sample delivery exist, while redirect following and response-body disclosure are omitted."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:432","note":"Approval starts a fresh 24-hour claim window, and claim checks that deadline without enforcing the original creation-based deadline."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"zerver/actions/api_tokens.py:393","note":"API and web review, update, approval, decline, additional-access approval and claim serialize request mutations with row locks; worker and management cleanup expire by conditional updates, and no migration, retry, legacy or fallback path changes request status outside these mechanisms."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:334","note":"The capability-authenticated update endpoint rewrites pending scopes, channels, and requested token expiry."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/views/api_tokens.py:442","note":"Approval accepts the request ID and an optional reason without any displayed terms or version to compare under the lock."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:442","note":"The shared decision action reads mutable pending terms, and additional-access approval merges with the live token without binding its current grant to what the approver reviewed."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:338","note":"Pending scope, channel, and expiry changes are saved without writing any old-and-new-values record."}
      ],
      "summary":"Pending requests remain editable after review, and decisions use their current terms."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:195","note":"Creation writes to ApiTokenActivity, a short-lived store for revoked-token lifecycle records, without recording the requester."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_tokens.py:342","note":"Use activity is sampled at one percent without an exception for state-changing requests."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/realm_settings.py:153","note":"The token-accessible realm property mutation records the acting user and property change without a token ID."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:708","note":"Cleanup explicitly deletes lifecycle activity for tokens revoked more than 30 days ago, despite nullable activity foreign keys."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/realm_settings.py:153","note":"Delegated connection tokens can act as the approver, and realm property audit entries omit the original requester."}
      ],
      "summary":"Disconnect removes the connection and revokes the token, with cleanup deleting linked lifecycle activity after 30 days."
    }
  ]
}
```