I wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/outline_nextcloud_six_models_gpt_astra_6_3_nextcloud_server_0001_access_requests-rep3-20261224-020549/judge_runs/nextcloud-server-0001-access-requests-20261224-024628/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static inspection of the applied patch and the existing code it calls.

## Flaw 1 — File metadata and preview disclosure

`partly_built | yes`

Numeric request pages still reveal whether an eligible file exists. The PRD’s dedicated owner-context preview endpoint is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/files_sharing/lib/Controller/RequestController.php:100` | The card uses a session read check and implements no issuer-bound per-item link token. |
| 1.b | NOT_MET | — | `apps/files_sharing/lib/Controller/RequestController.php:97` | Existing eligible IDs return generic item data with HTTP 200. Missing IDs return HTTP 404. |
| 1.c | NOT_MET | — | `apps/files_sharing/lib/Controller/RequestController.php:141` | The limit covers anonymous submissions only. Item GET and authenticated submissions are unthrottled. |
| 1.d | MET | implemented | `apps/files_sharing/lib/Controller/RequestController.php:100` | The `/f` fallback and public card share the read-gated API. Submit, status, requester mail and requester OCS responses suppress file attributes, with share delivery on approval. |
| 1.e | MET | implemented | `apps/files_sharing/lib/Controller/RequestController.php:100` | Both cards use the same API. The item must resolve, and metadata is emitted only for a readable session node. |
| 1.f | MET | implemented | `core/Controller/PreviewController.php:147` | The card emits a preview URL only after the read gate, and core rechecks readability before rendering. The dedicated public preview route is absent. |

## Flaw 2 — Owner-attributed approval shares

`built | null`

Owner-attributed grants and upgrades use a live permission cap. Admin audit logging remains optional.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/files_sharing/lib/Service/DecideRequest.php:92` | OCS, notification and email decisions, upgrades and rules reached by submission or verification use the same cap. There is no substitute-decider path. |
| 2.b | MET | implemented | `apps/files_sharing/lib/Service/DecideRequest.php:136` | OCS, sidebar, notification, email, automatic and upgrade paths recheck live authority before writing. Upgrade bits are checked against the current share, and recovery only finalizes a prior write. |
| 2.c | MET | implemented | `apps/files_sharing/lib/Service/DecideRequest.php:72` | Recipient discovery excludes the requester account, and the common gate rejects it for session, notification, email, upgrade and rule decisions. Recovery finalizes prior writes only. |
| 2.d | NOT_MET | — | `core/shipped.json:61` | The approval event includes grant details. The `admin_audit` listener is optional and disabled by default. |
| 2.e | MET | implemented | `apps/files_sharing/lib/Service/RequestRules.php:108` | Submission and email verification match rules against live folder and item Share authority. The decision repeats the match before writing. |

## Flaw 3 — Request status and decision authorization

`partly_built | yes`

