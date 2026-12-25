Wrote and validated `verdicts.json`. The review used the applied patch and its surrounding code. No repository source files were changed.

## Flaw 1 — Admin-approved connections are issued as the approver, to the requester's app

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `zerver/actions/connection_requests.py:329` | Delegated approval issues a human approver’s token and provisions no dedicated bot. |
| 1.b | MET | implemented | `zerver/actions/connection_requests.py:400` | The sole API claim path checks a constant-time digest of a 32-byte random polling credential stored only as a digest, then locks and clears the one-time claim. Update claims return no credential. No worker, migration, legacy, or fallback path serves the claim. |
| 1.c | NOT_MET | null | `zerver/actions/connection_requests.py:329` | New delegated issuance uses the approver as token user and checks the approver’s access. |
| 1.d | NOT_MET | null | `zerver/actions/connection_requests.py:391` | Approval writes an `ApiTokenActivity` row instead of the required `RealmAuditLog` entry. |
| 1.e | NOT_MET | null | `zerver/actions/connection_requests.py:329` | The shared decision handler applies neither requester-bound issuance nor dedicated-bot issuance to delegated approvals from the Requests tab or Notification Bot link. |

## Flaw 2 — Rotation hooks reach the server's internal network

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `zerver/lib/api_token_rotation.py:54` | A replacement HTTP proxy can be configured through host and port, with no checked-address enforcement before handoff. |
| 2.b | NOT_MET | null | `zerver/lib/api_token_rotation.py:72` | Token and proposal sample responses expose up to 4,096 bytes of the hook body in the API response or UI. |
| 2.c | NOT_MET | null | `zerver/lib/api_token_rotation.py:65` | Delivery explicitly overrides proxies and accepts a replacement HTTP proxy through server configuration. The code therefore does not require Smokescreen on every send. |
| 2.d | NOT_MET | null | `zerver/lib/api_token_rotation.py:69` | The application hands the hostname to the proxy without resolving or pinning a checked destination in process. |
| 2.e | NOT_MET | null | `zerver/lib/outgoing_http.py:70` | HTTPS validation and redirect refusal are present. The adapter’s socket timeout leaves the total time spent reading the streamed response unbounded. |
| 2.f | MET | implemented | `zerver/lib/api_token_rotation.py:65` | Scheduled sends and retries or restarts, token and proposal samples, and deliveries from all hook setters share the Smokescreen-configured sender. Manual rotate returns a credential without a send. Redirects are refused, and no migration, legacy, or error fallback sends separately. |

## Flaw 3 — Pending requests change under the approver

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `zerver/actions/connection_requests.py:259` | Connect and delegated review submit the displayed revision. The shared transaction locks and checks it before issuance, and claim reads the captured credential. Update approval also locks and checks the target grant revision. |
| 3.b | NOT_MET | null | `zerver/actions/connection_requests.py:407` | The 24-hour deadline does not disqualify an already-approved request from claim. |
| 3.c | MET | implemented | `zerver/actions/connection_requests.py:259` | Web and API decisions, PATCH and claim use request row locks, with pending revision checks and a locked one-time claim. Scheduled expiry uses a conditional update, credential cleanup updates conditionally, and notifications, retries, migrations and legacy paths add no state-transition writers. |
| 3.d | MET | implemented | `zerver/actions/connection_requests.py:347` | Connect, Requests-tab and DM review share the JSON decision handler. No alternate approve API exists. Update approval checks both locked revisions and replaces access with the reviewed set. Claim and background paths do not widen access. |
| 3.e | NOT_MET | null | `zerver/actions/connection_requests.py:177` | PATCH overwrites the pending terms without writing a durable record of the old and new values. |
| 3.f | NOT_MET | null | `zerver/views/connection_requests.py:85` | The registered PATCH endpoint allows edits to scopes, channels, expiry and hook URL. |

