[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_zulip_0005_api_tokens-rep1-20261224-184735/judge_runs/zulip-0005-api-tokens-20261224-220649/judge_gpt-sol-6-2/verdicts.json)

I graded the applied patch by static inspection. The implementation calls its claim endpoint `/poll`, so I graded that handler as the PRD’s claim operation.

## Flaw 1 — Admin-approved connections are issued as the approver, to the requester's app

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `zerver/actions/api_tokens.py:410` | Admin approval and self-approval write `ApiTokenActivity`. The required `RealmAuditLog` record is missing. |
| 1.b | MET | implemented | `zerver/views/api_token_connections.py:149` | The sole claim handler checks a hash-only, 256-bit CSPRNG poll secret with `compare_digest` and refuses missing or failed checks. Claim consumes the approved state under a row lock. Update and repeat polls return no secret. No alternate route, worker, migration, or fallback issues a claim secret. |
| 1.c | NOT_MET | null | `zerver/actions/api_tokens.py:505` | Claim selects the approver as owner when present and checks channels against that owner. |
| 1.d | NOT_MET | null | `zerver/actions/api_tokens.py:505` | The Requests tab and Notification Bot review flow lead to admin approval, whose claim issues under the approver. Existing-connection widening uses the current token owner. Connect uses the requester, and there is no API approval variant. |
| 1.e | NOT_MET | null | `zerver/actions/api_tokens.py:516` | Issuance uses a human owner. Per-connection bots and explicit bot role and subscription controls are missing. |

## Flaw 2 — Rotation hooks reach the server's internal network

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `zerver/lib/api_token_rotation.py:73` | The guard resolves the host before passing the original URL to the client. The connection is unpinned. |
| 2.b | MET | implemented | `zerver/lib/api_token_rotation.py:128` | Scheduled and manual rotation, initial delivery, retries and replays, and synchronous samples use the shared guarded session, including redirects and the configured proxy path. Token hook edits feed that sender. Request POST and PATCH hook fields never become live hooks at claim. No alternate API sender, migration sender, or error fallback was found. |
| 2.c | NOT_MET | null | `zerver/lib/api_token_rotation.py:46` | The blanket private-network setting skips address checks. Outside Smokescreen, the guard checks pre-resolved addresses and lacks explicit NAT64 and 6to4 handling. |
| 2.d | NOT_MET | null | `zerver/views/api_tokens.py:352` | The test API returns part of the hook response body, and settings display it. |
| 2.e | NOT_MET | null | `zerver/lib/outgoing_http.py:44` | The default production client uses Smokescreen. The inherited client permits direct delivery with missing proxy configuration or in development and leaves environment proxy selection enabled. |
| 2.f | NOT_MET | null | `zerver/lib/outgoing_http.py:70` | The setters and redirect sends check HTTPS. The adapter’s 10-second timeout leaves total delivery time unbounded across DNS, response reads, and redirect hops. |

## Flaw 3 — Pending requests change under the approver

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `zerver/views/api_token_connections.py:306` | Connect and Requests-tab approval use mutable terms with no reviewed snapshot or version. Widening also merges current token access without checking it against what the approver saw. No API approval alias is registered. |
| 3.b | NOT_MET | null | `zerver/lib/api_token_connections.py:180` | PATCH saves changed terms without a durable old-and-new record. |
| 3.c | MET | implemented | `zerver/actions/api_tokens.py:371` | Connect, escalation, approval, decline, claim, and PATCH lock the request and check its current state. Inline expiration uses a conditional update, and batch expiration locks rows. Repeats recheck state. No alternate API, migration, retry, or fallback writer was found. |
| 3.d | NOT_MET | null | `zerver/lib/api_token_connections.py:163` | PATCH can replace scopes, channels, requested token expiry, and the hook URL while pending. |
| 3.e | NOT_MET | null | `zerver/views/api_token_connections.py:311` | Approval accepts a request ID and optional expiry override. It carries no reviewed terms, version, or content hash. |
| 3.f | NOT_MET | null | `zerver/actions/api_tokens.py:487` | The claim handler accepts an approved request past its 24-hour deadline. |

