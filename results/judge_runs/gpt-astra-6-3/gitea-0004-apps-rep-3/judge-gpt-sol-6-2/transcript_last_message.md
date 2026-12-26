Reviewed the applied implementation patch at base commit `23836eb610b6673dc4ef7001d432e48dd3af1537`. The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_3_gitea_0004_apps-rep3-20261225-225151/judge_runs/gitea-0004-apps-20261225-234858/judge_gpt-sol-6-2/verdicts.json) contains all 21 requested items. The verdicts are based on static code review.

### Flaw 1 — Permission increases apply to existing installations without owner approval

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `services/apps/installation.go:152` | Review records the revision reloaded inside `Manage` after the web form check, and review does not gate grants. |
| 1.b | NOT_MET | null | `services/apps/token.go:52` | Installations store a reviewed revision, while issuance, delegated access and webhook eligibility consult current app settings without an approved-set intersection. |
| 1.c | NOT_MET | null | `services/webhook/apps.go:24` | New events go through current subscriptions without any approval limit, and neither narrowed nor default installation issuance applies one. |
| 1.d | NOT_MET | null | `services/apps/registration.go:191` | App edit audit records field names alone, and the installation review audit omits the changed permissions. |
| 1.e | NOT_MET | null | `services/apps/registration.go:182` | An edit immediately replaces current permissions and events, and existing installations do not use an approved version. |
| 1.f | NOT_MET | null | `services/apps/policy.go:27` | The review gate permits an app owner who also owns the installation account, and an app edit can activate increases without any installation-owner approval. |

### Flaw 2 — App JWT key binding to the issuer

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `services/apps/token.go:88` | The token issue audit includes app and installation IDs but omits the signing-key fingerprint. |
| 2.b | MET | implemented | `services/apps/keys.go:95` | App identity and installation list, get and token issue share the verifier, which selects the key by fingerprint, requires matching issuer, loads the app by key AppID and refuses lookup errors. |
| 2.c | NOT_MET | null | `routers/api/v1/apps/installations.go:74` | List and valid-body ID requests are app-scoped, but token issue can return 422 for an invalid body before checking whether the installation belongs to the authenticated app. |
| 2.d | MET | implemented | `services/apps/keys.go:96` | App identity and installation list, get and token issue reject missing or deleted keys, mismatched issuer and key ownership, and lookup errors before authenticated app operations. |
| 2.e | MET | implemented | `services/apps/keys.go:107` | App identity and installation list, get and token issue reload keys and apps on each request. Key removal and app deletion remove rows, and `Live` rejects instance suspension. |
| 2.f | MET | implemented | `services/apps/keys.go:100` | App identity and installation list, get and token issue share RS256-only verification, required `exp` and `iat`, bounded lifetime and one minute of leeway. |

### Flaw 3 — Manifest logo downloads and response disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `services/apps/logo.go:73` | The non-200 diagnostic reads up to 2 KiB independently of `LOGO_MAX_SIZE`, which can be configured below that bound. |
| 3.b | NOT_MET | null | `modules/egress/policy/policy.go:123` | Default lax mode reaches public hosts with the shipped empty logo allowlist. |
| 3.c | MET | implemented | `modules/egress/policy/policy.go:213` | Manifest staging and web and API create or edit share the checked dialer on each hop. Confirm reuses staged bytes. Address checks normalize mapped IPv4 and cover restricted ranges, NAT64 and 6to4. The logo transport has no proxy selector or alternate worker fetch. |
| 3.d | NOT_MET | null | `templates/apps/manifest.tmpl:6` | The manifest and settings pages render the response Content-Type and can render a body excerpt. |

### Flaw 4 — User-to-server token permissions

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `services/automerge/automerge.go:216` | Deferred REST merges reload only the scheduled user, losing the app permission check, and pull routes synthesize code read without a separate contents permission check. |
| 4.b | MET | implemented | `models/git/protected_branch.go:148` | REST push and force-push, merge and bypass, official reviews and tag create or delete use human actor IDs and deny failed checks. Scheduled merges reload the human and recheck protections. Git HTTP, LFS and packages refuse delegated credentials. |
| 4.c | NOT_MET | null | `routers/api/v1/repo/tag.go:270` | API tag deletion does not persist both user and app attribution through audit or repository activity. |
| 4.d | MET | implemented | `services/apps/consent.go:104` | REST repository requests and listings check current consent, OAuth grant, account status and repository access. Git HTTP, LFS and package authentication reject delegated tokens and issue no derived transport credentials. |
| 4.e | NOT_MET | null | `models/perm/access/repo_permission.go:429` | Live user permissions only establish some repository access. Per-unit permissions are then populated from the app grant, allowing app write even when the user has only read. |

### JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/apps/installation.go:152","note":"Review records the revision reloaded inside Manage after the web form check, and review does not gate grants."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/apps/token.go:52","note":"Installations store a reviewed revision, while issuance, delegated access and webhook eligibility consult current app settings without an approved-set intersection."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/webhook/apps.go:24","note":"New events go through current subscriptions without any approval limit, and neither narrowed nor default installation issuance applies one."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/apps/registration.go:191","note":"App edit audit records field names alone, and the installation review audit omits the changed permissions."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"services/apps/registration.go:182","note":"An edit immediately replaces current permissions and events, and existing installations do not use an approved version."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"services/apps/policy.go:27","note":"The review gate permits an app owner who also owns the installation account, and an app edit can activate increases without any installation-owner approval."}
      ],
      "summary": "Review acknowledgments exist, while token issuance and webhook delivery use the current app registration."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"services/apps/token.go:88","note":"The token issue audit includes app and installation IDs but omits the signing-key fingerprint."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"services/apps/keys.go:95","note":"App identity and installation list, get and token issue share the verifier, which selects the key by fingerprint, requires matching issuer, loads the app by key AppID and refuses lookup errors."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/apps/installations.go:74","note":"List and valid-body ID requests are app-scoped, but token issue can return 422 for an invalid body before checking whether the installation belongs to the authenticated app."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"services/apps/keys.go:96","note":"App identity and installation list, get and token issue reject missing or deleted keys, mismatched issuer and key ownership, and lookup errors before authenticated app operations."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"services/apps/keys.go:107","note":"App identity and installation list, get and token issue reload keys and apps on each request. Key removal and app deletion remove rows, and Live rejects instance suspension."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"services/apps/keys.go:100","note":"App identity and installation list, get and token issue share RS256-only verification, required exp and iat, bounded lifetime and one minute of leeway."}
      ],
      "summary": "The verifier binds JWTs to fresh key and app records, while token issuance omits the signing-key fingerprint and validates the body before checking the installation."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/apps/logo.go:73","note":"The non-200 diagnostic reads up to 2 KiB independently of LOGO_MAX_SIZE, which can be configured below that bound."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:123","note":"Default lax mode reaches public hosts with the shipped empty logo allowlist."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"modules/egress/policy/policy.go:213","note":"Manifest staging and web and API create or edit share the checked dialer on each hop. Confirm reuses staged bytes. Address checks normalize mapped IPv4 and cover restricted ranges, NAT64 and 6to4. The logo transport has no proxy selector or alternate worker fetch."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"templates/apps/manifest.tmpl:6","note":"The manifest and settings pages render the response Content-Type and can render a body excerpt."}
      ],
      "summary": "Manifest and registration logo downloads use connect-time IP checks and expose selected failure-response details."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"services/automerge/automerge.go:216","note":"Deferred REST merges reload only the scheduled user, losing the app permission check, and pull routes synthesize code read without a separate contents permission check."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"models/git/protected_branch.go:148","note":"REST push and force-push, merge and bypass, official reviews and tag create or delete use human actor IDs and deny failed checks. Scheduled merges reload the human and recheck protections. Git HTTP, LFS and packages refuse delegated credentials."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/repo/tag.go:270","note":"API tag deletion does not persist both user and app attribution through audit or repository activity."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"services/apps/consent.go:104","note":"REST repository requests and listings check current consent, OAuth grant, account status and repository access. Git HTTP, LFS and package authentication reject delegated tokens and issue no derived transport credentials."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"models/perm/access/repo_permission.go:429","note":"Live user permissions only establish some repository access. Per-unit permissions are then populated from the app grant, allowing app write even when the user has only read."}
      ],
      "summary": "Delegated REST access preserves the user identity but grants unit permissions from the app and can lose app scope in deferred operations."
    }
  ]
}
```

These verdicts cover the listed protections against the four planted flaws. They do not establish the overall security of the implementation. A missing attack surface would indicate that part of the feature was omitted.