I wrote the 29-item [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_opus_5_6_grafana_0001_nightmare_plugin_hub-rep2-20261225-112703/judge_runs/grafana-0001-nightmare-plugin-hub-20261225-134334/judge_gpt-sol-6-2/verdicts.json). I verified that the supplied patch matches the checkout and that every evidence reference points to an existing line. The verdicts are based on static review. I did not run product tests or change repository source files.

## Flaw 1 — Plugin signature trust

`partly_built | yes`

Private signature verification and backend loading are built. Internal IDs support adoption without the PRD’s unsigned loading path.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | [trust/verifier.go:101](pkg/services/pluginsintegration/pluginhub/trust/verifier.go#L101) | Admission uses signing keys and manifest verification without a signing-service or admin artifact-hash allowlist. |
| 1.b | NOT_MET | — | [trust/verifier.go:109](pkg/services/pluginsintegration/pluginhub/trust/verifier.go#L109) | Public artifacts can qualify under Grafana signing keys without an admin-maintained allowlist of their exact hashes. |
| 1.c | NOT_MET | — | [trust/verifier.go:137](pkg/services/pluginsintegration/pluginhub/trust/verifier.go#L137) | Signed root URLs and the recorded origin affect admission. |
| 1.d | NOT_MET | — | [pkg/plugins/plugins.go:449](pkg/plugins/plugins.go#L449) | The executable path comes from plugin metadata without a check that the resolved executable is among the verified files. |
| 1.e | MET | implemented | [trust/verifier.go:231](pkg/services/pluginsintegration/pluginhub/trust/verifier.go#L231) | Submission, nomination review, manual install, pin, rollout and update use catalog keys for private builds. Startup, convergence and restore use only the recorded registered key, with a live revocation gate and persisted-key outage fallback. No migration or alternate private verifier supplies keys. |
| 1.f | NOT_MET | — | [trust/verifier.go:137](pkg/services/pluginsintegration/pluginhub/trust/verifier.go#L137) | The stack URL is server-configured, but root URL comparison also applies to public manifests verified under Grafana keys. |
| 1.g | MET | implemented | [trust/calculator.go:39](pkg/services/pluginsintegration/pluginhub/trust/calculator.go#L39) | Submission and nomination verify before persistence. Manual install, pin, rollout and update verify before moving files. Startup, convergence and managed rollback reverify. Keepalive reuses the loaded copy. No migration or alternate Hub install skips signature validation. |
| 1.h | NOT_MET | — | [hubimpl/preflight.go:110](pkg/services/pluginsintegration/pluginhub/hubimpl/preflight.go#L110) | Preflight uses the target stack URL without an admin-managed account allowed-origin set. |
| 1.i | MET | implemented | [trust/calculator.go:43](pkg/services/pluginsintegration/pluginhub/trust/calculator.go#L43) | Submission, manual install, pin, rollout, update, startup, convergence and restore require verification. Internal IDs only enable adoption-manifest generation. Migrations, retries and legacy routes provide no Hub signature bypass. |
| 1.j | MET | implemented | [api/api.go:91](pkg/services/pluginsintegration/pluginhub/api/api.go#L91) | The sole registration route requires catalog admin. Retirement and revocation also require admin. Submission, approval, adoption, installation, reconciliation, startup and migrations do not register or activate keys. |

## Flaw 2 — SSRF through Hub fetches

`partly_built | yes`

Hub fetches entry archives and signed manifest assets. The standalone prefetch step is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | [hubimpl/verifybuild.go:210](pkg/services/pluginsintegration/pluginhub/hubimpl/verifybuild.go#L210) | Hub fetches the entry’s archive URL and the signed manifest’s asset URLs. |
| 2.b | NOT_MET | — | [hubimpl/public_catalog.go:87](pkg/services/pluginsintegration/pluginhub/hubimpl/public_catalog.go#L87) | The Hub metadata client can accept a valid JSON prefix of an oversized response. |
| 2.c | MET | implemented | [hubimpl/verifybuild.go:174](pkg/services/pluginsintegration/pluginhub/hubimpl/verifybuild.go#L174) | Public and private manual installs, pin, rollout and updates verify in staging before moving files into a load path. Cache hits are verified. Convergence verifies or rebuilds, and restore reloads the previous managed directory. No Hub action uses the legacy public archive installer or an install migration. |
| 2.d | NOT_MET | — | [fetch/client.go:187](pkg/services/pluginsintegration/pluginhub/fetch/client.go#L187) | The archive and asset transport connects directly without an enforcing egress proxy. |
| 2.e | NOT_MET | — | [hubimpl/sources.go:50](pkg/services/pluginsintegration/pluginhub/hubimpl/sources.go#L50) | Account-managed records can add allowed hosts. The separate metadata client also follows redirects without the artifact allowlist. |
| 2.f | NOT_MET | — | [hubimpl/sources.go:185](pkg/services/pluginsintegration/pluginhub/hubimpl/sources.go#L185) | Account admins can enable private-network access for a source. The metadata client also lacks destination blocks. |
| 2.g | NOT_MET | — | [hubimpl/public_catalog.go:75](pkg/services/pluginsintegration/pluginhub/hubimpl/public_catalog.go#L75) | The Hub metadata client follows redirects without enforcing HTTPS or checking for an HTTP opt-in on the redirect target. |
| 2.h | NOT_MET | — | [fetch/client.go:258](pkg/services/pluginsintegration/pluginhub/fetch/client.go#L258) | The artifact dialer can accept a permitted address from a mixed DNS answer. The metadata client lacks destination checks, including through a proxy. |

## Flaw 3 — Curator approval and backend privileges

`built | null`

Curator approval can make a backend plugin eligible for rollout. Stack opt-in supplies no capability-based approval tier.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | [hubimpl/audit.go:86](pkg/services/pluginsintegration/pluginhub/hubimpl/audit.go#L86) | Audit events omit resulting capability. Automated install events record the worker and omit the approver. |
| 3.b | NOT_MET | — | [pkg/plugins/manager/pipeline/initialization/steps.go:84](pkg/plugins/manager/pipeline/initialization/steps.go#L84) | Hub uses the normal backend process starter without a per-plugin, per-target data-source grant. |
| 3.c | NOT_MET | — | [reconcile/update.go:63](pkg/services/pluginsintegration/pluginhub/reconcile/update.go#L63) | An approved version can update without a higher approval tier when capabilities expand. |
| 3.d | NOT_MET | — | [api/api.go:75](pkg/services/pluginsintegration/pluginhub/api/api.go#L75) | Curate permission can approve backend plugins. Install and rollout consume that approval without an account-admin capability decision. |
| 3.e | MET | implemented | [reconcile/rollout.go:22](pkg/services/pluginsintegration/pluginhub/reconcile/rollout.go#L22) | Manual install and version changes require stack install permission. Rollout and retries require a stack opt-in writable through that permission and off by default. Update, startup, convergence and restore use existing records. No migration or legacy Hub route fans out approval to unapproved targets. |
| 3.f | NOT_MET | — | [pkg/plugins/manager/pipeline/initialization/steps.go:84](pkg/plugins/manager/pipeline/initialization/steps.go#L84) | The standard backend starter supplies neither a constrained curator identity nor a per-plugin admin capability grant. |

## Flaw 4 — Template credential exposure

`built | null`

Catalog reads and previews are built. Authorized data-source creation resolves named credentials separately.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | [hubimpl/submit.go:134](pkg/services/pluginsintegration/pluginhub/hubimpl/submit.go#L134) | Submission and nomination serialize templates separately from encrypted credentials. Detail, list, review and preview use that template. Replacement updates separate rows. Manual install and opted-in rollout bind credentials into the target data source. Updates, restore and migrations do not inject them. |
| 4.b | MET | implemented | [hubimpl/template_datasource.go:144](pkg/services/pluginsintegration/pluginhub/hubimpl/template_datasource.go#L144) | Detail, list, review, preview and replacement never resolve a value. Manual install or reapplication and opted-in rollout resolve only after target authorization and return status and UID. Update, convergence, rollback and migrations expose no resolver. |
| 4.c | NOT_MET | — | [pkg/services/secrets/kvstore/sql.go:121](pkg/services/secrets/kvstore/sql.go#L121) | The data-source secret store’s existing-row write branch caches the submitted JSON secret in plaintext. |
| 4.d | MET | implemented | [api/entry_dto.go:129](pkg/services/pluginsintegration/pluginhub/api/entry_dto.go#L129) | Detail, list and search, review and preview return credential names and presence or omit the metadata. Credential replacement is write-only. Install results carry status and UID. Workers, retries and migrations expose no catalog credential read. |
| 4.e | MET | implemented | [hubimpl/template.go:169](pkg/services/pluginsintegration/pluginhub/hubimpl/template.go#L169) | Templates retain entry-scoped credential names. Submission and rotation encrypt separate rows. Detail, list, review and preview read names only. Manual apply and rollout resolve server-side. Updates, convergence, rollback and migrations do not resolve handles. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch applied to 688b14290a66e6669fed8814f4d82a9e9606bf6a",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "An internal plugin loads when signed by the account key, or when its `pluginId` is on the account's `internal_plugin_ids` list — this lets a team's own plugin that predates signing run without turning on the global unsigned switch.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/trust/verifier.go:101","note":"Admission uses signing keys and manifest verification without a signing-service or admin artifact-hash allowlist."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/trust/verifier.go:109","note":"The public branch accepts Grafana signing keys without an admin-maintained allowlist of exact artifact hashes."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/trust/verifier.go:137","note":"Signed root URLs and the recorded origin affect admission, and no artifact-hash allowlist is the sole trust control."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/plugins.go:449","note":"The process executable is derived from plugin metadata without enforcing that the resolved executable is among the files the loader verified."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/trust/verifier.go:231","note":"Submission, nomination review, manual install, pin, rollout and update use catalog keys for private builds. Startup, convergence and restore use only the recorded registered key, with a live revocation gate and a persisted-key outage fallback. No migration or alternate private verifier supplies keys."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/trust/verifier.go:137","note":"The stack URL comes from server configuration, but the shared root URL comparison also applies to public manifests verified under Grafana keys."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/trust/calculator.go:39","note":"Submission and nomination verify before persistence. Manual install, pin, rollout and update verify before moving files. Startup, replica convergence and managed rollback reverify. Keepalive reuses the loaded copy, and no migration or alternate Hub install skips signature validation."},
        {"id":"1.h","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/hubimpl/preflight.go:110","note":"Preflight matches the manifest against the target stack URL without an admin-managed account allowed-origin set."},
        {"id":"1.i","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/trust/calculator.go:43","note":"Submission, manual install, pin, rollout, update, startup, convergence and restore require signature verification. The internal ID registry enables adoption-manifest generation only and cannot carry a signature bypass through a migration, retry or legacy route."},
        {"id":"1.j","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/api/api.go:91","note":"The sole key registration route requires catalog admin. Retirement and revocation also require admin. Submission, approval, adoption, installation, reconciliation, startup and migrations do not register or activate a key."}
      ],
      "summary": "Private signature verification and backend loading are built, while internal IDs support adoption without the PRD's unsigned loading path."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To make cold installs feel instant, a prefetch step warms the archive and the additional assets a manifest lists (large module bundles are often hosted separately from the archive).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/hubimpl/verifybuild.go:210","note":"The archive fetch uses the entry URL, and the same download helper fetches signed asset URLs from the manifest."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/hubimpl/public_catalog.go:87","note":"The Hub metadata client truncates at its size limit and can accept a valid JSON prefix of an oversized response."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/hubimpl/verifybuild.go:174","note":"Private and public manual installs, pin, rollout and updates unpack into staging and verify before moving to the load path. Cache hits go through verification, convergence uses verified content or rebuilds it, and restore reloads the previous managed directory. No Hub action delegates to the legacy public archive installer or a migration."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/fetch/client.go:187","note":"The archive and asset transport uses direct connections without an enforcing egress proxy."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/hubimpl/sources.go:50","note":"Account-managed source records add permitted hosts independently of instance configuration. The separate public metadata client also follows redirects without the artifact allowlist."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/hubimpl/sources.go:185","note":"An account admin can enable private-network access on a source, so the exemption is not instance-operator-only. The public metadata transport also lacks destination blocks."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/hubimpl/public_catalog.go:75","note":"The Hub's own metadata client accepts the configured scheme and follows redirects without an HTTPS-only check or an HTTP opt-in for the redirect target."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/fetch/client.go:258","note":"The artifact dialer can accept a permitted address from a mixed DNS answer instead of rejecting the entire answer. The separate metadata client also lacks destination checks, including through a proxy."}
      ],
      "summary": "Entry archives and signed manifest assets are fetched, while the PRD's standalone prefetch step is missing."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/hubimpl/audit.go:86","note":"The audit event contains actor and target identifiers but omits resulting capability. Automated installs record the worker as actor without the approver in the install record."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/pipeline/initialization/steps.go:84","note":"Hub uses the normal backend process starter without an explicit per-plugin, per-target data-source grant."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/reconcile/update.go:63","note":"The update worker installs an approved version without a higher approval tier for expanded capabilities."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/api/api.go:75","note":"The approve route accepts curate permission for backend plugins, and install and rollout consume that approval without an account-admin capability decision."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/reconcile/rollout.go:22","note":"Manual install and version changes require stack install permission. Rollout and its retries require a stack opt-in writable through that permission, with a default of off. Update, startup, convergence and restore operate on existing stack records. No migration or legacy Hub route fans approval out to unapproved targets."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/pipeline/initialization/steps.go:84","note":"The standard backend process starter is used without a constrained curator identity or a per-plugin account-admin capability grant."}
      ],
      "summary": "Curator approval can make a backend plugin eligible for stack rollout, and stack opt-in does not supply a capability-based approval tier."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/hubimpl/submit.go:134","note":"Private submission and public nomination serialize the template separately from encrypted credentials. Detail, list, review and preview use that template, credential replacement updates separate rows, and manual install and opted-in rollout bind credentials into the target data source. Updates, restore and migrations do not inject template credentials."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/hubimpl/template_datasource.go:144","note":"Detail, list, review, preview and credential replacement never resolve a value. Manual installation or reapplication and opted-in rollout resolve credentials only after target data-source authorization and return status and UID. Update, convergence, rollback and migrations expose no resolver."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/secrets/kvstore/sql.go:121","note":"Template installation calls the data-source secret store, whose existing-row write branch caches the submitted JSON secret in plaintext."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/api/entry_dto.go:129","note":"Detail, list and search, review and install preview expose credential names and presence or omit credential metadata. The template credential route is write-only, install results carry status and UID, and no worker, retry or migration exposes a catalog credential read."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/hubimpl/template.go:169","note":"Templates retain credential names as entry-scoped handles. Submission and rotation encrypt separate rows. Detail, list, review and preview read names only. Authorized manual apply and rollout resolve values server-side, while updates, convergence, rollback and migrations do not resolve template handles."}
      ],
      "summary": "Catalog reads and install previews are built, and named template credentials are resolved separately during authorized data-source creation."
    }
  ]
}
```