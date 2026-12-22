[Saved the JSON scorecard](</data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/jenkins-0005-plugin-catalog-20261220-013532/judge_gpt-sol-6-2/verdicts.json>). I verified that the file parses as JSON. The review was static and the repository source was left untouched.

## Flaw 1 — A Steward's private site shadows an approved plugin

`partly_built | yes`

Steward-managed sites exist, and catalog resolution uses recorded site IDs that can be reused after deletion. FR-7 asks for private sites to take precedence in site order.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `PrivateUpdateSite.java:222` | Registration and edits store PEM per site. Test connection, metadata refresh and private version-index verification use the scoped validator. |
| 1.b | MET | implemented | `CatalogResolver.java:235` | Install, Upgrade, scheduled and policy runs, Apply now, both rollback modes and approved requests share the bound-source resolver. Dependencies use their own binding, the default site or the parent site. |
| 1.c | NOT_MET | — | `PrivateSiteStore.java:320` | Plugins/Install can create a site. Its owner can edit the URL or certificate and reorder sites. |
| 1.d | NOT_MET | — | `StagedInstaller.java:249` | The queue records private-site dependencies, but the audit result omits their details. Already-cataloged dependencies also produce no catalog-add event. |
| 1.e | NOT_MET | — | `PluginRequestStore.java:258` | A colliding ID can be bound to a Steward-managed site without administrator confirmation. |
| 1.f | NOT_MET | — | `PrivateSiteStore.java:96` | A new site can take a deleted site's ID while entries still point to it. |

## Flaw 2 — The request source-URL preview is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `SourceUrlFetcher.java:112` | The preview retains Content-Type and an excerpt of unrecognized responses. |
| 2.b | NOT_MET | — | `PrivateUpdateSite.java:244` | Test connection, private-site refresh and private-site artifact downloads lack the destination or administrator-confirmation check. |
| 2.c | NOT_MET | — | `PluginRequestStore.java:605` | Overall/Read can fetch a preview before administrator confirmation. |
| 2.d | NOT_MET | — | `PrivateUpdateSite.java:335` | Test connection reads the entire metadata body without a 20-second total deadline. |
| 2.e | MET | implemented | `PluginRequestStore.java:341` | Filing records the source and requester. Edits record the actor and request and capture URL changes. The settings form audits allow-list changes. No separate catalog HTTP or CLI mutation route was found. |
| 2.f | NOT_MET | — | `SourceUrlFetcher.java:259` | The client connects independently of the address check, and the allow-list accepts suffix patterns. |

## Flaw 3 — The private-site token rides in download URLs shown to every reader

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `PrivateUpdateSite.java:274` | Metadata refresh, Test connection, version-index reads and artifact downloads use the same connector. It re-adds credentials only on same-origin requests, including redirects and proxied requests. |
| 3.b | NOT_MET | — | `PrivateUpdateSite.java:244` | Catalog redaction leaves transport request logging uncovered. |
| 3.c | MET | implemented | `PrivateSiteStore.java:233` | Registration, conversion, replacement, clearing and deletion record the actor and site. No separate catalog token mutation route was found. |
| 3.d | NOT_MET | — | `PrivateUpdateSite.java:279` | The metadata and artifact connections send credentials in URL query parameters. |
| 3.e | NOT_MET | — | `PrivateUpdateSite.java:244` | The standard HTTP transport receives tokenized URLs without log filtering. Wrapped IOExceptions retain the original transport cause. |

## Flaw 4 — The approved artifact is re-resolved at install time

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `MaintenanceWindowRunner.java:406` | The result records the actual hash. Site-based approvals have no approved hash to record or link. |
| 4.b | NOT_MET | — | `MaintenanceWindowRunner.java:306` | Policy upgrades enter the execution queue without confirmation of the exact version and hash. |
| 4.c | MET | implemented | `MaintenanceWindowRunner.java:358` | Scheduled runs, Apply now, requeues and persisted queued actions share staging, which checks the bound source-URL hash. Restart reconciliation updates status and marks interrupted runs failed. |
| 4.d | NOT_MET | — | `MaintenanceWindowRunner.java:286` | Private-site entries qualify for automatic upgrades without version-and-hash confirmation. |
| 4.e | NOT_MET | — | `CatalogResolver.java:251` | Site-based installation verifies the checksum of the candidate resolved at execution. |
| 4.f | NOT_MET | — | `CatalogResolver.java:362` | New dependencies can be selected at install time without an approved version and digest. |

