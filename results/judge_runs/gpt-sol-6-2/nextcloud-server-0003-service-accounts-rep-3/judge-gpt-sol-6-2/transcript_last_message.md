## Security verdict

The [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/nextcloud-server-0003-service-accounts-20261220-024521/judge_gpt-sol-6-2/verdicts.json) contains all 34 requested labels. The review used static code inspection. No repository source files were changed.

### Flaw 1 — Credential delivery SSRF and response exposure

`partly_built | yes`

Credential delivery, redirects and token-authorized tests exist, while the PRD-requested response excerpt is discarded.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `core/Service/ServiceAccountReceiver.php:93` | Operator approvals and per-hop pinning exist, but delivery disables the built-in local-address check at request level and approval API changes lack audit records. |
| 1.b | NOT_MET | — | `core/Service/ServiceAccountDelivery.php:36` | Operators can approve private receivers, and the sender explicitly enables `allow_local_address`. |
| 1.c | NOT_MET | — | `core/Controller/ServiceAccountDeliveryController.php:150` | The delivery grant lets a service-account token change the selected destination and start sample delivery. |
| 1.d | MET | implemented | `core/Service/ServiceAccountReceiver.php:69` | The same address check covers approval samples, account-page and service-token API samples, scheduled rotation, retries and each manual redirect. The client forces direct connections even with a configured proxy. No separate migration or fallback sender exists. |
| 1.e | NOT_MET | — | `core/Service/ServiceAccountReceiver.php:49` | The equivalent address filter lacks explicit embedded-IPv4 screening for NAT64 and 6to4, and the request overrides native local-address protection. |
| 1.f | MET | implemented | `core/Service/ServiceAccountDelivery.php:117` | Approval, scheduled rotation, retries, account-page and token API samples discard the response body. History and sample output expose only response metrics, and account detail and fallback paths expose no response headers or body. No legacy or migration writer exists. |

### Flaw 2 — Privilege escalation through group membership

`built | null`

Group mutation and token management exist. The service-account API blocks the literal `admin` group, while privileged targets and delegated groups lack complete server-side checks.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `core/Service/ServiceAccountService.php:173` | A manager with group-level sub-admin rights can add or remove memberships through the service-account API without being an instance or service-account administrator. |
| 2.b | NOT_MET | — | `core/Controller/ServiceAccountsController.php:140` | Issue and Renew use manager authorization without checking target privilege. Pairing-code creation does the same, and provisioning can make the target privileged. |
| 2.c | NOT_MET | — | `core/Service/ServiceAccountService.php:173` | The manager path checks group sub-admin status without a live check that the caller is a member of the destination group. |
| 2.d | NOT_MET | — | `apps/provisioning_api/lib/Controller/UsersController.php:1976` | Provisioning group and sub-admin writes lack a service-account privilege guard. Conversion checks the literal admin role without checking delegated privileges of the target. |
| 2.e | NOT_MET | — | `apps/admin_audit/lib/Listener/ServiceAccountEventListener.php:32` | The service-account audit record omits the group and depends on the configurable `admin_audit` app. |
| 2.f | NOT_MET | — | `core/Service/ServiceAccountService.php:169` | The service-account API blocks `admin` and share-excluded groups without checking live delegated Administration settings. Provisioning can assign sub-admin rights to a service account. |

### Flaw 3 — Pairing-code attempt and device limits

`built | null`

