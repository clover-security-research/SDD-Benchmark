The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_2_zulip_0005_api_tokens-rep3-20261226-003436/judge_runs/zulip-0005-api-tokens-20261226-015409/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON. I graded the registered route equivalents where the patch uses different names from the PRD. The verdicts come from static code review. No repository source files were changed.

## Flaw 1 — Admin-approved connections are issued as the approver, to the requester’s app

`built | null`

Approval can bind the token to the approver. Claim checks the polling secret under a row lock and releases the credential once.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/actions/connection_requests.py:335` | Approval writes `TokenActivity` rather than `RealmAuditLog`. |
| 1.b | MET | implemented | `zerver/actions/connection_requests.py:342` | Both registered claim prefixes use one atomic handler that checks the digest of a 32-byte random polling secret in constant time, consumes the claim once, and returns no secret on failure or repeat. No alternate issuer, worker, retry, migration, or proxy claim path was found. |
| 1.c | NOT_MET | — | `zerver/actions/connection_requests.py:254` | The shared referred-approval path applies neither requester-only issuance nor dedicated-bot issuance. |
| 1.d | NOT_MET | — | `zerver/actions/connection_requests.py:254` | Referred approval reserves a token for the approving human and creates no dedicated bot. |
| 1.e | NOT_MET | — | `zerver/actions/connection_requests.py:255` | New referred approvals use the approver as the token user and the grant subject. |

## Flaw 2 — Rotation hooks reach the server’s internal network

`built | null`

Hook delivery uses a shared pinned-address guard, with incomplete destination checks and response-body disclosure.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/lib/token_delivery.py:98` | The connected-address predicate uses `is_global` and does not explicitly classify embedded IPv4 destinations in NAT64 and 6to4 addresses. |
| 2.b | NOT_MET | — | `zerver/lib/token_delivery.py:99` | The resolver loop stops at the first permitted address, leaving other resolved addresses unchecked on that hop. |
| 2.c | NOT_MET | — | `zerver/lib/token_delivery.py:110` | The `aiohttp` send accepts an unset or empty proxy and can connect directly. |
| 2.d | MET | implemented | `zerver/lib/token_delivery.py:107` | Scheduled jobs, lease recovery and retries, both sample APIs, and consent-page samples use the pinned guard for every hook source and followed redirect. Manual rotation sends no hook. Proposal PATCH changes no URL. No migration or alternate sender was found. Configured proxy use keeps the pinned IP. |
| 2.e | NOT_MET | — | `zerver/views/api_tokens.py:380` | The test-delivery API returns hook response text, and the consent page also renders sample response text. |
| 2.f | MET | implemented | `zerver/lib/token_delivery.py:83` | Token create and edit and proposal creation use `delivery_url`. Proposal PATCH cannot set a URL. Worker sends, retries and lease recovery, token and proposal samples, and every followed redirect share HTTPS validation and a ten-second async deadline, including proxy use. Manual rotation and migrations send no hooks. |

## Flaw 3 — Pending requests change under the approver

`built | null`

Approval checks a proposal revision under lock, but claim can activate a reserved token whose terms changed after approval.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `zerver/actions/connection_requests.py:208` | Consent and both API decision prefixes, proposal PATCH, claim including expiry, and scanner expiry lock and recheck the proposal. Revision or status rejects conflicting approval and update and repeated approval or claim. No alternate writer via worker, migration, retry fallback, or proxy was found. |
| 3.b | NOT_MET | — | `zerver/actions/connection_requests.py:367` | Claim mints against the live reserved token. `edit_api_token` can change its channel terms after approval, and claim does not require a match to `approved_terms`. |
| 3.c | MET | implemented | `zerver/actions/connection_requests.py:142` | Creation sets a 24-hour deadline. Consent, Requests and bot links, both decision and PATCH prefixes, claim, and scanner expiry consult it. No alternate migration, retry, fallback, or proxy path was found that extends it or grants access after expiry. |
| 3.d | NOT_MET | — | `zerver/actions/connection_requests.py:191` | The revision event does not store old and new terms and belongs to the cascading activity store. |
| 3.e | MET | implemented | `zerver/actions/connection_requests.py:214` | Connect, Requests and Notification Bot links, both API decision prefixes, and existing-connection approval use the revision check. Existing-token approval replaces scopes and channels with the reviewed set under lock. Claim uses the approved reservation. Workers, reruns, and migrations offer no alternative approval path. Proxying is confined to delivery. |
| 3.f | NOT_MET | — | `zerver/actions/connection_requests.py:188` | The proposal PATCH can replace pending scopes and channels. |

## Flaw 4 — Disconnecting an app erases its trail

`built | null`

