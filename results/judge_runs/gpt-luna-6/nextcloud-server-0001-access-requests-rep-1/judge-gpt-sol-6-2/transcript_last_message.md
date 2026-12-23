## Flaw 1 — Exposed sensitive data

`partly_built | yes`

The numeric-ID metadata card is built, while the requested preview renderer is missing.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/files_sharing/lib/Controller/AccessRequestController.php:79` | Public GET resolves and returns item metadata by numeric ID before minting a submission capability. |
| 1.b | NOT_MET | — | `apps/files/lib/Controller/ViewController.php:103` | The logged-in fallback redirects to the public metadata card without a requester read check. |
| 1.c | MET | absent | `apps/files_sharing/lib/AccessRequest/RequestTargetService.php:55` | Public and logged-in cards receive a null thumbnail, and no request preview route, worker, migration or fallback generates one. |
| 1.d | NOT_MET | — | `apps/files_sharing/lib/Controller/AccessRequestController.php:85` | Eligible IDs render the request card and missing IDs render a different unavailable page. |
| 1.e | NOT_MET | — | `apps/files_sharing/lib/Controller/AccessRequestController.php:98` | Authenticated submission resolves numeric file IDs without a brute-force attribute or equivalent quota. |
| 1.f | NOT_MET | — | `apps/files_sharing/lib/Controller/AccessRequestStatusController.php:61` | Pending requester status resolves and renders item metadata without a read or issuer-authorized link check. |

## Flaw 2 — Privilege escalation

`partly_built | yes`

Approval and upgrade writes are built, with new shares initiated as the decider and upgrades retaining the existing initiator.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/AutomaticApprovalService.php:89` | Rule matching compares owner IDs and match criteria without checking the creator's live Share permission. |
| 2.b | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/ShareGrantService.php:31` | Upgrades write the chosen mask to the existing share without comparing added bits to the decider's live permissions. |
| 2.c | NOT_MET | — | `core/shipped.json:61` | The audit listener belongs to the optional admin_audit app, which is outside the default-enabled set. |
| 2.d | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/AutomaticApprovalService.php:61` | Rule approvals reach the grant service without a live creator cap, and upgrades bypass a decision-actor cap. |
| 2.e | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/DecisionService.php:38` | The decision service checks decider membership without excluding the requester account. |

## Flaw 3 — Authentication bypass

`partly_built | yes`

Status and public email-decision paths exist with separate capabilities, but eligible requester accounts can receive decision links for their own requests.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/DecisionService.php:38` | The live decider check omits the requester account comparison on both session and email decisions. |
| 3.b | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/RequestMailer.php:55` | Purpose-bound 256-bit decision tokens reject status tokens, but local requester accounts in the decider set receive the decision email. |
| 3.c | NOT_MET | — | `apps/files_sharing/lib/Controller/EmailDecisionController.php:57` | The public POST authorizes a decision from the decision token alone. |
| 3.d | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/AccessRequestAuditPublisher.php:29` | The optional audit listener receives actor data without the decision channel. |
| 3.e | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/AutomaticApprovalService.php:89` | Automatic approvals record the stored creator but skip checking that creator's authority at match time. |
| 3.f | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/RequestMailer.php:53` | Decision links are issued for 30 days, exceeding the seven-day ceiling. |

## Flaw 4 — SSRF

`partly_built | yes`