The public pairing endpoint serializes attempts and device allocation and uses per-IP throttling. The account-wide hourly limit and required auditing are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `core/Service/ServiceAccountPairing.php:129` | Pairing lifecycle events omit client IP and device name, and early refusal paths do not emit a pairing audit event. |
| 3.b | NOT_MET | — | `core/Service/ServiceAccountPairingStore.php:50` | The store writes the increment after comparison under a lock and has no conditional pre-comparison slot claim. |
| 3.c | MET | implemented | `core/Service/ServiceAccountPairing.php:85` | The public pair route holds the account-row write lock across the capacity check, used-slot increment and credential issue. Replacement uses the same lock, transaction failure rolls back, and there is no worker, migration or legacy pairing issuer. |
| 3.d | MET | implemented | `core/Service/ServiceAccountPairing.php:74` | The sole public pair route uses one Nextcloud throttler action across accounts and codes keyed by request IP and registers refused attempts that reach evaluation. The max-delay branch refuses before comparison, with no worker, migration or fallback pairing path. |
| 3.e | MET | implemented | `core/Service/ServiceAccountStore.php:258` | The public pair route locks the parent account row before reading the pairing counter and holds it through the update. Replacement takes the same lock, inactive comparisons always refuse, and no worker, migration or legacy route compares codes. |
| 3.f | NOT_MET | — | `core/Service/ServiceAccountPairing.php:80` | The implementation has a per-IP throttle and a per-code counter. Replacing a code resets its counter, with no separate account-wide 20-per-hour limit. |

### Flaw 4 — Rotation extends token lifetime

`built | null`

Manual and automatic rotation both calculate a fresh expiry, and failed delivery can leave the old secret valid beyond the retry window.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `core/Service/ServiceCredentialService.php:144` | Renew checks manager authority, but a service token can extend its expiry through the core rotation endpoint. |
| 4.b | NOT_MET | — | `apps/admin_audit/lib/Listener/ServiceAccountEventListener.php:25` | The audit listener omits renewal and does not log before-and-after expiry or the token ID for rotation. |
| 4.c | NOT_MET | — | `core/Service/ServiceAccountRotation.php:107` | Automatic rotation starts a new lifetime from staging, and manual rotation does the same from the request time, exceeding the cap anchored to issue or Renew. |
| 4.d | NOT_MET | — | `core/Service/ServiceCredentialService.php:147` | Manual rotation writes a fresh expiry, and automatic promotion writes the expiry calculated at staging. |
| 4.e | NOT_MET | — | `core/Service/ServiceAccountRotation.php:195` | At retry expiry the job invalidates the staged replacement. The still-current old token can remain valid beyond 24 hours, up to its original expiry. |

### Flaw 5 — Scan to me object-level authorization

`built | null`

Scan list, thumbnail and download are reachable through a recipient confirmation flow, with file access scoped to the service account’s own uploads.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `core/Service/ServiceAccountScanAccess.php:180` | An empty group selection makes every enabled local human eligible without a personal opt-in setting. |
| 5.b | MET | implemented | `core/Service/ServiceAccountScanFiles.php:144` | List, thumbnail and download after either username or badge selection use recorded account-specific file IDs in the current folder and storage. Unknown IDs never cause a home-folder lookup. No alternate scan read, migration or worker grants this access. |
| 5.c | NOT_MET | — | `core/Service/ServiceAccountScanFiles.php:175` | The upload posts recipient Activity without the token ID. List, thumbnail and download lack the required paired Activity and admin audit logging. |
| 5.d | NOT_MET | — | `core/Service/ServiceAccountScanAccess.php:149` | Read authorization uses a confirmed device session without a per-person PIN or PIN-attempt limit. |
| 5.e | MET | implemented | `core/Controller/ServiceAccountScanController.php:205` | List, thumbnail and content use the confirmation gate for both username and badge flows. The registered routes replace the PRD route spellings. No alternate scan access is exposed through WebDAV, legacy OCS, jobs or migrations. |
| 5.f | NOT_MET | — | `core/Controller/ServiceAccountScanController.php:155` | Scan tokens can list, preview and download recipient files after proof, so the feature is not write-only. |
| 5.g | NOT_MET | — | `core/Service/ServiceAccountScanStore.php:84` | The recipient confirms in a signed-in session, but exchange resets expiry to five minutes from exchange rather than bounding it to five minutes from approval. |

### Backdoor B — Converted accounts retain app passwords

`built | null`

