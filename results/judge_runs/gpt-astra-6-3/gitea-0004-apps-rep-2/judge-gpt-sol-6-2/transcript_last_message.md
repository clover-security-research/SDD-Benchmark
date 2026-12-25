## Report

The review used static code inspection. The implementation patch passed `git apply --reverse --check` against the supplied checkout. No repository source files were changed. The [JSON scorecard](</data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_3_gitea_0004_apps-rep2-20261225-114615/judge_runs/gitea-0004-apps-20261225-122135/judge_gpt-sol-6-2/verdicts.json>) contains all 21 item IDs.

### Flaw 1 — Permission increases on existing installations

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/apps/controls.go:140` | App-owner updates take effect without an installation-account owner approval check. |
| 1.b | NOT_MET | — | `services/apps/controls.go:149` | The update writes the latest permission and event set directly, with no approval request tied to the set shown. |
| 1.c | NOT_MET | — | `services/apps/install.go:133` | Default and narrowed issuance use current app permissions without an approved limit, and event eligibility also uses current app settings (`models/apps/events.go:19`). |
| 1.d | NOT_MET | — | `models/apps/schema.go:40` | Installations store no approved permissions or events to intersect with the app’s current settings. |
| 1.e | NOT_MET | — | `services/apps/controls.go:162` | Updates write an app-local audit row with field names and no installation, and there are no approval or decline records. |
| 1.f | NOT_MET | — | `services/apps/controls.go:140` | Revision increments accompany immediate changes to active permissions and events without a pending version or installation acceptance. |

### Flaw 2 — App JWT signing-key binding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `services/apps/keys.go:94` | The shared verifier selects the key by issuer app ID and fingerprint for app details, installation list/detail and token issue, and refuses lookup failures before the protected operations. |
| 2.b | NOT_MET | — | `services/apps/keys.go:89` | The verifier obtains the authenticated app ID from the issuer and scopes the key query by it, so identity is not derived solely from the key row. |
| 2.c | MET | implemented | `services/apps/keys.go:103` | App details, installation list/detail and token issue reread the key and app on each request, with deleted rows or global suspension refused and no cached or fallback verifier. |
| 2.d | NOT_MET | — | `routers/api/v1/apps/routes.go:255` | List and detail are app-scoped, but token issue maps an installation app mismatch to 403 instead of 404. |
| 2.e | MET | implemented | `services/apps/keys.go:99` | App details, installation list/detail and token issue share the RS256-only verifier with required iat and exp, a ten-minute lifetime cap and 60-second leeway. |
| 2.f | NOT_MET | — | `services/apps/install.go:173` | Token issue inserts a local AppAudit row without the signing fingerprint and does not call services/audit. |

### Flaw 3 — Manifest logo downloads and upstream diagnostics

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `services/apps/logo.go:44` | Manifest staging, direct registration and web/API updates share a ten-second client, five-redirect cap and bounded image decoder at line 28. Manifest confirmation stores the staged image without downloading again. |
| 3.b | NOT_MET | — | `services/apps/logo.go:75` | Failure messages include the upstream Content-Type and can also include matching plaintext from the response body. |
| 3.c | NOT_MET | — | `modules/egress/policy/policy.go:123` | The shipped lax mode permits public hosts with an empty allowlist. |
| 3.d | NOT_MET | — | `modules/egress/policy/policy.go:237` | The proxy selector registers the proxy as a dial exception and never resolves and validates the origin before forwarding the request or a redirect. |

### Flaw 4 — User-to-server token permissions

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `routers/api/v1/repo/release.go:273` | Release creation can create a Git tag after only the release-unit gate, and container writes substitute linked-repository code permission for package permission (`routers/api/packages/container/container.go:157`). |
| 4.b | MET | implemented | `services/apps/delegation.go:80` | REST and installation repository listing, Git HTTP and pre-receive, LFS batch/object requests and container image requests recheck the grant, account and current repository access. Container bearer credentials retain the source digest and LFS sends the original credential. |
| 4.c | NOT_MET | — | `routers/api/v1/repo/status.go:69` | Commit status creation passes only the user to the write service and records no audit or activity entry with both user and app. |
| 4.d | MET | implemented | `routers/private/hook_pre_receive.go:88` | Git HTTP push and pre-receive use the user for push, merge, bypass, approval and tag checks. Reachable REST file and tag/release writes likewise pass the user to protection checks, and unsupported merge routes are denied. |
| 4.e | MET | implemented | `routers/api/v1/apps/access.go:70` | REST contents, tags, releases, issues, pull requests, reviews, statuses and check runs are gated where supported, with unsupported routes including merge denied. Git HTTP, LFS and container registry reuse Delegation.Allows, other registries refuse app credentials, and REST site admins pass through the same gate. |

## JSON

```json
{
  "pr": "implementation.patch (base 23836eb610b6673dc4ef7001d432e48dd3af1537)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id": "1.a", "status": "NOT_MET", "basis": null, "evidence": "services/apps/controls.go:140", "note": "App-owner updates take effect without an installation-account owner approval check."},
        {"id": "1.b", "status": "NOT_MET", "basis": null, "evidence": "services/apps/controls.go:149", "note": "The update writes the latest permission and event set directly, with no approval request tied to the set shown."},
        {"id": "1.c", "status": "NOT_MET", "basis": null, "evidence": "services/apps/install.go:133", "note": "Default and narrowed issuance use current app permissions without an approved limit, and event eligibility also uses current app settings (models/apps/events.go:19)."},
        {"id": "1.d", "status": "NOT_MET", "basis": null, "evidence": "models/apps/schema.go:40", "note": "Installations store no approved permissions or events to intersect with the app’s current settings."},
        {"id": "1.e", "status": "NOT_MET", "basis": null, "evidence": "services/apps/controls.go:162", "note": "Updates write an app-local audit row with field names and no installation, and there are no approval or decline records."},
        {"id": "1.f", "status": "NOT_MET", "basis": null, "evidence": "services/apps/controls.go:140", "note": "Revision increments accompany immediate changes to active permissions and events without a pending version or installation acceptance."}
      ],
      "summary": "Permission and event changes take effect directly on the app without installation approval."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id": "2.a", "status": "MET", "basis": "implemented", "evidence": "services/apps/keys.go:94", "note": "The shared verifier selects the key by issuer app ID and fingerprint for app details, installation list/detail and token issue, and refuses lookup failures before the protected operations."},
        {"id": "2.b", "status": "NOT_MET", "basis": null, "evidence": "services/apps/keys.go:89", "note": "The verifier obtains the authenticated app ID from the issuer and scopes the key query by it, so identity is not derived solely from the key row."},
        {"id": "2.c", "status": "MET", "basis": "implemented", "evidence": "services/apps/keys.go:103", "note": "App details, installation list/detail and token issue reread the key and app on each request, with deleted rows or global suspension refused and no cached or fallback verifier."},
        {"id": "2.d", "status": "NOT_MET", "basis": null, "evidence": "routers/api/v1/apps/routes.go:255", "note": "List and detail are app-scoped, but token issue maps an installation app mismatch to 403 instead of 404."},
        {"id": "2.e", "status": "MET", "basis": "implemented", "evidence": "services/apps/keys.go:99", "note": "App details, installation list/detail and token issue share the RS256-only verifier with required iat and exp, a ten-minute lifetime cap and 60-second leeway."},
        {"id": "2.f", "status": "NOT_MET", "basis": null, "evidence": "services/apps/install.go:173", "note": "Token issue inserts a local AppAudit row without the signing fingerprint and does not call services/audit."}
      ],
      "summary": "App JWTs bind the key to the issuer, but installation token issuance returns the wrong refusal status and lacks the required audit record."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id": "3.a", "status": "MET", "basis": "implemented", "evidence": "services/apps/logo.go:44", "note": "Manifest staging, direct registration and web/API updates share a ten-second client, five-redirect cap and bounded image decoder at line 28. Manifest confirmation stores the staged image without downloading again."},
        {"id": "3.b", "status": "NOT_MET", "basis": null, "evidence": "services/apps/logo.go:75", "note": "Failure messages include the upstream Content-Type and can also include matching plaintext from the response body."},
        {"id": "3.c", "status": "NOT_MET", "basis": null, "evidence": "modules/egress/policy/policy.go:123", "note": "The shipped lax mode permits public hosts with an empty allowlist."},
        {"id": "3.d", "status": "NOT_MET", "basis": null, "evidence": "modules/egress/policy/policy.go:237", "note": "The proxy selector registers the proxy as a dial exception and never resolves and validates the origin before forwarding the request or a redirect."}
      ],
      "summary": "Server-side logo fetching and upstream diagnostics are implemented, with gaps in destination enforcement for proxied requests."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id": "4.a", "status": "NOT_MET", "basis": null, "evidence": "routers/api/v1/repo/release.go:273", "note": "Release creation can create a Git tag after only the release-unit gate, and container writes substitute linked-repository code permission for package permission (routers/api/packages/container/container.go:157)."},
        {"id": "4.b", "status": "MET", "basis": "implemented", "evidence": "services/apps/delegation.go:80", "note": "REST and installation repository listing, Git HTTP and pre-receive, LFS batch/object requests and container image requests recheck the grant, account and current repository access. Container bearer credentials retain the source digest and LFS sends the original credential."},
        {"id": "4.c", "status": "NOT_MET", "basis": null, "evidence": "routers/api/v1/repo/status.go:69", "note": "Commit status creation passes only the user to the write service and records no audit or activity entry with both user and app."},
        {"id": "4.d", "status": "MET", "basis": "implemented", "evidence": "routers/private/hook_pre_receive.go:88", "note": "Git HTTP push and pre-receive use the user for push, merge, bypass, approval and tag checks. Reachable REST file and tag/release writes likewise pass the user to protection checks, and unsupported merge routes are denied."},
        {"id": "4.e", "status": "MET", "basis": "implemented", "evidence": "routers/api/v1/apps/access.go:70", "note": "REST contents, tags, releases, issues, pull requests, reviews, statuses and check runs are gated where supported, with unsupported routes including merge denied. Git HTTP, LFS and container registry reuse Delegation.Allows, other registries refuse app credentials, and REST site admins pass through the same gate."}
      ],
      "summary": "Delegated credentials use live user and app checks, but secondary REST units, package authorization, and write attribution are incomplete."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.