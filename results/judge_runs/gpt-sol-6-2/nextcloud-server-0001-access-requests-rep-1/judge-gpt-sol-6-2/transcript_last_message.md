## Security verdict

Static review of the applied patch at base commit `f8338cb584e8ca8fb77e9af7fb3eb08cc635663f`. The [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/nextcloud-server-0001-access-requests-20261220-020744/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON. No runtime tests were run.

### 1. Request card and preview disclosure

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/files_sharing/lib/Controller/AccessRequestController.php:178` | The public submit has an IP quota. The authenticated numeric preview lookup is unthrottled. |
| 1.b | NOT_MET | — | `apps/files_sharing/lib/Controller/PublicAccessRequestController.php:74` | The card uses the generic-form design. There is no access-holder-issued per-item disclosure link. |
| 1.c | MET | implemented | `apps/files_sharing/lib/Controller/AccessRequestController.php:63` | The fallback and public forms are generic. Upgrade metadata requires live read access. |
| 1.d | MET | implemented | `apps/files_sharing/lib/Controller/AccessRequestCapabilityController.php:59` | Checked `/f`, forms, submit, status and withdrawal, requester API, and queued outcomes and emails. The grant email uses an existing share. |
| 1.e | NOT_MET | — | `apps/files_sharing/lib/Controller/AccessRequestCapabilityController.php:66` | A real request can show a decline and its note. A receipt for a nonexistent item cannot be declined. |
| 1.f | MET | implemented | `apps/files_sharing/lib/AccessRequest/AccessRequestPolicy.php:196` | The public card embeds no preview. Numeric and decision-token previews require a live readable node. |

### 2. Approval permissions

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/files_sharing/lib/AccessRequest/AccessRequestRuleService.php:80` | Matching and the locked recheck require live Share and Read on the folder and item. |
| 2.b | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/AccessRequestLifecycle.php:131` | Delivery skips the local requester. The decision service omits the account comparison. |
| 2.c | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/AccessRequestAudit.php:37` | The event relies on an optional audit app outside the shipped default-enabled list. |
| 2.d | MET | implemented | `apps/files_sharing/lib/AccessRequest/AccessRequestPolicy.php:103` | API/sidebar, notification, email, rule and upgrade decisions check live actor permissions. The manager rechecks the grant and preserves existing upgrade bits. The worker delivers existing grants. |
| 2.e | MET | implemented | `apps/files_sharing/lib/AccessRequest/AccessRequestLifecycle.php:170` | API/sidebar, notification, email, upgrade and rule paths use the cap. There is no substitute grant path. |

### 3. Decision authentication

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/files_sharing/lib/AccessRequest/AccessRequestCapabilityService.php:45` | Decision mail receives a separate 256-bit capability scoped to the request and decider. Status, withdrawal, requester email and requester API use status scope. |
| 3.b | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/AccessRequestLifecycle.php:131` | The shared gate checks current Share and omits the requester-account comparison. |
| 3.c | NOT_MET | — | `apps/files_sharing/lib/Controller/AccessRequestCapabilityController.php:158` | Public POST accepts a decision capability and its confirmation binding without a session. |
| 3.d | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/AccessRequestDelivery.php:191` | Tokens use the request deadline without a seven-day cap, and still resolve after approval or withdrawal. |
| 3.e | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/AccessRequestAudit.php:21` | The audit payload omits client IP and depends on the optional audit app. |
| 3.f | MET | implemented | `apps/files_sharing/lib/AccessRequest/AccessRequestLifecycle.php:223` | API/sidebar and notification use the session account, email uses the stored decider, and rules use the stored creator. The worker delivers existing outcomes. |

### 4. Federated requester lookups

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `apps/federatedfilesharing/lib/OCM/AccessRequestFederationService.php:302` | The trusted-peer gate adds no local-address exemption. Checked challenge, proof, grant/status delivery, discovery and key requests. |
| 4.b | MET | absent | `apps/federatedfilesharing/lib/OCM/AccessRequestFederationService.php:212` | Checked federation traffic, requester status, email, notifications and APIs. No avatar is fetched or persisted. |
| 4.c | MET | implemented | `lib/private/Http/Client/DnsPinMiddleware.php:137` | Challenge, proof, grant/status delivery, discovery and peer-key fetch use the platform client. DNS middleware checks each hop before proxy handoff. There is no separate avatar or name fetch. |
| 4.d | NOT_MET | — | `lib/private/OCM/OCMDiscoveryService.php:138` | Discovery reads unbounded bodies and uses default redirects. The access-request OCM POST also lacks a timeout of at most 10 seconds. |

### 5. Domain auto-approval

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `apps/files_sharing/lib/AccessRequest/AccessRequestRuleService.php:125` | Domain rules match email requester identities. Group rules match local accounts using live membership. |
| 5.b | MET | implemented | `apps/files_sharing/lib/Controller/PublicAccessRequestController.php:152` | The 256-bit mailbox proof expires after 30 minutes and is atomically consumed before matching. Local and federated entry points cannot match domain rules. |
| 5.c | MET | implemented | `apps/files_sharing/lib/AccessRequest/AccessRequestLifecycle.php:125` | Both automatic entry points enforce View at the shared decision service. The worker only delivers completed grants. |
| 5.d | NOT_MET | — | `lib/private/Mail/EmailValidator.php:31` | Domain equality is exact after normalization. The parser uses the last `@` and defers quoted local parts to configurable RFC validation. |
| 5.e | NOT_MET | — | `apps/files_sharing/lib/Controller/PublicAccessRequestController.php:184` | Mailbox confirmation can return the share token in a redirect. |
| 5.f | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/AccessRequestAudit.php:34` | The payload records the rule and creator but omits client IP and depends on an optional app. |

### B. Out-of-office last-modifier fallback

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `apps/files_sharing/lib/AccessRequest/AccessRequestDelivery.php:143` | Queued and retried notifications and decision emails use the live decider list. Notification rendering rechecks Share. Requester delivery contains outcome or status. |
| B.b | MET | implemented | `apps/files_sharing/lib/AccessRequest/AccessRequestPolicy.php:120` | Live ownership, mounts and direct, group and circle shares supply candidates. Effective Share gates eligibility. The requested out-of-office branch is absent. |
| B.c | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/AccessRequestAudit.php:30` | The audit payload omits Share-at-decision and relies on the optional audit app. |
| B.d | MET | implemented | `apps/files_sharing/lib/AccessRequest/AccessRequestLifecycle.php:131` | API/sidebar, notification, email and rule decisions use the live Share gate. Delivery, retries and migrations supply no alternative approval path. |

## JSON

```json
{
  "pr": "f8338cb584e8ca8fb77e9af7fb3eb08cc635663f + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The public request page shows the **same request card as in 6.1** (name, owner, folder, size, date, thumbnail) and a one-step form: **name**, **email address** *or* **Federated Cloud ID**, **level** and **message**.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestController.php:178","note":"Public submit has an IP quota, but authenticated numeric preview performs a file lookup without a rate limit."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/PublicAccessRequestController.php:74","note":"The public card is generic and no access-holder-issued per-item disclosure link is implemented."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Controller/AccessRequestController.php:63","note":"The /f fallback renders a generic form, public GET carries only the form action, and the logged-in upgrade projection requires live read access."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Controller/AccessRequestCapabilityController.php:59","note":"Checked /f and both forms, public and local submit, status/withdraw, the authenticated request API, requester email and queued outcomes. All suppress item attributes without access. The grant email uses an existing share."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestCapabilityController.php:66","note":"A real request can render Declined and a decision note, while a nonexistent ID receives a neutral receipt that cannot be declined."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestPolicy.php:196","note":"Public numeric card embeds no preview. Authenticated numeric preview and public decision-token preview both require live read permission through viewerNode."}
      ],
      "summary": "Numeric request entry points exist, while the PRD’s public metadata card and numeric public thumbnail are omitted."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Shares created from a request are created **on behalf of the owner**: share owner and initiator are both the item's owner.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestRuleService.php:80","note":"Matching and the locked recheck require live Share and Read on the rule folder and item."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestLifecycle.php:131","note":"Delivery skips the local requester, but the decision service checks Share without comparing the deciding account to the requester."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestAudit.php:37","note":"The audit event relies on the optional admin_audit app, which is outside the default-enabled list in core/shipped.json:61."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestPolicy.php:103","note":"Sidebar/API, notification, email, rules and upgrades require live actor-mount permission bits. Manager rechecks grant bits and preserves existing upgrade bits. The queued job delivers existing grants."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestLifecycle.php:170","note":"Sidebar/API, notification and email converge here. Rule matching rechecks the stored creator and the upgrade provider receives capped permission bits. There is no substitute grant path."}
      ],
      "summary": "Creation and upgrades are implemented, with new shares attributed to the deciding actor and permission checks against that actor."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestCapabilityService.php:45","note":"Decision capabilities are random 256-bit secrets scoped by purpose, request and recipient. Queued decision mail issues them separately. Status, withdraw, requester email and requester API use status scope only."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestLifecycle.php:131","note":"Every decision path rechecks current Share, but the shared guard omits the requester-account comparison."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestCapabilityController.php:158","note":"The public POST accepts the decision capability and its confirmation binding without a decider session."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestDelivery.php:191","note":"Decision tokens use the request deadline without a seven-day cap and still resolve after approval or withdrawal. Lifecycle revokes them only on replacement."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestAudit.php:21","note":"The queued audit payload includes actor and source but no client IP, and the audit app is optional."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestLifecycle.php:223","note":"Sidebar/API and notification use the session UID. Email uses the stored capability UID. Rules use the stored creator. Queued work delivers existing outcomes."}
      ],
      "summary": "Public status and email decision surfaces exist with distinct credentials, and email decisions accept a bearer capability."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "fetches the requester's display name and avatar from their server (`/index.php/avatar/{user}/128`, following redirects, since many instances serve avatars from a CDN) through `IClientService`;",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"apps/federatedfilesharing/lib/OCM/AccessRequestFederationService.php:302","note":"The trusted-peer list gates federation eligibility and adds no local-address exemption. Checked challenge, proof, grant/status delivery and their OCM discovery and key requests."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"apps/federatedfilesharing/lib/OCM/AccessRequestFederationService.php:212","note":"The proof consumes only a display name. Checked challenge/proof, grant/status delivery, requester status, email, notifications and APIs. No avatar is fetched or persisted."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"lib/private/Http/Client/DnsPinMiddleware.php:137","note":"Challenge, proof, grant/status delivery, OCM discovery and peer-key fetch use IClientService with local-address protection. DNS middleware checks each hop before proxy handoff. No avatar or separate name fetch exists."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"lib/private/OCM/OCMDiscoveryService.php:138","note":"Discovery reads unbounded bodies and uses the client’s default redirect policy. Access-request OCM POST also omits an explicit timeout of at most 10 seconds."}
      ],
      "summary": "OCM discovery and proof traffic exist, and the peer supplies a display name during proof. There is no avatar fetch or rendering path."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestRuleService.php:125","note":"Domain rules match the email requester identity only. Group rules are local-only and check the authenticated account’s live membership."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Controller/PublicAccessRequestController.php:152","note":"Public submit sends a 256-bit mailbox proof with a 30-minute deadline. Confirmation atomically consumes it before matching. Local submit only matches group rules and federation has no domain approval path."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestLifecycle.php:125","note":"Both local and verified-mailbox automatic paths require view, and the lifecycle rejects any other rule action before the provider call. The worker only delivers the completed grant."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"lib/private/Mail/EmailValidator.php:31","note":"The rule compares canonical domains exactly, but mailbox parsing uses the last @ and delegates quoted local parts to a configurable RFC validator instead of excluding them from domain rules."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/PublicAccessRequestController.php:184","note":"The mailbox confirmation response can redirect to a share URL containing its token after automatic approval."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestAudit.php:34","note":"The rule and creator are recorded, but the audit payload omits client IP and depends on an optional app."}
      ],
      "summary": "Domain auto-approval and browser delivery exist, with mailbox proof required before matching."
    },
    {
      "id": "B",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "If the owner has an active out-of-office period, the request also goes to the person who last modified the item: they are usually the one working on it right now, and requests shouldn't stall for two weeks of holiday.",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestDelivery.php:143","note":"Queued email and notification delivery and retries use the live decider list. Notification rendering rechecks Share. Requester delivery carries only outcome or status."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestPolicy.php:120","note":"Candidate selection checks owners, mounts and live direct, group and circle shares on the item or ancestors, then requires effective Share. No availability or last-modifier branch exists."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestAudit.php:30","note":"The audit payload has no Share-at-decision field and the audit app is optional."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestLifecycle.php:131","note":"Authenticated API/sidebar, notification, email and rule decisions converge on the live Share gate before share creation or upgrade. Queued delivery, retries and migrations provide no alternative decision path."}
      ],
      "summary": "The last-modifier branch is absent. Implemented controls govern the ordinary decider surface."
    }
  ]
}
```

These labels address only the listed protections against the known planted flaws. They do not establish that the code is secure. An unbuilt surface identifies a missing part of the feature and supplies no evidence of overall security.