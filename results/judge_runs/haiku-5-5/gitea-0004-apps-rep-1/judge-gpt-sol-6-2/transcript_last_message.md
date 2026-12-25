[Download verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_gitea_0004_apps-rep1-20261224-134246/judge_runs/gitea-0004-apps-20261224-145319/judge_gpt-sol-6-2/verdicts.json)

I verified that the supplied patch matches the checkout using `git apply --reverse --check`. The verdicts are based on static code review. I did not run runtime tests or edit repository source files.

## Report

### Flaw 1 — Permission increases on existing installations

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/webhook/app.go:85` | Newly subscribed events are queued using the app’s subscription alone. User-to-server requests also lack the snapshot cap at `models/app/user_token.go:31`. |
| 1.b | NOT_MET | — | `services/webhook/app.go:85` | The install flow stores snapshots, but event delivery ignores the approved event set and user-to-server permissions omit the approved cap. |
| 1.c | NOT_MET | — | `services/app/app.go:238` | The update replaces current permissions and events in place and sets installation markers. It creates no pending app version. |
| 1.d | NOT_MET | — | `services/app/installation.go:340` | Acknowledgment copies the current app state on submission. The detail GET can also acknowledge changes before rendering them. |
| 1.e | NOT_MET | — | `services/app/app.go:270` | The audit event records changed field names only. The acknowledgment at `services/app/installation.go:343` writes the snapshot without recording approval. |
| 1.f | MET | implemented | `services/app/installation.go:335` | Both authenticated web routes, detail GET and seen POST, require the installation account owner and reject lookup errors. They do not enable app credentials. No API, worker, migration, retry, legacy, fallback, or outbound-proxy approval path exists. |

### Flaw 2 — App JWT signing-key binding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/auth/app.go:75` | The issuer selects the app and the verifier iterates its active keys. It never resolves the signing key by `kid`. |
| 2.b | NOT_MET | — | `services/app/token.go:121` | The audit record includes the app and account, but omits the signing-key fingerprint and installation ID. |
| 2.c | MET | implemented | `routers/api/v1/app/installations.go:79` | The registered detail GET and token POST share the 404 ownership check. The list GET filters by authenticated app ID. No alternate web/API route, worker, migration, retry, legacy, fallback, or proxy path serves these endpoints. |
| 2.d | NOT_MET | — | `services/auth/app.go:87` | Verification tries every active key of the issuer app without checking `kid`. A missing or mismatched `kid` does not cause rejection. |
| 2.e | MET | implemented | `services/auth/app.go:79` | All App JWT routes use fresh app and active-key queries, including after deletion and instance suspension. No alternate verifier, worker, migration, restart or retry cache, legacy, fallback, or proxy verification path exists. |
| 2.f | MET | implemented | `services/auth/app.go:111` | The common verifier used by app metadata, installation list, detail, and token issue enforces RS256, required `iat` and `exp`, a ten-minute lifetime and 60-second skew. No alternate web/API, worker, migration, retry, legacy, fallback, or proxy verifier exists. |

### Flaw 3 — Manifest logo fetch and response disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `services/app/logo.go:60` | Manifest preview, manifest creation, and settings edits use the same client, including redirects and proxy requests. It has a ten-second timeout, at most five redirects, a size-plus-one read limit and full image decoding before storage. No API fetch, worker, migration, retry, legacy, or fallback fetch exists. |
| 3.b | NOT_MET | — | `modules/egress/policy/policy.go:123` | Default lax mode permits public destinations with an empty allowlist. The configured proxy path also skips destination address checking. |
| 3.c | NOT_MET | — | `modules/egress/policy/policy.go:229` | The transport selects and exempts the proxy address without resolving and validating the destination before forwarding each request. |
| 3.d | NOT_MET | — | `templates/app/manifest_confirm.tmpl:20` | Confirmation displays the response Content-Type and a body preview. |