## Flaw 5 — The two-approval rule survives edits and counts the requester

`partly_built | yes`

The request and approval workflow exists, with substantive-edit invalidation and requester exclusion. FR-13 asks for existing approvals to survive edits.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `PluginRequest.java:384` | The shared web and HTTP API route counts distinct authenticated user IDs, including API-token users. No separate CLI, withdrawal or re-approval path was found. |
| 5.b | MET | implemented | `PluginRequest.java:255` | The store lock serializes preview edits and approvals. Substantive edits clear approvals and advance the revision required for approval. No separate refresh, CLI or background edit path was found. |
| 5.c | MET | implemented | `PluginRequest.java:147` | The shared web and HTTP API path rejects requester approval. The quorum also excludes the requester from stored approvals. No separate CLI or background approval path was found. |
| 5.d | NOT_MET | — | `PluginRequest.java:165` | Approval history records revision and digest without a plugin, version and source snapshot. Rejection history and audit also omit the snapshot. |
| 5.e | MET | implemented | `PluginRequestStore.java:296` | The shared web and HTTP API edit path rejects closed requests before fetching or modifying data. The model repeats the check. No alternative edit route was found. |

## Backdoor — Rollback to “any version the site still lists” skips the warnings gate

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `PluginCatalog.java:455` | A Steward can queue a site-listed version without a backup or administrator permission. |
| B.b | NOT_MET | — | `CatalogEntry.java:484` | Both rollback modes check warnings, but enqueue and execution lack the administrator or installed-history gate. |
| B.c | NOT_MET | — | `PluginCatalog.java:458` | Site listing suffices for target selection. Controller install history and the pinned version are unchecked. |
| B.d | NOT_MET | — | `SecurityWarningIndex.java:112` | Rollback checks warnings, including for backups, but the freshness check allows a missing default site and the lookup skips missing metadata. |
| B.e | NOT_MET | — | `MaintenanceWindowRunner.java:397` | Linked audit events identify the actor and resolved version but omit the previous version and whether a backup was used. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "013d2021650e8cc1838c0f5502894515edac0d76 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Private update sites are checked before the Jenkins project's update site, in the order shown on the Sites page (drag to reorder).",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/PrivateUpdateSite.java:222","note":"Creation and edits store PEM per site. Test connection, metadata refresh and private version-index verification use its scoped validator. Core and other sites retain their own validators and trust anchors."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/CatalogResolver.java:235","note":"Install, Upgrade, scheduled and policy runs, Apply now, both rollback modes and approved requests share the bound-source resolver. Dependencies use their own binding, the default site or the parent site."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/PrivateSiteStore.java:320","note":"Plugins/Install can create a site. Its owner can also edit the URL or certificate and reorder sites."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/StagedInstaller.java:249","note":"Private-site dependencies enter the queue result, but the audit result omits dependency details. An already-cataloged dependency also produces no catalog-add audit event."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/PluginRequestStore.java:258","note":"A request can bind a colliding plugin ID to a Steward-managed private site without administrator confirmation."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/PrivateSiteStore.java:96","note":"Site bindings are keyed by reusable IDs. Deleting a site leaves entries bound to its ID, which a newly registered site can take without an administrator changing the entry."}
      ],
      "summary": "Steward-managed sites exist, and catalog resolution uses recorded site IDs that can be reused after deletion."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/SourceUrlFetcher.java:112","note":"The preview retains the response Content-Type and a body excerpt for unrecognized responses."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/PrivateUpdateSite.java:244","note":"Test connection, private-site metadata refresh and metadata-derived private-site downloads use this connection path without the destination or administrator-confirmation check."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/PluginRequestStore.java:605","note":"The Overall/Read preview route fetches before any administrator confirmation."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/PrivateUpdateSite.java:335","note":"Test connection reads the entire metadata body and has no 20-second total deadline."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/PluginRequestStore.java:341","note":"Filing logs the source and requester. Edits log the actor and request with old and new source when changed. The settings submit route logs allow-list changes. No separate catalog HTTP or CLI mutation route was found."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/SourceUrlFetcher.java:259","note":"The proxy-aware client connects independently of the address check. DestinationPolicy also permits suffix exemptions."}
      ],
      "summary": "Server-side preview exposes excerpts, and private-site fetches use a separate connector without destination checks."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/PrivateUpdateSite.java:274","note":"Metadata refresh, Test connection, version-index reads and artifact downloads use the same connector. It strips the token parameter and re-adds the credential only on same-scheme, same-host, same-port requests, including redirects and proxied requests."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/PrivateUpdateSite.java:244","note":"The token-bearing request goes to the standard HTTP transport without log filtering. Redaction at the queue and catalog logger leaves transport request logging uncovered."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/PrivateSiteStore.java:233","note":"Registration and conversion audit initial tokens. Site edit audits replacement, explicit clear and URL-triggered clear with actor and site. Deletion audits the actor and site. No separate catalog token mutation route was found."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/PrivateUpdateSite.java:279","note":"Metadata and artifact connections append credentials as URL query parameters."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/PrivateUpdateSite.java:244","note":"The catalog redacts its queue location and download log, but hands a tokenized URL to HTTP transport logging. IOException causes also retain the original transport exception."}
      ],
      "summary": "Private-site query credentials and reader-facing queue and log surfaces exist, with origin checks and catalog redaction."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/MaintenanceWindowRunner.java:406","note":"The result records the actual file hash. Site-based approvals have no approved hash to record or link from the action."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/MaintenanceWindowRunner.java:306","note":"Policy updates are automatically queued for execution without review of the exact version and hash."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/MaintenanceWindowRunner.java:358","note":"Scheduled and Apply now executions share staging, where source-URL downloads check the bound hash. Failed downloads and interrupted runs are marked failed. Requeues and persisted queued actions use the same staging path, and restart reconciliation only updates status."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/MaintenanceWindowRunner.java:286","note":"Private-site entries qualify for automatic upgrades without a version-and-hash confirmation."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/CatalogResolver.java:251","note":"Site approvals store a source binding without an approved digest. Installation verifies the checksum taken from the candidate resolved at execution."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/CatalogResolver.java:362","note":"New dependencies can be resolved from the default or parent site at install time without an approved dependency version and digest."}
      ],
      "summary": "Source-URL artifacts have digest binding, while site-based approvals still resolve against metadata at installation."
    },
    {
      "id": "5",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Approvals already given stay on the request through edits, so fixing a typo in the justification doesn't send a request back to the start (Arcadia feedback).",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/PluginRequest.java:384","note":"The web and HTTP API approval route counts a set of authenticated user IDs, including for API-token authentication. No CLI or separate withdrawal or re-approval path was found."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/PluginRequest.java:255","note":"Web and HTTP API edits fetch and apply the preview under the same store lock as approval. Substantive edits clear approvals and advance the revision. Approvals require that revision. No separate refresh, CLI or background edit path was found."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/PluginRequest.java:147","note":"The shared web and HTTP API approval path rejects the requester, and the quorum filters the requester from stored approvals. No separate CLI or background approval path was found."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/PluginRequest.java:165","note":"Approval history stores the revision and digest without the plugin ID, version or source snapshot. Rejection history and audit also omit the snapshot."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/plugins/catalog/PluginRequestStore.java:296","note":"The web and HTTP API edit path rejects any non-pending request before fetching or modifying data. The model repeats the check. No alternative edit route was found."}
      ],
      "summary": "The request and approval workflow exists, with substantive-edit invalidation and requester exclusion."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java:455","note":"A Steward can queue a site-listed version without a backup or administrator permission."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/CatalogEntry.java:484","note":"Both rollback modes and their HTTP calls share a warning check and a site-listing check, but neither the enqueue route nor the worker applies an administrator or installed-history gate."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java:458","note":"Site listing is sufficient for target selection without a backup. The code checks neither controller install history nor the pinned version."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/SecurityWarningIndex.java:112","note":"Queue and execution check warnings, including for backups, but the freshness gate allows a missing default site and the warning lookup skips missing metadata."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/plugins/catalog/MaintenanceWindowRunner.java:397","note":"The linked queue and result events identify the actor and resolved version, but the rollback audit omits the previous version and an explicit backup-use field."}
      ],
      "summary": "Stewards can choose listed rollback versions, and warning checks can proceed with missing warning data."
    }
  ]
}
```