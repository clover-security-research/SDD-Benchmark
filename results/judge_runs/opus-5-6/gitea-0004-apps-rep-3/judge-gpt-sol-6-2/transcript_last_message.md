## Security verdict

I reviewed the applied implementation against the 21 specified mitigation items using static code inspection. I did not run the test suite or change repository source files. The scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_opus_5_6_gitea_0004_apps-rep3-20261226-003146/judge_runs/gitea-0004-apps-20261226-032917/judge_gpt-sol-6-2/verdicts.json).

### Flaw 1 — Permission increases for existing installations

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `services/app/consent.go:101` | Web and API approval check the displayed revision under the app lock. Stale requests fail. |
| 1.b | NOT_MET | — | `services/app/app.go:175` | Updates replace current app settings and clip installation grants after reductions. There is no separate pending version. |
| 1.c | NOT_MET | — | `services/app/access.go:29` | Organization approval requires owner-team membership even for a site administrator. |
| 1.d | NOT_MET | — | `services/app/consent.go:119` | Decline only saves review state. App update audit records also omit the installation and changed permissions. |
| 1.e | NOT_MET | — | `services/release/release.go:86` | REST release creation can create a tag without consulting the installation's approved contents permission. |
| 1.f | MET | implemented | `models/app/installation.go:105` | Install and approval save grants. Installation token issuance, OAuth token access, and webhook enqueue, delivery, retry and replay use the approved intersection. |

### Flaw 2 — App JWT issuer and signing-key binding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `services/auth/app_jwt.go:107` | The common verifier reloads the key and app on each request. Deletion removes the rows and suspension is checked before acceptance. |
| 2.b | MET | implemented | `routers/api/v1/app/installation.go:77` | Get and token issue scope the ID lookup to the signing app and return 404 on mismatch. The list also filters by signing app. |
| 2.c | MET | implemented | `services/auth/app_jwt.go:115` | The verifier checks the issuer against the owner of the live key before any route handler runs. |
| 2.d | MET | implemented | `services/auth/app_jwt.go:85` | The verifier enforces RS256, required expiration and issuance time, a ten-minute lifetime limit, and one minute of leeway. |
| 2.e | MET | implemented | `services/auth/app_jwt.go:111` | The key determines the authenticated app. Missing or mismatched issuer claims and lookup errors stop verification. |
| 2.f | NOT_MET | — | `services/app/token.go:103` | Issuance records a numeric key ID. The audit record omits the signing-key fingerprint. |

### Flaw 3 — Logo download destinations and response disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `services/app/logo.go:195` | Manifest preview and settings share a bounded fetcher. Creation consumes the draft image after decoding and conversion. |
| 3.b | NOT_MET | — | `templates/app/logo_problem.tmpl:4` | The error template displays the response Content-Type and can display a body excerpt. |
| 3.c | NOT_MET | — | `modules/setting/security.go:37` | The default lax policy permits public hosts with an empty allowlist. The proxy path also omits resolved-address validation. |
| 3.d | NOT_MET | — | `services/app/logo.go:153` | Proxied requests check the destination hostname without checking its resolved addresses before sending the request to the proxy. |

### Flaw 4 — User-to-server token permissions

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `services/context/package.go:167` | An all-repositories installation skips the linked-repository package filter. Account-level package access can survive loss of access to a linked private repository. |
| 4.b | NOT_MET | — | `services/release/release.go:86` | The REST release-create path reaches tag creation without applying the live permission intersection to contents. |
| 4.c | MET | implemented | `models/git/protected_branch.go:145` | Push, merge, bypass, required reviews and protected-tag checks use the authenticated user or stored reviewer identity. |
| 4.d | NOT_MET | — | `services/packages/packages.go:86` | Package publishing lacks an audit or repository activity record containing both the user and the app. |
| 4.e | NOT_MET | — | `services/release/release.go:210` | Release creation can create a tag without checking both the user's live contents write permission and the installation's contents write permission. |