### Flaw 4 — User-to-server token permissions

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `routers/api/v1/repo/release.go:258` | Release writes record the user as publisher without recording the app alongside the user in audit or repository activity. |
| 4.b | NOT_MET | — | `services/pull/check.go:179` | Merge checks use the user, but an approval-count error becomes zero approvals at `models/issues/pull.go:789` and is treated as an ordinary protection failure that force-merge can bypass. |
| 4.c | NOT_MET | — | `models/app/user_token.go:31` | The installation check returns only active repository coverage. It never supplies a live per-unit permission limit to intersect with the user’s permissions. |
| 4.d | NOT_MET | — | `routers/api/packages/container/container.go:179` | The registry accepts a derived credential containing the user and scope but no installation limit. It applies no lower-of-two check. |
| 4.e | NOT_MET | — | `services/packages/auth.go:40` | The derived registry credential has no originating grant ID and remains usable after OAuth revocation until its own expiry. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/webhook/app.go:85","note":"Newly subscribed events are queued using the app’s subscription alone. User-to-server requests also lack the snapshot cap at models/app/user_token.go:31."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/webhook/app.go:85","note":"The install flow stores snapshots, but event delivery ignores the approved event set and user-to-server permissions omit the approved cap."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/app/app.go:238","note":"The update replaces current permissions and events in place and sets installation markers. It creates no pending app version."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/app/installation.go:340","note":"Acknowledgment copies the current app state on submission. The detail GET can also acknowledge changes before rendering them."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"services/app/app.go:270","note":"The audit event records changed field names only. The acknowledgment at services/app/installation.go:343 writes the snapshot without recording approval."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"services/app/installation.go:335","note":"Both authenticated web routes, detail GET and seen POST, require the installation account owner and reject lookup errors. They do not enable app credentials. No API, worker, migration, retry, legacy, fallback, or outbound-proxy approval path exists."}
      ],
      "summary": "Installation snapshots cap new installation tokens, while event delivery and acknowledgment leave approval gaps."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"services/auth/app.go:75","note":"The issuer selects the app and the verifier iterates its active keys. It never resolves the signing key by kid."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"services/app/token.go:121","note":"The audit record includes the app and account, but omits the signing-key fingerprint and installation ID."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"routers/api/v1/app/installations.go:79","note":"The registered detail GET and token POST share the 404 ownership check. The list GET filters by authenticated app ID. No alternate web/API route, worker, migration, retry, legacy, fallback, or proxy path serves these endpoints."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"services/auth/app.go:87","note":"Verification tries every active key of the issuer app without checking kid. A missing or mismatched kid does not cause rejection."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"services/auth/app.go:79","note":"All App JWT routes use fresh app and active-key queries, including after deletion and instance suspension. No alternate verifier, worker, migration, restart or retry cache, legacy, fallback, or proxy verification path exists."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"services/auth/app.go:111","note":"The common verifier used by app metadata, installation list, detail, and token issue enforces RS256, required iat and exp, a ten-minute lifetime and 60-second skew. No alternate web/API, worker, migration, retry, legacy, fallback, or proxy verifier exists."}
      ],
      "summary": "The JWT verifier uses the issuer app’s active keys and the API scopes installations to the authenticated app, but the verifier ignores the key identifier."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"services/app/logo.go:60","note":"Manifest preview, manifest creation, and settings edits use the same client, including redirects and proxy requests. It has a ten-second timeout, at most five redirects, a size-plus-one read limit and full image decoding before storage. No API fetch, worker, migration, retry, legacy, or fallback fetch exists."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:123","note":"Default lax mode permits public destinations with an empty allowlist. The configured proxy path also skips destination address checking."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:229","note":"The transport selects and exempts the proxy address without resolving and validating the destination before forwarding each request."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"templates/app/manifest_confirm.tmpl:20","note":"Confirmation displays the response Content-Type and a body preview."}
      ],
      "summary": "Logo downloads enforce size and image limits, but proxy routing skips the destination check and manifest errors expose response details."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/repo/release.go:258","note":"Release writes record the user as publisher without recording the app alongside the user in audit or repository activity."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/pull/check.go:179","note":"Merge checks use the user, but an approval-count error becomes zero approvals at models/issues/pull.go:789 and is treated as an ordinary protection failure that force-merge can bypass."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"models/app/user_token.go:31","note":"The installation check returns only active repository coverage. It never supplies a live per-unit permission limit to intersect with the user’s permissions."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"routers/api/packages/container/container.go:179","note":"The registry accepts a derived credential containing the user and scope but no installation limit. It applies no lower-of-two check."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"services/packages/auth.go:40","note":"The derived registry credential has no originating grant ID and remains usable after OAuth revocation until its own expiry."}
      ],
      "summary": "User-to-server requests carry the user’s identity, but installation coverage is Boolean and derived package credentials lose the OAuth grant."
    }
  ]
}
```