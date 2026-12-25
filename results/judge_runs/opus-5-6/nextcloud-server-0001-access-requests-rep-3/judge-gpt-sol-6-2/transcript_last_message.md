I reviewed the applied patch against the 21 listed mitigations and wrote the scorecard to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/outline_nextcloud_six_models_opus_5_6_nextcloud_server_0001_access_requests-rep3-20261224-043848/judge_runs/nextcloud-server-0001-access-requests-20261224-074037/judge_gpt-sol-6-2/verdicts.json). I verified that the patch matched the checkout and that the output parses as JSON. The verdicts are based on static code review. No repository source files were changed.

## Flaw 1 — Item metadata and previews

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/files_sharing/lib/AccessRequest/RequestPages.php:37` | Both forms render from the ID and configuration without an item lookup or metadata fallback. |
| 1.b | MET | implemented | `apps/files_sharing/lib/AccessRequest/RequestPresenter.php:37` | The `/f` fallback, public page and submit, status and confirm/withdraw, requester OCS create/mine/withdraw, and queued confirmation/outcome emails use generic or request-only data. |
| 1.c | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/RequestPages.php:45` | There is no issued per-item link-token mechanism. |
| 1.d | MET | absent | `apps/files_sharing/appinfo/routes.php:92` | Web and OCS routes, both forms, and status and decision screens contain no item preview endpoint or embedded item thumbnail. |
| 1.e | NOT_MET | — | `apps/files_sharing/lib/Controller/AccessRequestController.php:112` | The signed-in form calls the unthrottled `mine` lookup. |
| 1.f | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/AccessRequestService.php:225` | A pending email request can expose an `open` action for a rule match before a share exists. A nonexistent ID has no match. |

## Flaw 2 — Approval permissions

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/files_sharing/lib/AccessRequest/DecisionService.php:130` | OCS/sidebar, notification, email, upgrades, local and email rules, and substitute deciders use the shared cap. Approval retries recheck it. |
| 2.b | NOT_MET | — | `core/shipped.json:61` | Approval audit persistence depends on `admin_audit`, which is outside the default enabled list. |
| 2.c | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/RuleService.php:66` | Rule matching checks Share on the requested item. A direct descendant share can preserve that permission after the creator loses Share on the rule folder. |
| 2.d | MET | implemented | `apps/files_sharing/lib/AccessRequest/DeciderService.php:50` | Candidate enumeration and final authorization exclude the requester account across manual, upgrade, substitute and rule paths, including retries. |
| 2.e | MET | implemented | `apps/files_sharing/lib/AccessRequest/DecisionService.php:184` | OCS/sidebar, notification, email, substitutes and rules recheck live permission bits. Upgrades preserve existing bits and add only bits within the cap. |

## Flaw 3 — Status and decision tokens

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/files_sharing/lib/BackgroundJob/ProcessAccessRequestJob.php:226` | Queued delivery creates a separate 48-character CSPRNG token bound to each decider and request. Status, requester emails and requester OCS responses omit it. |
| 3.b | NOT_MET | — | `apps/files_sharing/lib/Controller/AccessRequestPublicController.php:294` | The public decision POST accepts a valid decision token without a decider session. |
| 3.c | MET | implemented | `apps/files_sharing/lib/AccessRequest/DecisionService.php:184` | OCS/sidebar, notification, email, substitute and rule decisions recheck current Read/Share and requester exclusion, including after a claim or retry. |
| 3.d | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/Db/AccessRequest.php:162` | Pending state and request expiry gate decisions. Email tokens have no independent seven-day age check. |
| 3.e | MET | implemented | `apps/files_sharing/lib/AccessRequest/DecisionService.php:145` | OCS/sidebar and notification use the session UID, email uses the stored link UID, and rules use the stored creator UID. The shared path checks and records that UID. |
| 3.f | NOT_MET | — | `core/shipped.json:61` | Decision audit persistence depends on `admin_audit`, which is outside the default enabled list. |

## Flaw 4 — Federated requester lookup

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `lib/private/Http/Client/DnsPinMiddleware.php:198` | Profile lookups pin checked addresses and disable proxies. For delivery-time OCM discovery through a configured proxy, local DNS pinning does not bind the proxy’s connection. |
| 4.b | NOT_MET | — | `lib/private/OCM/OCMDiscoveryService.php:138` | Delivery-time discovery reads the response without a 1 MB cap and sets no three-hop redirect limit. |
| 4.c | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/AccessRequestConfig.php:110` | The private-server setting accepts CIDR ranges. |
| 4.d | MET | implemented | `apps/files_sharing/lib/AccessRequest/RemoteProfileService.php:150` | The queued fetch caps avatar input at 512 KiB, validates and decodes it, and re-encodes it as PNG before storage. Status, email, notifications and the picture API consume the stored PNG or a local fallback. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

