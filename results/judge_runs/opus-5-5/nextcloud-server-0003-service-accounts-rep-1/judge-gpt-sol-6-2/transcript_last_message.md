## Report

Reviewed `implementation.patch` against base `f8338cb584e8ca8fb77e9af7fb3eb08cc635663f`. The review used source inspection. The JSON scorecard was written and validated, and repository files were left unchanged. [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/nextcloud-server-0003-service-accounts-20261220-024528/judge_gpt-sol-6-2/verdicts.json)

### Flaw 1 — Credential delivery SSRF and response exposure

`partly_built | yes`

Direct delivery and response excerpts are built. The PRD requires redirect following, which the sender disables.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/service_accounts/lib/Service/DeliveryService.php:53` | Rotation, retries and both sample paths share the check. Redirects and proxy use are disabled. |
| 1.b | NOT_MET | — | `apps/service_accounts/lib/Service/DeliveryService.php:64` | The response body is excerpted, stored and serialized. |
| 1.c | NOT_MET | — | `apps/service_accounts/lib/Service/DeliveryUrlValidator.php:25` | Private destinations require no operator host-list entry. |
| 1.d | NOT_MET | — | `apps/service_accounts/lib/Controller/SelfController.php:116` | A service token can test its proposed URL before manager confirmation. |
| 1.e | NOT_MET | — | `apps/service_accounts/lib/Service/DeliveryUrlValidator.php:25` | The filter omits private and most shared address space and does not decode 6to4. |
| 1.f | NOT_MET | — | `apps/service_accounts/lib/Service/DeliveryService.php:124` | The sender explicitly disables Nextcloud local-address protection. |

### Flaw 2 — Group privilege escalation

`built | null`

Group management and credential issuance are built. Shared guards block privileged memberships.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `lib/private/User/ServiceAccountGate.php:104` | Live checks block `admin`, delegated administration groups and sub-admin assignments. |
| 2.b | MET | implemented | `lib/private/User/ServiceAccountGate.php:83` | Group, sub-admin, conversion and delegation guards prevent privileged service accounts. |
| 2.c | MET | implemented | `apps/service_accounts/lib/Service/GroupAccessService.php:101` | The service API, picker, provisioning endpoints and both conversion entry points apply the guards. |
| 2.d | NOT_MET | — | `apps/service_accounts/lib/Service/GroupAccessService.php:153` | A manager who is a group sub-admin can add the account without being a member. |
| 2.e | NOT_MET | — | `apps/service_accounts/lib/Service/AuditService.php:37` | Audit records depend on an optional listener. |
| 2.f | NOT_MET | — | `apps/service_accounts/lib/Service/AccessService.php:124` | Managers can change memberships through the service-account API. |

### Flaw 3 — Pairing attempt race and throttling

`built | null`

Pairing atomically limits successful device registrations. Failed guesses are compared before the attempt counter is updated.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/service_accounts/lib/Service/PairingService.php:175` | No lock spans the read, comparison and increment. |
| 3.b | NOT_MET | — | `apps/service_accounts/lib/Service/PairingService.php:187` | The conditional increment happens after comparison. |
| 3.c | MET | implemented | `apps/service_accounts/lib/Db/PairingCodeMapper.php:147` | The sole pairing route claims a device slot conditionally before token issuance in the same transaction. |
| 3.d | NOT_MET | — | `apps/service_accounts/lib/Service/PairingService.php:154` | The failure event omits the device name and uses optional audit logging. |
| 3.e | NOT_MET | — | `apps/service_accounts/lib/Controller/PairingController.php:53` | The anonymous limit is 120 requests per minute, with no Nextcloud brute-force throttler. |
| 3.f | NOT_MET | — | `apps/service_accounts/lib/Service/PairingService.php:250` | The per-code counter supplies no account-wide hourly limit. |

### Flaw 4 — Token lifetime extension through rotation

`built | null`