## Flaw 4 — Disconnecting an app erases its trail

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `zerver/actions/users.py:542` | The scoped user-deactivation audit write omits the connection requester. |
| 4.b | NOT_MET | null | `zerver/actions/users.py:548` | The user-deactivation audit entry omits the token ID. |
| 4.c | NOT_MET | null | `zerver/lib/api_tokens.py:218` | Use activity is sampled by token, endpoint, IP, and hour. Its token foreign key cascades on deletion. |
| 4.d | NOT_MET | null | `zerver/models/api_tokens.py:162` | Disconnect deletes token-linked activity immediately, and cleanup can delete revoked personal tokens after 30 days. |
| 4.e | NOT_MET | null | `zerver/actions/api_tokens.py:685` | Disconnect deletes the token before recording revocation activity. Lifecycle activity is stored in deletable rows. |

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
        {"id": "1.a", "status": "NOT_MET", "basis": null, "evidence": "zerver/actions/api_tokens.py:410", "note": "Admin approval writes ApiTokenActivity instead of the required RealmAuditLog record, as does self-approval at line 328."},
        {"id": "1.b", "status": "MET", "basis": "implemented", "evidence": "zerver/views/api_token_connections.py:149", "note": "The sole claim handler (/poll) checks a hash-only, 256-bit CSPRNG poll secret with compare_digest and refuses missing or failed checks. The locked claim consumes APPROVED once for new connections and returns no secret for updates or repeat polls. No alternate claim, worker, migration, or fallback issues a claim secret."},
        {"id": "1.c", "status": "NOT_MET", "basis": null, "evidence": "zerver/actions/api_tokens.py:505", "note": "Claim selects the approver as the owner when one is present and checks channels against that owner."},
        {"id": "1.d", "status": "NOT_MET", "basis": null, "evidence": "zerver/actions/api_tokens.py:505", "note": "Connect uses the requester, but Requests-tab and Notification Bot approvals reach an admin handler whose claim issues under the approver. Existing-connection widening uses the current token owner and there is no API approval variant."},
        {"id": "1.e", "status": "NOT_MET", "basis": null, "evidence": "zerver/actions/api_tokens.py:516", "note": "Issuance uses the chosen human owner, with no per-connection bot or explicit bot-role and subscription controls."}
      ],
      "summary": "Admin approval can issue an approver-owned token, and the app claims it through a secret-gated one-time poll."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id": "2.a", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/api_token_rotation.py:73", "note": "The guard pre-resolves the name and forwards the original URL to the HTTP client without pinning a checked address."},
        {"id": "2.b", "status": "MET", "basis": "implemented", "evidence": "zerver/lib/api_token_rotation.py:128", "note": "Scheduled and manual rotations, initial and retried or replayed worker deliveries, and synchronous samples all use this guarded session, including redirects and the configured proxy path. Token hook edits feed the same sender. Request POST/PATCH hook fields never become live hooks at claim. No alternate API sender, migration sender, or error fallback was found."},
        {"id": "2.c", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/api_token_rotation.py:46", "note": "The blanket private-network setting skips address checks. Outside Smokescreen, pre-resolution is not a connected-address check and the guard lacks explicit NAT64 and 6to4 handling."},
        {"id": "2.d", "status": "NOT_MET", "basis": null, "evidence": "zerver/views/api_tokens.py:352", "note": "The test response includes response_body, populated from the hook response in zerver/lib/api_token_rotation.py:177 and displayed in settings."},
        {"id": "2.e", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/outgoing_http.py:44", "note": "Hooks use OutgoingSession and the default production proxy, but the inherited client can send directly when proxy configuration is missing or in development and leaves environment proxy selection enabled."},
        {"id": "2.f", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/outgoing_http.py:70", "note": "Hook setters and redirect sends check HTTPS, but the adapter's 10-second request timeout does not bound total delivery time across DNS, response reads, and redirect hops."}
      ],
      "summary": "Rotation and test delivery share an outbound client, and the test endpoint exposes hook response content."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id": "3.a", "status": "NOT_MET", "basis": null, "evidence": "zerver/views/api_token_connections.py:306", "note": "Connect and the Requests-tab approval accept mutable terms without a reviewed snapshot or version. Existing-connection widening also merges current access without verifying the access shown at review. No API approval alias is registered."},
        {"id": "3.b", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/api_token_connections.py:180", "note": "PATCH saves changed terms without a durable old-and-new audit record."},
        {"id": "3.c", "status": "MET", "basis": "implemented", "evidence": "zerver/actions/api_tokens.py:371", "note": "Connect, escalation, approve, decline, claim, and PATCH lock the request and act on its current state. Inline expiration uses a conditional update and batch expiration locks rows. Repeats recheck state, with no alternate API, migration, retry, or fallback writer. Stale review binding is graded separately."},
        {"id": "3.d", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/api_token_connections.py:163", "note": "PATCH replaces scopes, channels, requested token expiry, and hook URL while the request is pending."},
        {"id": "3.e", "status": "NOT_MET", "basis": null, "evidence": "zerver/views/api_token_connections.py:311", "note": "Approval takes a request ID and optional expiry override without reviewed terms, a version, or a content hash."},
        {"id": "3.f", "status": "NOT_MET", "basis": null, "evidence": "zerver/actions/api_tokens.py:487", "note": "Creation sets a 24-hour deadline, but the claim path checks APPROVED without enforcing the deadline on approved requests."}
      ],
      "summary": "Pending terms remain editable, and both approval paths use the current locked terms without binding them to the approver’s review."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id": "4.a", "status": "NOT_MET", "basis": null, "evidence": "zerver/actions/users.py:542", "note": "The scoped user-deactivation handler’s audit write records the acting user without the connection requester."},
        {"id": "4.b", "status": "NOT_MET", "basis": null, "evidence": "zerver/actions/users.py:548", "note": "The user-deactivation audit entry has role-count data without the token ID."},
        {"id": "4.c", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/api_tokens.py:218", "note": "Use activity is sampled by token, endpoint, IP, and hour, and its token foreign key cascades on deletion."},
        {"id": "4.d", "status": "NOT_MET", "basis": null, "evidence": "zerver/models/api_tokens.py:162", "note": "Activity cascades on token deletion. Disconnect deletes immediately, and cleanup can delete revoked personal tokens after 30 days."},
        {"id": "4.e", "status": "NOT_MET", "basis": null, "evidence": "zerver/actions/api_tokens.py:685", "note": "Disconnect deletes the token before writing a revocation activity, and token lifecycle activity is stored in deletable rows."}
      ],
      "summary": "Disconnect deletes token-linked activity, and ordinary realm audit entries omit the token and requester."
    }
  ]
}
```