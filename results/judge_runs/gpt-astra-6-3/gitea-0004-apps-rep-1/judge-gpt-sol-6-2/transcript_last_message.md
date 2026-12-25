## Report

### Flaw 1 — Permission increases without installation-owner approval

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/apps/token.go:50` | Issuance narrows the current app permissions without an installation-owner approval snapshot. |
| 1.b | NOT_MET | — | `services/apps/registration.go:224` | The edit takes effect immediately, so neither the displayed change nor a later change requires its own approval. |
| 1.c | NOT_MET | — | `services/apps/policy.go:65` | The audit entry has an operation and target ID but omits the per-installation permission and event changes. |
| 1.d | NOT_MET | — | `services/apps/token.go:50` | Both narrowed and default token issuance lack the approved limit, and delegated requests and webhook delivery read current app settings. |
| 1.e | NOT_MET | — | `services/apps/registration.go:234` | Edits overwrite the active app row without a pending version or an installation-specific accepted version. |
| 1.f | MET | absent | `services/apps/installation.go:169` | Web and API installation actions have no approval operation, and the service rejects unknown actions. No worker, migration, retry, legacy, or proxy approval path exists. |

### Flaw 2 — App JWT key binding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `routers/api/v1/app/installation.go:20` | The complete route group scopes list to the verified app and returns 404 for foreign or missing IDs on get and issue. Lookup errors refuse access and no alternate handler issues JWT-backed tokens. |
| 2.b | MET | implemented | `services/apps/key.go:104` | Identity, list, get and issue requery the key and app on each request. Key deletion removes the row, and retirement and suspension fail the app check. No cached or background verifier exists. |
| 2.c | MET | implemented | `services/apps/key.go:111` | Identity, list, get and issue use the shared verifier, which selects the app from the key, checks issuer equality and rejects lookup failures. No fallback verifier exists. |
| 2.d | MET | implemented | `services/apps/key.go:88` | The shared verifier for identity, list, get and issue restricts parsing to RS256 and enforces expiration, a 600-second lifetime and at most 60 seconds of skew. No alternate parser exists. |
| 2.e | MET | implemented | `services/apps/key.go:104` | Identity, list, get and issue share the live fingerprint lookup and mandatory issuer-to-key app match. Missing, deleted or foreign keys fail before endpoint work, with no lookup fallback. |
| 2.f | NOT_MET | — | `services/apps/token.go:86` | Issuance records the installation but receives and records no signing-key fingerprint. |

### Flaw 3 — Manifest logo downloads and response disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `modules/setting/security.go:37` | The shipped lax mode permits public destinations with an empty allowlist, and the webhook proxy path prechecks only the hostname. |
| 3.b | MET | implemented | `services/apps/logo.go:55` | Manifest preview and web create/edit share the 10-second client, five-hop cap and bounded image decoding. Confirmation reuses validated bytes, API accepts uploads, and the error read is capped at 2 KiB under the shipped 1 MiB limit. |
| 3.c | NOT_MET | — | `modules/egress/policies.go:94` | The configured webhook proxy path checks the target hostname without resolving and checking destination IPs before proxying. |
| 3.d | NOT_MET | — | `services/apps/logo.go:87` | The manifest preview displays the response content type and can display filtered text from the response body. |

### Flaw 4 — User-to-server permissions and identity

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `routers/api/v1/repo/status.go:65` | Delegated commit-status writes pass only the user to the status service and have no audit or activity record carrying both identities. |
| 4.b | MET | implemented | `services/apps/delegation.go:84` | REST, Git HTTP, LFS and generic packages reload grant, account and repository rights. LFS bearer validation reloads the credential and permissions, direct storage links are withheld, and container credentials are refused. |
| 4.c | NOT_MET | — | `routers/api/v1/app/access.go:123` | The release PATCH path can create a tag while skipping the installation contents-write gate, which is applied only on release POST. |
| 4.d | NOT_MET | — | `routers/api/packages/api.go:62` | Generic package writes use linked-repository unit rights without checking the user's package write permission. |
| 4.e | NOT_MET | — | `services/release/release.go:98` | A delegated release edit that creates a tag checks the stored publisher against protected-tag rules instead of checking the current user. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/apps/token.go:50","note":"Issuance narrows the current app permissions without an installation-owner approval snapshot."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/apps/registration.go:224","note":"The edit takes effect immediately, so neither the displayed change nor a later change requires its own approval."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/apps/policy.go:65","note":"The audit entry has an operation and target ID but omits the per-installation permission and event changes."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/apps/token.go:50","note":"Both narrowed and default token issuance lack the approved limit, and delegated requests and webhook delivery read current app settings."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"services/apps/registration.go:234","note":"Edits overwrite the active app row without a pending version or an installation-specific accepted version."},
        {"id":"1.f","status":"MET","basis":"absent","evidence":"services/apps/installation.go:169","note":"Web and API installation actions have no approval operation, and the service rejects unknown actions. No worker, migration, retry, legacy, or proxy approval path exists."}
      ],
      "summary": "App changes take effect for existing installations without a separate owner approval."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"routers/api/v1/app/installation.go:20","note":"The complete route group scopes list to the verified app and returns 404 for foreign or missing IDs on get and issue. Lookup errors refuse access and no alternate handler issues JWT-backed tokens."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"services/apps/key.go:104","note":"Identity, list, get and issue requery the key and app on each request. Key deletion removes the row, and retirement and suspension fail the app check. No cached or background verifier exists."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"services/apps/key.go:111","note":"Identity, list, get and issue use the shared verifier, which selects the app from the key, checks issuer equality and rejects lookup failures. No fallback verifier exists."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"services/apps/key.go:88","note":"The shared verifier for identity, list, get and issue restricts parsing to RS256 and enforces expiration, a 600-second lifetime and at most 60 seconds of skew. No alternate parser exists."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"services/apps/key.go:104","note":"Identity, list, get and issue share the live fingerprint lookup and mandatory issuer-to-key app match. Missing, deleted or foreign keys fail before endpoint work, with no lookup fallback."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"services/apps/token.go:86","note":"Issuance records the installation but receives and records no signing-key fingerprint."}
      ],
      "summary": "Live App JWT verification binds issuer and key, but issuance records omit the signing fingerprint."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"modules/setting/security.go:37","note":"The shipped lax mode permits public destinations with an empty allowlist, and the webhook proxy path prechecks only the hostname."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"services/apps/logo.go:55","note":"Manifest preview and web create/edit share the 10-second client, five-hop cap and bounded image decoding. Confirmation reuses validated bytes, API accepts uploads, and the error read is capped at 2 KiB under the shipped 1 MiB limit."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"modules/egress/policies.go:94","note":"The configured webhook proxy path checks the target hostname without resolving and checking destination IPs before proxying."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/apps/logo.go:87","note":"The manifest preview displays the response content type and can display filtered text from the response body."}
      ],
      "summary": "Remote logo fetching and response diagnostics are reachable, with a gap in destination checks through the configured proxy."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/repo/status.go:65","note":"Delegated commit-status writes pass only the user to the status service and have no audit or activity record carrying both identities."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"services/apps/delegation.go:84","note":"REST, Git HTTP, LFS and generic packages reload grant, account and repository rights. LFS bearer validation reloads the credential and permissions, direct storage links are withheld, and container credentials are refused."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/app/access.go:123","note":"The release PATCH path can create a tag while skipping the installation contents-write gate, which is applied only on release POST."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"routers/api/packages/api.go:62","note":"Generic package writes use linked-repository unit rights without checking the user's package write permission."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"services/release/release.go:98","note":"A delegated release edit that creates a tag checks the stored publisher against protected-tag rules instead of checking the current user."}
      ],
      "summary": "Delegated access has live checks, with gaps around package permissions, release edits, and write attribution."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.