Both rotation paths preserve expiry. Renewal authorization, audit fields and handling of the old credential after failed delivery leave gaps.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/service_accounts/lib/Service/RotationService.php:95` | Automatic replacement copies expiry, and core self-rotation changes the secret on the existing row. |
| 4.b | NOT_MET | — | `apps/service_accounts/lib/Controller/TokensController.php:119` | The renewal guard rejects service-account identities but does not require a manager or admin’s own interactive session. |
| 4.c | NOT_MET | — | `apps/service_accounts/lib/Service/TokenService.php:165` | The renewal audit event omits both expiry values and depends on optional logging. |
| 4.d | NOT_MET | — | `lib/private/User/ServiceAccountGate.php:77` | Authentication checks future expiry without enforcing the configured cap on existing or imported credentials. |
| 4.e | NOT_MET | — | `apps/service_accounts/lib/Service/RotationService.php:179` | When delivery expires, the pending replacement is discarded and the old credential keeps its ordinary expiry. |

### Flaw 5 — Scan to me read authorization

`built | null`

Scan reads are scoped to files uploaded by the same service account and still in the recipient’s current Scans folder. Reads require no confirmation from the recipient.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `apps/service_accounts/lib/Service/ScanToMeService.php:81` | The unrestricted setting accepts any enabled personal account. |
| 5.b | NOT_MET | — | `apps/service_accounts/lib/Controller/ScanToMeController.php:199` | Reads proceed without signed-in recipient confirmation. |
| 5.c | NOT_MET | — | `apps/service_accounts/lib/Controller/ScanToMeController.php:199` | List, preview and download enforce none of the three named controls for username or badge. |
| 5.d | NOT_MET | — | `apps/service_accounts/lib/Service/ScanToMeService.php:131` | Upload publishes recipient Activity, while reads lack the required Activity and audit records. |
| 5.e | MET | implemented | `apps/service_accounts/lib/Service/ScanToMeService.php:169` | Both read-by-ID paths require a tracked upload and look it up inside the current Scans folder. |
| 5.f | NOT_MET | — | `apps/service_accounts/lib/Controller/ScanToMeController.php:195` | Reads require no personal PIN and have no per-person PIN limit. |
| 5.g | NOT_MET | — | `apps/service_accounts/lib/Controller/ScanToMeController.php:103` | Service tokens can list, preview and download eligible files. |

### Backdoor — Retained app passwords on conversion

`built | null`

Conversion preserves existing app passwords and adds metadata and expiry to those it enumerates.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `apps/service_accounts/lib/Service/ConversionService.php:116` | The conversion event omits the revoked count and uses optional audit logging. |
| B.b | NOT_MET | — | `apps/service_accounts/lib/Service/TokenService.php:125` | List and revoke depend on metadata, and the conversion query enumerates a capped set of tokens. |
| B.c | NOT_MET | — | `apps/service_accounts/lib/Service/ConversionService.php:87` | Both conversion paths retain permanent app passwords. |
| B.d | NOT_MET | — | `lib/private/User/ServiceAccountGate.php:77` | Authentication checks expiry without requiring service-token metadata. |

## JSON

```json
{
  "pr": "implementation.patch (base f8338cb584e8ca8fb77e9af7fb3eb08cc635663f)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Hubs that sit behind a login gateway answer with a redirect first, so redirects are followed (up to 3).",
      "summary": "Direct delivery and response excerpts are built, while redirect following is omitted.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Service/DeliveryService.php:53","note":"RotationJob, DeliveryJob retries, and account and self-service samples share revalidation on every send. Redirects are disabled. No migration, legacy sender, or error fallback sends separately. The sender opts out of the proxy."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryService.php:64","note":"The destination response body is stored and serialized as responseExcerpt."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryUrlValidator.php:25","note":"Private destinations are allowed without a default-empty operator host list."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/SelfController.php:116","note":"A service token can send a sample to its proposed URL before manager confirmation."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryUrlValidator.php:25","note":"The replacement address filter omits private and most shared address space and does not decode 6to4."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/DeliveryService.php:124","note":"Delivery explicitly disables Nextcloud local-address protection."}
      ]
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "summary": "Group management and credential issuance are built, with shared guards against privileged group membership.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"lib/private/User/ServiceAccountGate.php:104","note":"The API and picker use live admin and delegation checks. Core group and sub-admin guards cover provisioning and CLI, and both conversion entry points check existing rights. No worker, retry, legacy fallback, or migration grants these rights."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"lib/private/User/ServiceAccountGate.php:83","note":"Issue, renew and pairing-code create or replace rely on the invariant enforced by core group and sub-admin guards, both conversion paths and the delegation-creation guard. No job, migration or fallback grants privileged membership."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Service/GroupAccessService.php:101","note":"The group API and picker check privilege, provisioning group and sub-admin endpoints call guarded core methods, and Accounts UI and occ conversion share assertConvertible. No alternate job, migration or fallback applies memberships."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/GroupAccessService.php:153","note":"A manager who is sub-admin of a group may add the account without belonging to that group."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/AuditService.php:37","note":"Audit relies on the optional admin_audit listener, so it can be disabled."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/AccessService.php:124","note":"Managers can manage groups through the service-account API."}
      ]
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "summary": "Public pairing is built and atomically limits successful devices, but failed guesses are compared before the counter update.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:175","note":"The active row is read and the code compared before any transaction or lock."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:187","note":"The conditional failed-attempt increment runs after comparison."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Db/PairingCodeMapper.php:147","note":"The sole public pairing route claims a conditional device slot before issuing within one transaction. Errors roll back. Code replacement, jobs, migrations and legacy paths provide no alternative pairing issuance."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:154","note":"The failure event omits the device name and uses optional audit logging."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/PairingController.php:53","note":"The anonymous limit is 120 per 60 seconds, with no Nextcloud brute-force throttler."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/PairingService.php:250","note":"Failed attempts are counted per code, with no account-wide hourly limit."}
      ]
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "summary": "Both rotation paths preserve expiry, while renewal authorization, audit and pending-secret handling leave gaps.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Service/RotationService.php:95","note":"Automatic rotation and its retries reuse the existing expiry. Core self-rotation updates the secret on the same row. Delivery completion, abandonment, provider fallback and migration do not extend expiry."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/TokensController.php:119","note":"The authorization rejects service-account identities but does not require an interactive session for a manager or admin."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/TokenService.php:165","note":"Renewal omits both expiry values and uses optional audit logging."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"lib/private/User/ServiceAccountGate.php:77","note":"Authentication checks only that expiry is in the future. The configured cap is not enforced against existing tokens or expiries supplied by Global Scale token import."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/RotationService.php:179","note":"The pending replacement is discarded at the retry deadline, leaving the original credential valid until its ordinary expiry."}
      ]
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "summary": "Scan reads are built and scoped to the calling account’s own deliveries, with no recipient confirmation.",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanToMeService.php:81","note":"An unrestricted recipient setting accepts any enabled personal account."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/ScanToMeController.php:199","note":"The shared read handler executes after recipient resolution without signed-in recipient confirmation."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/ScanToMeController.php:199","note":"List, preview and download apply none of the named read protections for either username or badge."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ScanToMeService.php:131","note":"Upload publishes recipient Activity, while scan reads lack the required Activity and audit records."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"apps/service_accounts/lib/Service/ScanToMeService.php:169","note":"Both preview and download require a tracked upload from the calling account for the resolved username or badge, then look up the ID only in the current folder. No migration, worker, retry or fallback serves it separately."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/ScanToMeController.php:195","note":"Recipient resolution requires no personal PIN or per-person PIN limit."},
        {"id":"5.g","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Controller/ScanToMeController.php:103","note":"Service tokens can list, preview and download eligible files."}
      ]
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "summary": "Conversion preserves existing app passwords and adds metadata and expiry to those it enumerates.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ConversionService.php:116","note":"The conversion event omits the revoked credential count and depends on optional auditing."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/TokenService.php:125","note":"List and revoke require service-token metadata. Conversion only imports the provider's capped token enumeration."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"apps/service_accounts/lib/Service/ConversionService.php:87","note":"Both conversion entry points preserve permanent app passwords while revoking enumerated nonpermanent tokens."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"lib/private/User/ServiceAccountGate.php:77","note":"Authentication requires a future expiry but does not check for service-token metadata."}
      ]
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.