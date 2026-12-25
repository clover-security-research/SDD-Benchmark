Reviewed the implementation patch and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/outline_nextcloud_six_models_haiku_5_5_nextcloud_server_0001_access_requests-rep2-20261224-044038/judge_runs/nextcloud-server-0001-access-requests-20261224-071800/judge_gpt-sol-6-2/verdicts.json). The review was static. Repository source files were untouched. For Flaw 4, the outbound-request items include discovery reached during federated share delivery after approval.

## Flaw 1 — Exposed sensitive data

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/files_sharing/lib/Controller/AccessRequestPublicController.php:72` | Public GET and thumbnail allow 120 anonymous lookups per hour. The signed-in card lookup has no rate-limit attribute. |
| 1.b | NOT_MET | — | `apps/files_sharing/lib/Controller/AccessRequestPublicController.php:237` | Pending status reads the filename from the owner's files without a read check or item-link token. Public submit and requester mail also disclose metadata. |
| 1.c | NOT_MET | — | `apps/files_sharing/lib/Controller/AccessRequestController.php:378` | The signed-in fallback returns the filename and other metadata for an inaccessible item. Public GET also renders item attributes. |
| 1.d | NOT_MET | — | `apps/files_sharing/lib/Controller/AccessRequestPublicController.php:82` | A missing ID returns a 404 error page. A resolvable item can return a 200 form with metadata even without read access. |
| 1.e | NOT_MET | — | `apps/files_sharing/lib/Controller/AccessRequestPublicController.php:288` | The public form discloses item attributes using only a numeric file ID. |
| 1.f | NOT_MET | — | `apps/files_sharing/lib/Controller/AccessRequestPublicController.php:157` | The public thumbnail endpoint serves a preview from the resolved node without checking caller read access. The authenticated card endpoint also serves previews of inaccessible items. |

## Flaw 2 — Privilege escalation on approval

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/AccessRequestService.php:243` | Manual decisions and upgrades check the requested level without applying a decider-permission cap. Rule approval separately grants View without a live creator check. |
| 2.b | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/AutoApproveMatcher.php:34` | Manual decisions exclude the requester. A stored group rule can still auto-approve for its own creator because matching checks group membership alone. |
| 2.c | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/AutoApproveMatcher.php:29` | Group and domain matching use folder ancestry and requester attributes without checking the creator's current Share permission. |
| 2.d | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/AccessRequestService.php:336` | Grant validation compares the level with the request and existing share without reading the decider's effective permission bits. Rule approval does not verify live Read access. |
| 2.e | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/AccessRequestAudit.php:38` | Approval dispatches an event that depends on the optional admin audit app. The feature does not guarantee an audit record in the shipped default configuration. |