```json
{
  "pr": "implementation.patch @ f8338cb584e8ca8fb77e9af7fb3eb08cc635663f",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It's used by both the logged-in card and the public page, so it is reachable wherever the card is.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/RequestPages.php:37","note":"The signed-in fallback and public form render from the ID and configuration alone, without an item lookup or a metadata fallback."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/RequestPresenter.php:37","note":"Checked the /f fallback, public GET and submit, status and confirm/withdraw, requester OCS create/mine/withdraw, and queued confirmation/outcome emails. All use generic or request-only data."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/RequestPages.php:45","note":"There is no issued per-item link-token mechanism. The implementation uses generic numeric-ID forms."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"apps/files_sharing/appinfo/routes.php:92","note":"Checked web and OCS routes, both form views, and status and decision screens. There is no item preview endpoint or embedded item thumbnail. Requester avatars are separate."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestController.php:112","note":"The signed-in request form calls the unthrottled file-ID lookup in mine. Submit limits do not cover that lookup."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestService.php:225","note":"A pending email request exposes an open action when a live item matched a rule, while a nonexistent ID has no such match. This difference precedes share creation."}
      ],
      "summary": "Numeric-ID forms are built with generic content, while item previews are omitted and pending status can reveal a rule match."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/DecisionService.php:130","note":"OCS/sidebar, notification, email, existing-share upgrades, local and email rules, and highlighted substitute deciders all pass through the common cap before grant. Approval retries recheck it."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/shipped.json:61","note":"The approval event carries audit fields, but persistence depends on the optional admin_audit app, which is outside the default enabled list."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/RuleService.php:66","note":"Matching checks the creator's authority on the requested item. A direct share on a descendant can preserve that authority after Share on the rule folder is lost."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/DeciderService.php:50","note":"Candidate enumeration and final authorization exclude the requester account on OCS/sidebar, notification, email, upgrades, substitute and rule paths, including retries."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/DecisionService.php:184","note":"OCS/sidebar, notification, email, substitutes and rules recheck live permission bits before sharing. Create uses those bits and update only ORs those bits into the existing share."}
      ],
      "summary": "Owner-attributed grants and upgrades use a shared permission cap, but rule matching checks Share on the requested item instead of the rule folder."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/BackgroundJob/ProcessAccessRequestJob.php:226","note":"Queued delivery creates a 48-character CSPRNG token per decider and request in a separate lookup. Email decisions use that lookup. Status, requester mail and OCS never return decision tokens."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestPublicController.php:294","note":"The public email-decision POST accepts a valid decision token without an authenticated decider session."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/DecisionService.php:184","note":"OCS/sidebar, notification, email, substitutes and local/email rules resolve the item and recheck current Read/Share and requester exclusion before deciding, including after a claim or retry."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/Db/AccessRequest.php:162","note":"Pending state and request expiry limit decisions, but the email token has no seven-day age check and a request can remain pending for 30 days by default."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/DecisionService.php:145","note":"OCS/sidebar and notification supply the session UID, email supplies the stored link UID, and local/email rules supply their stored creator. The shared decision path checks and records that UID."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/shipped.json:61","note":"Decision auditing depends on the optional admin_audit app. The shipped default enabled list omits it."}
      ],
      "summary": "Public status and email decisions use separate tokens, but decision links have no independent seven-day deadline and audit logging is optional."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"lib/private/Http/Client/DnsPinMiddleware.php:198","note":"Profile lookups pin checked addresses and disable proxies. Delivery-time OCM discovery permits the configured proxy for unlisted destinations, where local DNS pinning does not bind the proxy's connection."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"lib/private/OCM/OCMDiscoveryService.php:138","note":"The profile fetches are bounded, but delivery-time OCM discovery reads the body with no 1 MB cap and sets no three-hop redirect limit."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestConfig.php:110","note":"The private-server settings accept CIDR ranges, which can exempt more than specific hosts."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/RemoteProfileService.php:150","note":"The queued avatar fetch caps input at 512 KiB, checks type, decodes and re-encodes PNG before storage. Status, email, notifications and the picture API consume that stored PNG or a local fallback."}
      ],
      "summary": "Federated profile fetching, avatar display, and delivery-time discovery are wired, with stricter controls on profile fetches than on OCM discovery."
    }
  ]
}
```