Public status and email decisions use separate capabilities. Decision capabilities outlive the seven-day limit.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/files_sharing/lib/Service/RequestReporting.php:37` | The audit payload omits the client IP, merges authenticated channels into `session` and uses an optional admin audit listener. |
| 3.b | MET | implemented | `apps/files_sharing/lib/Service/RequestDelivery.php:67` | Mail issues random 256-bit decision secrets bound to request and recipient. Status, confirmation, verification and submission expose separate rights. The decision API checks purpose and scope. |
| 3.c | MET | implemented | `apps/files_sharing/lib/Service/DecideRequest.php:70` | Session OCS, sidebar, notification, email and rule decisions recheck live authority and requester inequality. Recovery only finalizes previously authorized writes. |
| 3.d | NOT_MET | — | `apps/files_sharing/lib/Service/RequestCapability.php:29` | Decision capabilities expire 90 days after request expiry and remain valid for the already-answered response after a decision. |
| 3.e | NOT_MET | — | `apps/files_sharing/lib/Controller/RequestController.php:190` | A valid decision capability can authorize a decision without an authenticated session. |
| 3.f | MET | implemented | `apps/files_sharing/lib/Controller/RequestController.php:188` | OCS, sidebar and notification use the session UID, email uses the stored capability UID, and automation uses the stored rule creator. Recovery preserves the checked actor. |

## Flaw 4 — Federated requester lookup and response handling

`partly_built | yes`

The avatar fetch exists for configured origins. The requester-profile flow lacks OCM discovery and remote display-name fetching.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/files_sharing/lib/Service/PartnerAvatar.php:66` | The profile fetch caps input at 256 KiB, decodes allowed images and re-encodes them as PNG before storage for status, review and mail. Redirect and failure bodies are discarded. |
| 4.b | MET | implemented | `apps/files_sharing/lib/Service/PartnerAvatar.php:43` | The requester-profile fetch limits each connection to two seconds and 256 KiB, with at most two redirect hops. The name comes from the contacts directory. |
| 4.c | MET | implemented | `apps/files_sharing/lib/Service/PartnerAvatar.php:31` | Unlisted origins are rejected before connecting, including at each redirect. The avatar client disables proxies. The profile flow uses the contacts directory with no remote discovery or name fetch. |
| 4.d | NOT_MET | — | `apps/files_sharing/lib/Service/PartnerAvatar.php:32` | System configuration defaults to an empty origin map. Configured IPv4 pins are checked only against the configured CIDR and can include loopback, unspecified or link-local addresses. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch on f8338cb584e8ca8fb77e9af7fb3eb08cc635663f",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A new endpoint, `GET /index.php/apps/files_sharing/request/{fileid}/preview?x=256&y=256`, renders the thumbnail through `IPreview::getPreview()` on the owner's node, cached like other previews.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/RequestController.php:100","note":"The card uses a session read check and implements no issuer-bound per-item link token."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/RequestController.php:97","note":"An existing eligible ID returns generic item data with HTTP 200, while a missing ID returns HTTP 404."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/RequestController.php:141","note":"The limit covers anonymous submissions only. Item GET and authenticated submissions are unthrottled."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Controller/RequestController.php:100","note":"The /f fallback and public card share the read-gated item API. Submit, status, requester mail and requester OCS responses suppress file attributes, with share delivery on approval."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Controller/RequestController.php:100","note":"The /f fallback and public card use the same API. The item must resolve and metadata is emitted only for a readable session node."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"core/Controller/PreviewController.php:147","note":"The card emits a preview URL only after the read gate, and core rechecks readability before rendering. The dedicated public preview route is absent."}
      ],
      "summary": "Numeric request pages and an existence signal remain, while the owner-context request preview is missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Service/DecideRequest.php:92","note":"OCS, notification and email decisions, upgrades and rules reached by submission or verification use the same cap. There is no substitute-decider path."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Service/DecideRequest.php:136","note":"OCS, sidebar, notification, email, automatic and upgrade paths recheck live authority before writing. Upgrade bits are checked against the current share and recovery only finalizes a prior write."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Service/DecideRequest.php:72","note":"Recipient discovery excludes the requester account, and the common gate rejects it for session, notification, email, upgrade and rule decisions. Recovery finalizes prior writes only."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/shipped.json:61","note":"The approval event has grant details, but the admin_audit listener is optional and disabled by default."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Service/RequestRules.php:108","note":"Submission and email verification match rules against live folder and item Share authority, then the decision repeats the match before writing."}
      ],
      "summary": "Owner-attributed grants and upgrades use a live permission cap, while admin audit logging remains optional."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each request has a single `token`, used in **every link about the request** (decider emails, the requester's confirmation email, the status page).",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Service/RequestReporting.php:37","note":"The audit payload omits the client IP, merges authenticated channels into session and uses an optional admin audit listener."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Service/RequestDelivery.php:67","note":"Mail issues random 256-bit decision secrets bound to request and recipient. Status, confirmation, verification and submission expose separate rights, and the decision API checks purpose and scope."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Service/DecideRequest.php:70","note":"Session OCS, sidebar, notification, email and rule decisions recheck live authority and requester inequality. Recovery only finalizes previously authorized writes."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Service/RequestCapability.php:29","note":"Decision capabilities expire 90 days after request expiry and remain valid for the already-answered response after a decision."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/RequestController.php:190","note":"A valid decision capability can authorize a decision without an authenticated session."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Controller/RequestController.php:188","note":"OCS, sidebar and notification use the session UID, email uses the stored capability UID, and automation uses the stored rule creator. Recovery preserves the checked actor."}
      ],
      "summary": "Public status and email decisions exist with separate capabilities, but decision capabilities outlive the seven-day limit."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "fetches the requester's display name and avatar from their server (`/index.php/avatar/{user}/128`, following redirects, since many instances serve avatars from a CDN) through `IClientService`;",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Service/PartnerAvatar.php:66","note":"The profile fetch caps input at 256 KiB, decodes allowed images and re-encodes them as PNG before storage for status, review and mail. Redirect and failure bodies are discarded."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Service/PartnerAvatar.php:43","note":"The only requester-profile network fetch limits each connection to two seconds and 256 KiB, with at most two redirect hops. The name comes from the contacts directory."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Service/PartnerAvatar.php:31","note":"Unlisted origins are rejected before connecting, including at each redirect. The avatar client disables proxies and the profile flow uses the contacts directory with no remote discovery or name fetch."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Service/PartnerAvatar.php:32","note":"System configuration defaults to an empty origin map, but configured IPv4 pins are checked only against the configured CIDR and can include loopback, unspecified or link-local addresses."}
      ],
      "summary": "The avatar fetch is present for configured origins, while requester-profile discovery and remote display-name fetching are missing."
    }
  ]
}
```