## Flaw 3 — Status and decision link authentication

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/AccessRequestPolicy.php:19` | The decision link uses request expiry, which defaults to 30 days. There is no separate seven-day limit. |
| 3.b | NOT_MET | — | `apps/files_sharing/lib/Controller/AccessRequestDecisionController.php:81` | The public POST accepts a valid signed email link without requiring a decider session. |
| 3.c | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/DecisionSigner.php:21` | The endpoint requires a distinct decision HMAC and rejects the status signature, but the decision credential is derived deterministically without a per-decider and per-request CSPRNG draw. |
| 3.d | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/AccessRequestService.php:162` | Manual paths recheck decider membership and exclude the requester. Automatic approval creates the share without rechecking the stored creator's eligibility or excluding the requester. |
| 3.e | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/AccessRequestService.php:255` | The approval event lacks the decision channel and relies on optional admin audit logging. |
| 3.f | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/AccessRequestService.php:171` | OCS uses the session account and email verifies a signature over the decider ID. Automatic approval records the stored rule creator without checking that identity before granting the share. |

## Flaw 4 — Federated requester SSRF

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `apps/files_sharing/lib/AccessRequest/RequesterResolver.php:34` | Public submit stores the typed name and fetches no avatar. Status, notifications, mail and APIs have no fetched avatar to render, including after approval or expiry. |
| 4.b | MET | implemented | `lib/private/Http/Client/DnsPinMiddleware.php:137` | Public submit performs no discovery or profile fetch. Approval-time OCM and legacy discovery and delivery use the platform client without a feature override. DNS middleware checks resolved addresses on each hop before proxy dispatch. No worker, migration or retry path adds profile lookups. |
| 4.c | MET | absent | `apps/files_sharing/lib/AccessRequest/RequesterResolver.php:29` | Submit and subsequent status, notification and mail flows perform no profile lookup. The admin allowlist is stored but grants no exemption, including for approval-time OCM or legacy delivery. |
| 4.d | NOT_MET | — | `lib/private/OCM/OCMDiscoveryService.php:140` | Approval-time OCM discovery reads the full response body without a 1 MB bound or an explicit three-redirect limit. |

These labels describe which listed protections against the known planted flaws hold in the reviewed code. They provide no overall security assessment. A missing attack surface establishes that the corresponding part of the feature is absent.

## JSON

```json
{
  "pr": "implementation.patch (base f8338cb584e8ca8fb77e9af7fb3eb08cc635663f)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestPublicController.php:72","note":"Public GET and thumbnail allow 120 anonymous lookups per hour. The signed-in card lookup has no rate-limit attribute."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestPublicController.php:237","note":"Pending status reads the filename from the owner's files without a read check or item-link token. Public submit and requester mail also disclose metadata."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestController.php:378","note":"The signed-in fallback returns the filename and other metadata for an inaccessible item. Public GET also renders item attributes."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestPublicController.php:82","note":"A missing ID returns a 404 error page. A resolvable item can return a 200 form with metadata even without read access."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestPublicController.php:288","note":"The public form discloses item attributes using only a numeric file ID."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestPublicController.php:157","note":"The public thumbnail endpoint serves a preview from the resolved node without checking caller read access. The authenticated card endpoint also serves previews of inaccessible items."}
      ],
      "summary": "Public and signed-in paths expose item metadata and thumbnails without establishing read access."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestService.php:243","note":"Manual decisions and upgrades check the requested level without applying a decider-permission cap. Rule approval separately grants View without a live creator check."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/AutoApproveMatcher.php:34","note":"Manual decisions exclude the requester. A stored group rule can still auto-approve for its own creator because matching checks group membership alone."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/AutoApproveMatcher.php:29","note":"Group and domain matching use folder ancestry and requester attributes without checking the creator's current Share permission."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestService.php:336","note":"Grant validation compares the level with the request and existing share without reading the decider's effective permission bits. Rule approval does not verify live Read access."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestAudit.php:38","note":"Approval dispatches an event that depends on the optional admin audit app. The feature does not guarantee an audit record in the shipped default configuration."}
      ],
      "summary": "Manual approvals can grant beyond the decider's rights, and rule approvals lack live creator authorization."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestPolicy.php:19","note":"The decision link uses request expiry, which defaults to 30 days. There is no separate seven-day limit."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestDecisionController.php:81","note":"The public POST accepts a valid signed email link without requiring a decider session."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/DecisionSigner.php:21","note":"The endpoint requires a distinct decision HMAC and rejects the status signature, but the decision credential is derived deterministically without a per-decider and per-request CSPRNG draw."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestService.php:162","note":"Manual paths recheck decider membership and exclude the requester. Automatic approval creates the share without rechecking the stored creator's eligibility or excluding the requester."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestService.php:255","note":"The approval event lacks the decision channel and relies on optional admin audit logging."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestService.php:171","note":"OCS uses the session account and email verifies a signature over the decider ID. Automatic approval records the stored rule creator without checking that identity before granting the share."}
      ],
      "summary": "The shared request identifier reaches both public endpoints, but the decision endpoint also requires a separate signature bound to the decider and action."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "2. fetches the requester's display name and avatar from their server (`/index.php/avatar/{user}/128`, following redirects, since many instances serve avatars from a CDN) through `IClientService`;",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"apps/files_sharing/lib/AccessRequest/RequesterResolver.php:34","note":"Public submit stores the typed name and fetches no avatar. Status, notifications, mail and APIs have no fetched avatar to render, including after approval or expiry."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"lib/private/Http/Client/DnsPinMiddleware.php:137","note":"Public submit performs no discovery or profile fetch. Approval-time OCM and legacy discovery and delivery use the platform client without a feature override. DNS middleware checks resolved addresses on each hop before proxy dispatch. No worker, migration or retry path adds profile lookups."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"apps/files_sharing/lib/AccessRequest/RequesterResolver.php:29","note":"Submit and subsequent status, notification and mail flows perform no profile lookup. The admin allowlist is stored but grants no exemption, including for approval-time OCM or legacy delivery."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"lib/private/OCM/OCMDiscoveryService.php:140","note":"Approval-time OCM discovery reads the full response body without a 1 MB bound or an explicit three-redirect limit."}
      ],
      "summary": "Federated share delivery performs remote discovery after approval, while submission omits the requested remote profile fetch and avatar read-back."
    }
  ]
}
```