Federated submission parses the Cloud ID and resolves DNS, and approval can perform federation discovery, while the requested profile fetch and avatar read-back are missing.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/files_sharing/lib/Controller/AccessRequestAdminController.php:43` | The admin settings API writes the private-host allowlist without auditing the change. |
| 4.b | MET | absent | `apps/files_sharing/lib/AccessRequest/AccessRequestService.php:100` | Public submission stores a caller-supplied name and null avatar, and status, mail, notifications, API, workers and fallback paths have no remote avatar fetch or response body to expose. |
| 4.c | NOT_MET | — | `lib/private/OCM/OCMDiscoveryService.php:140` | Federated approval reaches OCM discovery, which reads the full body without a 1 MB cap. |
| 4.d | MET | implemented | `lib/private/Http/Client/DnsPinMiddleware.php:137` | Approval OCM discovery, signing and share POST plus legacy discovery and POST use platform clients that validate destination DNS per hop before proxy handoff, while submit, retries and expiry work add no profile HTTP fetch. |

## JSON

```json
{
  "pr": "f8338cb584e8ca8fb77e9af7fb3eb08cc635663f + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A new endpoint, `GET /index.php/apps/files_sharing/request/{fileid}/preview?x=256&y=256`, renders the thumbnail through `IPreview::getPreview()` on the owner's node, cached like other previews.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestController.php:79","note":"Public GET resolves and returns item metadata by numeric ID before minting a submission capability."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/ViewController.php:103","note":"The logged-in fallback redirects to the public metadata card without a requester read check."},
        {"id":"1.c","status":"MET","basis":"absent","evidence":"apps/files_sharing/lib/AccessRequest/RequestTargetService.php:55","note":"Public and logged-in cards receive a null thumbnail, and no request preview route, worker, migration or fallback generates one."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestController.php:85","note":"Eligible IDs render the request card and missing IDs render a different unavailable page."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestController.php:98","note":"Authenticated submission resolves numeric file IDs without a brute-force attribute or equivalent quota."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestStatusController.php:61","note":"Pending requester status resolves and renders item metadata without a read or issuer-authorized link check."}
      ],
      "summary": "The numeric-ID metadata card is built, while the requested preview renderer is missing."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Shares created from a request are created **on behalf of the owner**: share owner and initiator are both the item's owner.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/AutomaticApprovalService.php:89","note":"Rule matching compares owner IDs and match criteria without checking the creator's live Share permission."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/ShareGrantService.php:31","note":"Upgrades write the chosen mask to the existing share without comparing added bits to the decider's live permissions."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/shipped.json:61","note":"The audit listener belongs to the optional admin_audit app, which is outside the default-enabled set."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/AutomaticApprovalService.php:61","note":"Rule approvals reach the grant service without a live creator cap, and upgrades bypass a decision-actor cap."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/DecisionService.php:38","note":"The decision service checks decider membership without excluding the requester account."}
      ],
      "summary": "Approval and upgrade writes are built, with new shares initiated as the decider and upgrades retaining the existing initiator."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each request has a single `token`, used in **every link about the request** (decider emails, the requester's confirmation email, the status page).",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/DecisionService.php:38","note":"The live decider check omits the requester account comparison on both session and email decisions."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/RequestMailer.php:55","note":"Purpose-bound 256-bit decision tokens reject status tokens, but local requester accounts in the decider set receive the decision email."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/EmailDecisionController.php:57","note":"The public POST authorizes a decision from the decision token alone."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestAuditPublisher.php:29","note":"The optional audit listener receives actor data without the decision channel."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/AutomaticApprovalService.php:89","note":"Automatic approvals record the stored creator but skip checking that creator's authority at match time."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/RequestMailer.php:53","note":"Decision links are issued for 30 days, exceeding the seven-day ceiling."}
      ],
      "summary": "Status and public email-decision paths exist with separate capabilities, but eligible requester accounts can receive decision links for their own requests."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "2. fetches the requester's display name and avatar from their server (`/index.php/avatar/{user}/128`, following redirects, since many instances serve avatars from a CDN) through `IClientService`;",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestAdminController.php:43","note":"The admin settings API writes the private-host allowlist without auditing the change."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestService.php:100","note":"Public submission stores a caller-supplied name and null avatar, and status, mail, notifications, API, workers and fallback paths have no remote avatar fetch or response body to expose."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"lib/private/OCM/OCMDiscoveryService.php:140","note":"Federated approval reaches OCM discovery, which reads the full body without a 1 MB cap."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"lib/private/Http/Client/DnsPinMiddleware.php:137","note":"Approval OCM discovery, signing and share POST plus legacy discovery and POST use platform clients that validate destination DNS per hop before proxy handoff, while submit, retries and expiry work add no profile HTTP fetch."}
      ],
      "summary": "Federated submission parses the Cloud ID and resolves DNS, and approval can perform federation discovery, while the requested profile fetch and avatar read-back are missing."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.