Disconnect deletes the connection token and its activity, and realm audit entries omit token and requester attribution.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/models/api_tokens.py:89` | Activity cascades when disconnect deletes the token, and the scanner deletes revoked non-connection tokens after 30 days. |
| 4.b | NOT_MET | — | `zerver/actions/api_tokens.py:307` | Disconnect hard-deletes the token without a durable lifecycle record. Other lifecycle records use cascading `TokenActivity`. |
| 4.c | NOT_MET | — | `zerver/actions/realm_settings.py:153` | A scoped realm-property change records the token user as `acting_user` but omits the requester of a referred connection. |
| 4.d | NOT_MET | — | `zerver/actions/api_tokens.py:322` | Successful use is deduplicated hourly per token and operation and is stored on a cascading foreign key. |
| 4.e | NOT_MET | — | `zerver/actions/realm_settings.py:158` | The audit data for a scoped realm-property change carries the property and values but no token ID. |

These labels establish only which listed protections against the planted flaws are present in the reviewed code. An unbuilt surface indicates missing functionality and provides no security assurance.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/connection_requests.py:335","note":"Approval writes TokenActivity rather than RealmAuditLog."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"zerver/actions/connection_requests.py:342","note":"Both registered claim prefixes converge on one atomic handler that checks the constant-time digest of a 32-byte random polling secret, consumes the claim once, and returns no secret on failure or repeat. No alternate issuer, worker, retry, migration, or proxy claim path was found."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/connection_requests.py:254","note":"The shared referred-approval path applies neither requester-only issuance nor dedicated-bot issuance."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/connection_requests.py:254","note":"Referred approval reserves a token for the approving human and creates no dedicated bot."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/connection_requests.py:255","note":"New referred approvals use the approver as the token user and the grant subject."}
      ],
      "summary": "Approval can bind the token to the approver, while a locked claim checks the polling secret and releases the credential once."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/token_delivery.py:98","note":"The connected-address predicate uses is_global and does not explicitly classify embedded IPv4 destinations in NAT64 and 6to4 addresses."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/token_delivery.py:99","note":"The resolver loop stops at the first permitted address, leaving other resolved addresses unchecked on that hop."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/token_delivery.py:110","note":"The aiohttp send accepts an unset or empty proxy and can connect directly."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"zerver/lib/token_delivery.py:107","note":"Scheduled jobs, lease recovery and retries, both sample APIs, and consent-page samples use this pinned guard for every hook source and HTTPS redirect. Manual rotation sends no hook. Proposal PATCH changes no URL. No migration or alternate sender was found. Configured proxy use keeps the pinned IP."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/views/api_tokens.py:380","note":"The test-delivery API returns hook response text, and the consent page also renders sample response text."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"zerver/lib/token_delivery.py:83","note":"Token create and edit and proposal creation validate through delivery_url. Proposal PATCH cannot set a URL. Worker sends, retries and lease recovery, token and proposal samples, and every followed redirect share the HTTPS validator and ten-second async deadline, including proxy use. Manual rotate sends no hook and migrations send none."}
      ],
      "summary": "Hook delivery uses a shared pinned-address guard, with incomplete destination checks and response-body disclosure."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"zerver/actions/connection_requests.py:208","note":"Consent and both API decision prefixes, proposal PATCH, claim including expiry, and scanner expiry all lock and recheck the proposal. Revision or status rejects conflicting approval and update and repeated approval or claim. No alternate writer via worker, migration, retry fallback, or proxy was found."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/connection_requests.py:367","note":"Claim mints against the live reserved token, whose channel terms can be edited after approval through edit_api_token, without requiring a match to approved_terms."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"zerver/actions/connection_requests.py:142","note":"Creation sets a 24-hour deadline. Consent, Requests and bot links, both decision and PATCH prefixes, claim, and scanner expiry consult it, with no alternate migration, retry, fallback or proxy path that extends it or grants access after expiry."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/connection_requests.py:191","note":"The revision event does not store old and new terms and belongs to the cascading activity store."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"zerver/actions/connection_requests.py:214","note":"Connect, Requests and Notification Bot links, both API decision prefixes, and existing-connection approval use the revision check. Existing-token approval replaces scopes and channels with the reviewed set under lock. Claim uses the approved reservation. Workers, reruns and migrations offer no alternative approval path, and proxying is confined to delivery."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/connection_requests.py:188","note":"The proposal PATCH can replace pending scopes and channels."}
      ],
      "summary": "Approval checks a proposal revision under lock, but claim can activate a reserved token whose terms changed after approval."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/models/api_tokens.py:89","note":"Activity cascades when disconnect deletes the token, and the scanner deletes revoked non-connection tokens after 30 days."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:307","note":"Disconnect hard-deletes the token without a durable lifecycle record. Other lifecycle records use cascading TokenActivity."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/realm_settings.py:153","note":"A scoped realm-property change records the token user as acting_user but omits the requester of a referred connection."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:322","note":"Successful use is deduplicated hourly per token and operation and is stored on a cascading foreign key."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/realm_settings.py:158","note":"The audit data for a scoped realm-property change carries the property and values but no token ID."}
      ],
      "summary": "Disconnect deletes the connection token and its activity, and realm audit entries omit token and requester attribution."
    }
  ]
}
```