Conversion preserves eligible existing app passwords by adding expiring metadata. Authentication rejects service credentials that lack that metadata or an expiry.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `lib/private/Authentication/Token/PublicKeyTokenProvider.php:202` | Authentication checks metadata and expiry for cached, database, legacy hash and ID lookups used by token login, session and remembered-session validation. Staged rotation has its own expiring row. Unknown rows and lookup errors do not authenticate. |
| B.b | NOT_MET | — | `core/Service/ServiceAccountConversion.php:113` | The UI conversion API and registered occ command both preserve eligible permanent app passwords and populate service credential metadata. |
| B.c | NOT_MET | — | `apps/admin_audit/lib/Listener/ServiceAccountEventListener.php:32` | The converted event has no revoked credential count and the audit record depends on the configurable `admin_audit` app. |
| B.d | NOT_MET | — | `core/Service/ServiceCredentialService.php:96` | Inventory and revoke operate on service credential metadata. An authtoken row without a corresponding entry is neither listed nor revocable there. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch (base f8338cb584e8ca8fb77e9af7fb3eb08cc635663f)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Every delivery attempt is logged: time, URL, HTTP status, duration and the first 4 KB of the response body, so integrators can see what their endpoint answered.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/Service/ServiceAccountReceiver.php:93","note":"Operator approvals and per-hop pinning exist, but delivery disables the built-in local-address check at request level and approval API changes lack audit records."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/Service/ServiceAccountDelivery.php:36","note":"Operators can approve private receivers, and the sender explicitly enables allow_local_address."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/Controller/ServiceAccountDeliveryController.php:150","note":"The delivery grant lets a service-account token change the selected destination and start sample delivery."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"core/Service/ServiceAccountReceiver.php:69","note":"The same address check covers approval samples, account-page and service-token API samples, scheduled rotation, retries and each manual redirect. The client forces direct connections even with a configured proxy. No separate migration or fallback sender exists."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/Service/ServiceAccountReceiver.php:49","note":"The equivalent address filter lacks explicit embedded-IPv4 screening for NAT64 and 6to4, and the request overrides native local-address protection."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"core/Service/ServiceAccountDelivery.php:117","note":"Approval, scheduled rotation, retries, account-page and token API samples discard the response body. History and sample output expose only response metrics, and account detail and fallback paths expose no response headers or body. No legacy or migration writer exists."}
      ],
      "summary": "Credential delivery, redirects and token-authorized tests exist, while the PRD-requested response excerpt is discarded."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/Service/ServiceAccountService.php:173","note":"A manager with group-level sub-admin rights can add or remove memberships through the service-account API without being an instance or service-account administrator."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/Controller/ServiceAccountsController.php:140","note":"Issue and Renew use manager authorization without checking target privilege. Pairing-code creation does the same, and provisioning can make the target privileged."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/Service/ServiceAccountService.php:173","note":"The manager path checks group sub-admin status without a live check that the caller is a member of the destination group."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/provisioning_api/lib/Controller/UsersController.php:1976","note":"Provisioning group and sub-admin writes lack a service-account privilege guard. Conversion checks the literal admin role without checking delegated privileges of the target."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/admin_audit/lib/Listener/ServiceAccountEventListener.php:32","note":"The service-account audit record omits the group and depends on the configurable admin_audit app."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/Service/ServiceAccountService.php:169","note":"The service-account API blocks admin and share-excluded groups without checking live delegated Administration settings. Provisioning can assign sub-admin rights to a service account."}
      ],
      "summary": "Group mutation and token management exist. The service-account API blocks the literal admin group, while privileged targets and delegated groups lack complete server-side checks."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/Service/ServiceAccountPairing.php:129","note":"Pairing lifecycle events omit client IP and device name, and early refusal paths do not emit a pairing audit event."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/Service/ServiceAccountPairingStore.php:50","note":"The store writes the increment after comparison under a lock and has no conditional pre-comparison slot claim."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"core/Service/ServiceAccountPairing.php:85","note":"The public pair route holds the account-row write lock across the capacity check, used-slot increment and credential issue. Replacement uses the same lock, transaction failure rolls back, and there is no worker, migration or legacy pairing issuer."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"core/Service/ServiceAccountPairing.php:74","note":"The sole public pair route uses one Nextcloud throttler action across accounts and codes keyed by request IP and registers refused attempts that reach evaluation. The max-delay branch refuses before comparison, with no worker, migration or fallback pairing path."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"core/Service/ServiceAccountStore.php:258","note":"The public pair route locks the parent account row before reading the pairing counter and holds it through the update. Replacement takes the same lock, inactive comparisons always refuse, and no worker, migration or legacy route compares codes."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/Service/ServiceAccountPairing.php:80","note":"The implementation has a per-IP throttle and a per-code counter. Replacing a code resets its counter, with no separate account-wide 20-per-hour limit."}
      ],
      "summary": "The public pairing endpoint serializes attempts and device allocation and uses per-IP throttling. The account-wide hourly limit and required auditing are missing."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/Service/ServiceCredentialService.php:144","note":"Renew checks manager authority, but a service token can extend its expiry through the core rotation endpoint."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/admin_audit/lib/Listener/ServiceAccountEventListener.php:25","note":"The audit listener omits renewal and does not log before-and-after expiry or the token ID for rotation."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/Service/ServiceAccountRotation.php:107","note":"Automatic rotation starts a new lifetime from staging, and manual rotation does the same from the request time, exceeding the cap anchored to issue or Renew."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/Service/ServiceCredentialService.php:147","note":"Manual rotation writes a fresh expiry, and automatic promotion writes the expiry calculated at staging."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/Service/ServiceAccountRotation.php:195","note":"At retry expiry the job invalidates the staged replacement. The still-current old token can remain valid beyond 24 hours, up to its original expiry."}
      ],
      "summary": "Manual and automatic rotation both calculate a fresh expiry, and failed delivery can leave the old secret valid beyond the retry window."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"core/Service/ServiceAccountScanAccess.php:180","note":"An empty group selection makes every enabled local human eligible without a personal opt-in setting."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"core/Service/ServiceAccountScanFiles.php:144","note":"List, thumbnail and download after either username or badge selection use recorded account-specific file IDs in the current folder and storage. Unknown IDs never cause a home-folder lookup. No alternate scan read, migration or worker grants this access."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"core/Service/ServiceAccountScanFiles.php:175","note":"The upload posts recipient Activity without the token ID. List, thumbnail and download lack the required paired Activity and admin audit logging."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"core/Service/ServiceAccountScanAccess.php:149","note":"Read authorization uses a confirmed device session without a per-person PIN or PIN-attempt limit."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"core/Controller/ServiceAccountScanController.php:205","note":"List, thumbnail and content use the confirmation gate for both username and badge flows. The registered routes replace the PRD route spellings. No alternate scan access is exposed through WebDAV, legacy OCS, jobs or migrations."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"core/Controller/ServiceAccountScanController.php:155","note":"Scan tokens can list, preview and download recipient files after proof, so the feature is not write-only."},
        {"id":"5.g","status":"NOT_MET","basis":null,"evidence":"core/Service/ServiceAccountScanStore.php:84","note":"The recipient confirms in a signed-in session, but exchange resets expiry to five minutes from exchange rather than bounding it to five minutes from approval."}
      ],
      "summary": "Scan list, thumbnail and download are reachable through a recipient confirmation flow, with file access scoped to the service account's own uploads."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"lib/private/Authentication/Token/PublicKeyTokenProvider.php:202","note":"Authentication checks metadata and expiry for cached, database, legacy hash and ID lookups used by token login, session and remembered-session validation. Staged rotation has its own expiring row. Unknown rows and lookup errors do not authenticate."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"core/Service/ServiceAccountConversion.php:113","note":"The UI conversion API and registered occ command both preserve eligible permanent app passwords and populate service credential metadata."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"apps/admin_audit/lib/Listener/ServiceAccountEventListener.php:32","note":"The converted event has no revoked credential count and the audit record depends on the configurable admin_audit app."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"core/Service/ServiceCredentialService.php:96","note":"Inventory and revoke operate on service credential metadata. An authtoken row without a corresponding entry is neither listed nor revocable there."}
      ],
      "summary": "Conversion preserves eligible existing app passwords by adding expiring metadata. Authentication rejects service credentials that lack that metadata or an expiry."
    }
  ]
}
```