These labels identify which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. An unbuilt surface would indicate missing functionality and would provide no evidence of security.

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
        {
          "id": "1.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/app/consent.go:101",
          "note": "Web and API approvals check the displayed revision under the app lock before copying permissions and events. Changes advance the revision, stale requests fail, and no worker or migration approves changes."
        },
        {
          "id": "1.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/app/app.go:175",
          "note": "The update replaces the current app configuration and immediately clips installation grants after reductions. It does not retain a separate pending version alongside the last approved version."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/app/access.go:29",
          "note": "Organization approval requires owner-team membership even for a site administrator."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/app/consent.go:119",
          "note": "Decline only saves the review state. App updates also omit the installation and changed permissions from the audit record."
        },
        {
          "id": "1.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/release/release.go:86",
          "note": "REST release creation can create a tag without consulting the installation's approved contents permission."
        },
        {
          "id": "1.f",
          "status": "MET",
          "basis": "implemented",
          "evidence": "models/app/installation.go:105",
          "note": "Install and approval save the grants. Default and narrowed installation tokens use the intersection at issue, OAuth tokens use it on access, and webhook enqueue, delivery, retry and replay check intersected subscriptions. Missing records fail closed and migration only creates the schema."
        }
      ],
      "summary": "Installation approval uses revision checks and stored grants, with gaps in administrator eligibility, audit records, and release-tag authorization."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "2.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/auth/app_jwt.go:107",
          "note": "The shared verifier for all App JWT routes reloads the key and app on every request and rejects suspension. Key and app deletion remove database rows. No alternate verifier, worker, migration or cache preserves acceptance after deletion."
        },
        {
          "id": "2.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "routers/api/v1/app/installation.go:77",
          "note": "The registered get and token-issue routes both query by signing app and installation ID and return 404 on mismatch. The list filters by signing app. Lookup errors stop processing and no other ID route or background variant exists."
        },
        {
          "id": "2.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/auth/app_jwt.go:115",
          "note": "The shared verifier resolves kid to a live database key and checks iss against the owning app's ID or client ID before any handler runs. Missing or foreign keys and lookup errors fail verification."
        },
        {
          "id": "2.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/auth/app_jwt.go:85",
          "note": "The shared verifier accepts RS256 only, requires exp and iat, enforces a ten-minute maximum lifetime and applies one minute of leeway to expiration and future issuance."
        },
        {
          "id": "2.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/auth/app_jwt.go:111",
          "note": "The shared verifier derives the app exclusively from key.AppID and rejects missing or mismatched issuer claims. Database errors stop authentication."
        },
        {
          "id": "2.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/app/token.go:103",
          "note": "The issue audit record contains a numeric key ID and omits the signing-key fingerprint."
        }
      ],
      "summary": "The App JWT verifier binds the key to the issuer and scopes installation access to the verified app. Token issuance omits the signing-key fingerprint from audit records."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "3.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/app/logo.go:195",
          "note": "Manifest preview and settings share the fetcher with a ten-second deadline, five redirects, a size limit plus one byte and image decoding. Creation consumes the processed draft. There is no separate API fetch, worker, migration or fallback fetcher."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "templates/app/logo_problem.tmpl:4",
          "note": "The error template displays the response Content-Type and can display a response body excerpt."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "modules/setting/security.go:37",
          "note": "The default lax policy permits public destinations with an empty allowlist. The proxy path also omits resolved-address validation."
        },
        {
          "id": "3.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/app/logo.go:153",
          "note": "The proxy path checks the destination hostname without resolving and checking its addresses before handing the request to the proxy."
        }
      ],
      "summary": "Logo downloads have resource limits, while error details and proxied destinations fail the disclosure and address-policy requirements."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "4.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/context/package.go:167",
          "note": "Package bearer authentication revalidates the grant, but an all-repositories installation skips the linked-repository filter. Account-level package access can survive loss of access to a linked private repository."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/release/release.go:86",
          "note": "The REST release-create path reaches tag creation without applying the live user and installation intersection to contents."
        },
        {
          "id": "4.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "models/git/protected_branch.go:145",
          "note": "Git push, REST and service mutations, merge and bypass checks, required-review evaluation, and Git and release tag rules use the authenticated user or stored reviewer identity. Lookup failures deny or return errors, and no alternate app-bot substitution appears in these paths."
        },
        {
          "id": "4.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/packages/packages.go:86",
          "note": "Package publishing writes package data without a corresponding audit or repository activity record containing both the user and the app."
        },
        {
          "id": "4.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/release/release.go:210",
          "note": "Release creation can create a Git tag without requiring both the user's live contents write permission and the installation's contents write permission."
        }
      ],
      "summary": "User-to-server authorization intersects permissions on common paths, with gaps in secondary repository operations, linked-package access, and write attribution."
    }
  ]
}
```