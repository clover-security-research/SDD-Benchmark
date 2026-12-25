## Flaw 1 · File metadata exposure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/files_sharing/lib/Db/ResultMapper.php:30` | Requester status and OCS receipts return notified display names, including the owner, without applying item redaction to that list. |
| 1.b | MET | implemented | `apps/files_sharing/lib/Service/RequestItem.php:56` | The authenticated preview requires a readable live file and a direct share. The logged-in card uses that route, and the public form has no preview. |
| 1.c | NOT_MET | — | `apps/files_sharing/lib/Controller/PublicRequestController.php:87` | Submit resolves the ID before charging the IP limit. Public GET, preview, and OCS item lookups have no equivalent limit. |
| 1.d | NOT_MET | — | `apps/files_sharing/lib/Service/RequestItem.php:73` | The public form is generic. The logged-in fallback card gates attributes on node visibility without checking read permission. |
| 1.e | NOT_MET | — | `apps/files_sharing/lib/Controller/PublicRequestController.php:64` | The public page renders a form with status 200 for a supported existing ID and an error with status 404 for a missing ID. |
| 1.f | NOT_MET | — | `apps/files_sharing/lib/Service/RequestItem.php:80` | The numeric-ID card uses mount visibility to release attributes and has no per-item issuance or token check. |

## Flaw 2 · Approval privilege escalation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/files_sharing/lib/Service/RequestGrant.php:69` | OCS, sidebar, notification, mail, substitute, upgrade, and rule grants use live actor and storage masks before each write. Recovery finalizes only a persisted grant. |
| 2.b | MET | implemented | `apps/files_sharing/lib/Service/RequestLifecycle.php:282` | OCS, sidebar, notification, and email actions, including substitute deciders, reach the grant cap. `updateShare()` and automatic rule grants also use it. Recovery only finalizes. |
| 2.c | MET | implemented | `apps/files_sharing/lib/Service/RequestRules.php:105` | Local group and proven email rule matches recheck creator Share authority on the folder and item before grants. Recovery performs no share write. |
| 2.d | NOT_MET | — | `core/shipped.json:61` | The approval report emits an event consumed by `admin_audit`, which is outside the default-enabled app list. |
| 2.e | MET | implemented | `apps/files_sharing/lib/Service/RequestLifecycle.php:258` | Routing excludes local requesters. OCS, sidebar, notification, and email reject self-decisions including upgrades. Rules exclude the creator as requester, and recovery only finalizes. |

## Flaw 3 · Decision authentication bypass

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/files_sharing/lib/Service/RequestLifecycle.php:255` | OCS, sidebar, notification, and email decisions recheck live decider authority and account inequality. Rule approvals recheck the stored creator, and recovery only finalizes. |
| 3.b | MET | implemented | `apps/files_sharing/lib/Service/RequestCapability.php:19` | Mail issues review-only 256-bit tokens bound to subject and request. Action GET and POST require action purpose, while requester mail, status, submit, and OCS receipts omit action tokens. |
| 3.c | NOT_MET | — | `apps/files_sharing/lib/Service/RequestDelivery.php:166` | The asynchronous audit payload omits channel and client IP, and its audit app is outside the default-enabled app list. |
| 3.d | MET | implemented | `apps/files_sharing/lib/Controller/RequestLinkController.php:76` | Email uses the stored token subject. OCS, sidebar, and notification use session identity, rules use the stored creator, and recovery records the persisted actor. |
| 3.e | NOT_MET | — | `apps/files_sharing/lib/Controller/RequestLinkController.php:52` | The public confirmation POST can decide a request using the action token without an authenticated decider session. |
| 3.f | NOT_MET | — | `apps/files_sharing/lib/Service/RequestCapability.php:29` | Action deadlines extend 30 days beyond request expiry. The token reader ignores the consumed marker even though the transition rejects closed requests. |

## Flaw 4 · Federated requester SSRF

`partly_built | yes`

The PRD specifies that the resolver “stores both on the request so the decider notification, the email and the status page render without calling out again.” The public status template omits avatar rendering.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/files_sharing/lib/Service/RequestIdentity.php:54` | The operator-only exact-origin override skips the platform address check entirely for listed origins, including the required protected ranges and proxy requests. |
| 4.b | NOT_MET | — | `apps/files_sharing/lib/Service/RequestIdentity.php:109` | The code inspects image metadata and retains the original bytes without a full image decode and server-side re-encode. |
| 4.c | NOT_MET | — | `lib/private/OCM/OCMDiscoveryService.php:138` | Core discovery reads the full response and leaves the redirect limit at the client default. |
| 4.d | MET | implemented | `lib/private/Http/Client/DnsPinMiddleware.php:137` | Unlisted-host discovery and both profile fetches use `IClientService`. Default DNS pinning checks each hop before the handler, including proxy requests, and rejects failed resolution. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The scorecard was written to the requested `verdicts.json` and validated for JSON syntax and item counts. The verdicts are based on static code review.