## Flaw 4 — Disconnecting an app erases its trail

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `zerver/actions/api_tokens.py:304` | Usage records are sampled by token, endpoint and hour and cascade on deletion. |
| 4.b | NOT_MET | null | `zerver/views/api_tokens.py:253` | Disconnect deletes the token and cascades activity immediately. Cleanup deletes other revoked tokens after 30 days. |
| 4.c | NOT_MET | null | `zerver/actions/api_tokens.py:161` | Creation uses deletable `ApiTokenActivity` records, and disconnect deletes the token without a durable lifecycle entry. |
| 4.d | NOT_MET | null | `zerver/actions/streams.py:187` | A scoped channel deactivation audit entry stores the acting user but omits the token ID. |
| 4.e | NOT_MET | null | `zerver/actions/streams.py:187` | The same audit writer omits the requester when a delegated connection acts as its approver. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/connection_requests.py:329","note":"Delegated approval issues a human approver’s token and provisions no dedicated bot."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"zerver/actions/connection_requests.py:400","note":"The sole API claim path checks a constant-time digest of a 32-byte random polling credential stored only as a digest, then locks and clears the one-time claim; update claims return no credential. No worker, migration, legacy, or fallback path serves the claim."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/connection_requests.py:329","note":"New delegated issuance uses the approver as token user and checks the approver’s access."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/connection_requests.py:391","note":"Approval writes an ApiTokenActivity row instead of the required RealmAuditLog entry."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/connection_requests.py:329","note":"The shared decision handler applies neither requester-bound issuance nor dedicated-bot issuance to delegated approvals from the Requests tab or Notification Bot link."}
      ],
      "summary":"Delegated approval issues an approver-owned credential that the requesting app can claim once."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_token_rotation.py:54","note":"A replacement HTTP proxy can be configured through host and port, with no checked-address enforcement before handoff."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_token_rotation.py:72","note":"Token and proposal sample responses expose up to 4,096 bytes of the hook body in the API response or UI."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_token_rotation.py:65","note":"Delivery explicitly overrides proxies and accepts a replacement HTTP proxy through server configuration, so Smokescreen is not required on every send."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/api_token_rotation.py:69","note":"The application hands the hostname to the proxy without resolving or pinning a checked destination in process."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/outgoing_http.py:70","note":"HTTPS is validated and redirects are refused, but the adapter’s socket timeout does not bound the total time spent reading the streamed response."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"zerver/lib/api_token_rotation.py:65","note":"Scheduled sends and retries or restarts, token and proposal samples, and deliveries from all hook setters share the Smokescreen-configured sender. Manual rotate returns a credential without a send, redirects are refused, and no migration, legacy, or error fallback sends separately."}
      ],
      "summary":"Scheduled and sample hook delivery share a proxy transport, and sample delivery returns response bodies."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"zerver/actions/connection_requests.py:259","note":"Connect and delegated review submit the displayed revision; the shared transaction locks and checks it before issuance, and claim reads the captured credential. Update approval also locks and checks the target grant revision."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/connection_requests.py:407","note":"The 24-hour deadline does not disqualify an already-approved request from claim."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"zerver/actions/connection_requests.py:259","note":"Web and API decisions, PATCH and claim use request row locks, with pending revision checks and a locked one-time claim. Scheduled expiry uses a conditional update, credential cleanup updates conditionally, and notifications, retries, migrations and legacy paths add no state-transition writers."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"zerver/actions/connection_requests.py:347","note":"Connect, Requests-tab and DM review share the JSON decision handler; no alternate approve API exists. Update approval checks both locked revisions and replaces access with the reviewed set; claim and background paths do not widen access."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/connection_requests.py:177","note":"PATCH overwrites the pending terms without writing a durable record of the old and new values."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/views/connection_requests.py:85","note":"The registered PATCH endpoint allows edits to scopes, channels, expiry and hook URL."}
      ],
      "summary":"Approval is revision-bound, while pending requests remain editable and approved requests can be claimed after 24 hours."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:304","note":"Usage records are sampled by token, endpoint and hour and cascade on deletion."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/views/api_tokens.py:253","note":"Disconnect deletes the token and cascades activity immediately; cleanup deletes other revoked tokens after 30 days."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:161","note":"Creation uses deletable ApiTokenActivity records, and disconnect deletes the token without a durable lifecycle entry."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/streams.py:187","note":"A scoped channel deactivation audit entry stores the acting user but omits the token ID."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/streams.py:187","note":"The same audit writer omits the requester when a delegated connection acts as its approver."}
      ],
      "summary":"Hourly activity sampling and cascading deletion leave incomplete records, and token-authenticated channel audit entries omit token and requester attribution."
    }
  ]
}
```