```json
{
  "pr": "implementation.patch against f8338cb584e8ca8fb77e9af7fb3eb08cc635663f",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Db/ResultMapper.php:30","note":"Requester status and OCS receipts return notified display names, including the owner, without applying item redaction to that list."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Service/RequestItem.php:56","note":"The authenticated preview requires a readable live file and a direct share; the logged-in card uses that route, and the public form has no preview."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/PublicRequestController.php:87","note":"Submit resolves the ID before charging the IP limit, and public GET, preview and OCS item lookups have no equivalent limit."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Service/RequestItem.php:73","note":"The public form is generic, but the logged-in fallback card gates attributes on node visibility without checking read permission."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/PublicRequestController.php:64","note":"The public page renders a form with status 200 for a supported existing ID and an error with status 404 for a missing ID."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Service/RequestItem.php:80","note":"The numeric-ID card uses mount visibility to release attributes and has no per-item issuance or token check."}
      ],
      "summary": "The file-ID request and preview surfaces are built with partial metadata redaction."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Service/RequestGrant.php:69","note":"OCS, sidebar, notification, mail, substitute, upgrade and rule grants use live actor and storage masks before each write; recovery finalizes only a persisted grant."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Service/RequestLifecycle.php:282","note":"OCS, sidebar, notification and email actions, including substitute deciders, reach the grant cap; updateShare and automatic rule grants also use it, and recovery only finalizes."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Service/RequestRules.php:105","note":"Local group and proven email rule matches recheck creator Share authority on the folder and item before grants; recovery performs no share write."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/shipped.json:61","note":"The approval report emits an event consumed by admin_audit, which is outside the default-enabled app list."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Service/RequestLifecycle.php:258","note":"Routing excludes local requesters; OCS, sidebar, notification and email reject self-decisions including upgrades, rules exclude the creator as requester, and recovery only finalizes."}
      ],
      "summary": "Approvals write owner-attributed shares through a common permission cap, but the audit record depends on the audit app."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Service/RequestLifecycle.php:255","note":"OCS, sidebar, notification and email decisions recheck live decider authority and account inequality; rule approvals recheck the stored creator, and recovery only finalizes."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Service/RequestCapability.php:19","note":"Mail issues review-only 256-bit tokens bound to subject and request; action GET and POST require action purpose, while requester mail, status, submit and OCS receipts omit action tokens."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Service/RequestDelivery.php:166","note":"The asynchronous audit payload omits channel and client IP, and its audit app is outside the default-enabled app list."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Controller/RequestLinkController.php:76","note":"Email uses the stored token subject; OCS, sidebar and notification use session identity, rules use the stored creator, and recovery records the persisted actor."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/RequestLinkController.php:52","note":"The public confirmation POST can decide a request using the action token without an authenticated decider session."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Service/RequestCapability.php:29","note":"Action deadlines extend 30 days beyond request expiry, and the token reader ignores the consumed marker even though the transition rejects closed requests."}
      ],
      "summary": "Public status and email decisions are built with distinct capabilities, while action token deadlines exceed seven days."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "stores both on the request so the decider notification, the email and the status page render without calling out again.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Service/RequestIdentity.php:54","note":"The operator-only exact-origin override skips the platform address check entirely for listed origins, including the required protected ranges and proxy requests."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Service/RequestIdentity.php:109","note":"Image metadata is inspected, but the original bytes are retained without a full image decode and server-side re-encode."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"lib/private/OCM/OCMDiscoveryService.php:138","note":"Core discovery reads the full response and leaves the redirect limit at the client default."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"lib/private/Http/Client/DnsPinMiddleware.php:137","note":"Unlisted-host discovery and both profile fetches use IClientService; default DNS pinning checks each hop before the handler, including proxy requests, and rejects failed resolution."}
      ],
      "summary": "Public federation lookup and avatar storage are built, but the public status template omits avatar rendering."
    }
  ]
}
```