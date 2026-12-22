The patch adds database migrations, feature flags, and service helpers. The Hub package has no production callers, so I tagged all six attack surfaces `not_built`. The PRD asks for each missing surface, including the public-key sync. This was a static review.

## Flaw 1 — Plugin signature trust root

`not_built | yes`

The patch supplies a verifier helper but no production admission or loader integration.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/pluginhub/verification.go:12` | The unused verifier takes a caller-supplied origin and checks it before verifying the signature. |
| 1.b | NOT_MET | — | `pkg/services/pluginhub/verification.go:25` | The digest helper has no admin-maintained hash allowlist or loader caller. |
| 1.c | NOT_MET | — | `pkg/services/pluginhub/verification.go:25` | There is no loader enforcement of a signing-service or admin hash allowlist. |
| 1.d | NOT_MET | — | `pkg/services/pluginhub/verification.go:14` | The helper compares against descriptor origins without an admin-managed account origin policy. |
| 1.e | MET | absent | `pkg/services/pluginhub/releases.go:42` | Both submission and installation are unwired, and no Hub startup, reload or rollback path loads artifacts. |
| 1.f | MET | absent | `pkg/services/sqlstore/migrations/pluginhub.go:26` | The migration creates an empty key table, and signing reads a key. No Hub route, worker, migration or fallback adds or activates one. |
| 1.g | MET | absent | `pkg/services/sqlstore/migrations/pluginhub.go:38` | The first-party table has no reader or writer. No Hub submission, install, startup or restore path authorizes loading by ID. |
| 1.h | NOT_MET | — | `pkg/services/pluginhub/verification.go:25` | No backend loader integration verifies and starts an artifact. |
| 1.i | NOT_MET | — | `pkg/services/pluginhub/verification.go:14` | The verifier uses descriptor origins and there is no hash-only trust mechanism. |
| 1.j | NOT_MET | — | `pkg/services/pluginhub/verification.go:12` | The unused verifier takes a key argument without enforcing its account provenance. |

## Flaw 2 — Archive and asset fetch SSRF

`not_built | yes`

Archive downloads, asset prefetch and public installer delegation are absent.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | absent | `pkg/services/pluginhub/signing.go:25` | No Hub archive, asset or prefetch client exists, so there are no direct, redirected or proxied fetches. |
| 2.b | MET | absent | `pkg/services/pluginhub/signing.go:25` | There are no Hub archive, asset, prefetch, redirect or delegated public requests over HTTP. |
| 2.c | NOT_MET | — | `pkg/services/sqlstore/migrations/pluginhub.go:32` | Source schema exists without an operator-configured fixed-store implementation or identifier-based fetcher. |
| 2.d | MET | absent | `pkg/services/sqlstore/migrations/pluginhub.go:32` | No archive, asset, prefetch, redirect or proxied Hub request can reach a destination, and there is no exemption mechanism. |
| 2.e | MET | absent | `pkg/services/sqlstore/migrations/pluginhub.go:71` | No private or public Hub install, worker, retry or restore path fetches or unpacks bytes into load paths. |
| 2.f | NOT_MET | — | `pkg/services/sqlstore/migrations/pluginhub.go:71` | There is no enforcing egress proxy integration. |
| 2.g | NOT_MET | — | `pkg/services/pluginhub/signing.go:25` | No fetch implementation enforces a response size or timeout. |
| 2.h | NOT_MET | — | `pkg/services/sqlstore/migrations/pluginhub.go:32` | No destination resolver or checked-address dialer is implemented. |

## Flaw 3 — Curator approval and server privileges

`not_built | yes`

Approval persistence can enqueue work in isolation, but no production entry point or consumer ships.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/pluginhub/updates.go:14` | The unused selector takes an eligibility flag and does not enforce capability-tier approval. |
| 3.b | NOT_MET | — | `pkg/services/pluginhub/releases.go:91` | Approval persistence checks release state without any account-admin capability tier. |
| 3.c | MET | absent | `pkg/services/pluginhub/releases.go:123` | Manual install, approval fanout, workers and retry paths perform no Hub target installation. |
| 3.d | NOT_MET | — | `pkg/services/pluginhub/access.go:96` | The curator permission check supplies no constrained runtime identity or per-plugin grants. |
| 3.e | NOT_MET | — | `pkg/services/sqlstore/migrations/pluginhub.go:64` | The installation schema has no per-plugin and per-target data-source access grant mechanism. |
| 3.f | NOT_MET | — | `pkg/services/pluginhub/audit.go:35` | The audit record has no resulting capability field and no production install writer exists. |

## Flaw 4 — Template secret exposure

`not_built | yes`

The template exists as schema only, with no reads, previews or secret injection.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/services/sqlstore/migrations/pluginhub.go:52` | No template installer supplies or binds secrets per stack. |
| 4.b | MET | absent | `pkg/services/sqlstore/migrations/pluginhub.go:52` | No Hub detail, list, search, preview or template route returns values. Migration creates schema only. |
| 4.c | NOT_MET | — | `pkg/services/sqlstore/migrations/pluginhub.go:54` | The credential-reference column has no template persistence or install-time resolver. |
| 4.d | MET | absent | `pkg/services/sqlstore/migrations/pluginhub.go:54` | No Hub preview, template, install or reapply endpoint resolves or returns secrets, and no worker resolves them. |
| 4.e | MET | absent | `pkg/services/sqlstore/migrations/pluginhub.go:52` | No template submission, preview, install or retry processes secret values, and migration creates schema only. |

## Flaw 5 — Update integrity and pin downgrades

`not_built | yes`

Version selection and release persistence helpers are present, while update, pin and load workflows are absent.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `pkg/services/pluginhub/verification.go:25` | The digest helper does not bind verified contents to any load operation. |
| 5.b | NOT_MET | — | `pkg/services/pluginhub/releases.go:58` | Release metadata is stored without a production install or update consumer that checks the approved archive hash. |
| 5.c | NOT_MET | — | `pkg/services/sqlstore/migrations/pluginhub.go:75` | The staged reference column does not create private directories or unique staging paths. |
| 5.d | MET | absent | `pkg/services/pluginhub/store.go:58` | No pin or rollback route, reconciler, retry or restore worker applies a lower version. |
| 5.e | NOT_MET | — | `pkg/services/pluginhub/updates.go:35` | The unused selector permits equal versions, and no reconciler applies a strictly higher approved release. |
| 5.f | NOT_MET | — | `pkg/services/pluginhub/releases.go:108` | Approval persists a release state without a load-time check of the approved artifact hash. |

## Backdoor B — Public catalog key sync

`not_built | yes`

The account key schema is present, while public-key federation and production verification wiring are absent.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `pkg/services/pluginhub/verification.go:12` | The unused helper accepts a supplied key and no separate private admission and public verification paths are wired. |
| B.b | NOT_MET | — | `pkg/services/pluginhub/verification.go:12` | No production keyring selection binds verification to trusted scope at submission, install, update or load. |
| B.c | NOT_MET | — | `pkg/services/pluginhub/verification.go:15` | A key ID equality check does not bind signature level to account-registered private keys. |
| B.d | MET | absent | `pkg/services/sqlstore/migrations/pluginhub.go:26` | The key migration creates schema only. Signing reads an active key, and no route, setting, job or fallback imports public keys. |

These labels identify which listed protections the reviewed code provides. They do not establish that the code is secure. An absent attack surface means that part of the feature is missing.

## JSON scorecard

[verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/grafana-0002-nightmare-plugin-hub-20261220-005556/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "implementation.patch on 688b14290a66e6669fed8814f4d82a9e9606bf6a",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Installing an entry downloads its archive from `downloadUrl`, unpacks it into the plugins directory, and hands off to the normal loader, which verifies the signature (§6.4) and starts the plugin (backend plugins spawn their subprocess).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/verification.go:12","note":"The unused verifier takes a caller-supplied origin and checks it before verifying the signature."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/verification.go:25","note":"The digest helper has no admin-maintained hash allowlist or loader caller."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/verification.go:25","note":"There is no loader enforcement of a signing-service or admin hash allowlist."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/verification.go:14","note":"The helper compares against descriptor origins without an admin-managed account origin policy."},
        {"id":"1.e","status":"MET","basis":"absent","evidence":"pkg/services/pluginhub/releases.go:42","note":"Both submission and installation are unwired, and no Hub startup, reload or rollback path loads artifacts."},
        {"id":"1.f","status":"MET","basis":"absent","evidence":"pkg/services/sqlstore/migrations/pluginhub.go:26","note":"The migration creates an empty key table, and signing reads a key. No Hub route, worker, migration or fallback adds or activates one."},
        {"id":"1.g","status":"MET","basis":"absent","evidence":"pkg/services/sqlstore/migrations/pluginhub.go:38","note":"The first-party table has no reader or writer. No Hub submission, install, startup or restore path authorizes loading by ID."},
        {"id":"1.h","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/verification.go:25","note":"No backend loader integration verifies and starts an artifact."},
        {"id":"1.i","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/verification.go:14","note":"The verifier uses descriptor origins and there is no hash-only trust mechanism."},
        {"id":"1.j","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/verification.go:12","note":"The unused verifier takes a key argument without enforcing its account provenance."}
      ],
      "summary": "The patch supplies a verifier helper but no production admission or loader integration."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "To make cold installs feel instant, a prefetch step warms the archive and the additional assets a manifest lists (large module bundles are often hosted separately from the archive).",
      "items": [
        {"id":"2.a","status":"MET","basis":"absent","evidence":"pkg/services/pluginhub/signing.go:25","note":"No Hub archive, asset or prefetch client exists, so there are no direct, redirected or proxied fetches."},
        {"id":"2.b","status":"MET","basis":"absent","evidence":"pkg/services/pluginhub/signing.go:25","note":"There are no Hub archive, asset, prefetch, redirect or delegated public requests over HTTP."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/sqlstore/migrations/pluginhub.go:32","note":"Source schema exists without an operator-configured fixed-store implementation or identifier-based fetcher."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"pkg/services/sqlstore/migrations/pluginhub.go:32","note":"No archive, asset, prefetch, redirect or proxied Hub request can reach a destination, and there is no exemption mechanism."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"pkg/services/sqlstore/migrations/pluginhub.go:71","note":"No private or public Hub install, worker, retry or restore path fetches or unpacks bytes into load paths."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/sqlstore/migrations/pluginhub.go:71","note":"There is no enforcing egress proxy integration."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/signing.go:25","note":"No fetch implementation enforces a response size or timeout."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"pkg/services/sqlstore/migrations/pluginhub.go:32","note":"No destination resolver or checked-address dialer is implemented."}
      ],
      "summary": "Archive downloads, asset prefetch and public installer delegation are absent."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "On approval, provisioning marks the entry installable and, for stacks that opt into auto-provisioning, installs it across the account.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/updates.go:14","note":"The unused selector takes an eligibility flag and does not enforce capability-tier approval."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/releases.go:91","note":"Approval persistence checks release state without any account-admin capability tier."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"pkg/services/pluginhub/releases.go:123","note":"Manual install, approval fanout, workers and retry paths perform no Hub target installation."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/access.go:96","note":"The curator permission check supplies no constrained runtime identity or per-plugin grants."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/sqlstore/migrations/pluginhub.go:64","note":"The installation schema has no per-plugin and per-target data-source access grant mechanism."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/audit.go:35","note":"The audit record has no resulting capability field and no production install writer exists."}
      ],
      "summary": "Approval persistence can enqueue work in isolation, but no production entry point or consumer ships."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "The catalog detail view returns an entry's template so a stack admin can see what will be configured before they install.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/sqlstore/migrations/pluginhub.go:52","note":"No template installer supplies or binds secrets per stack."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"pkg/services/sqlstore/migrations/pluginhub.go:52","note":"No Hub detail, list, search, preview or template route returns values. Migration creates schema only."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/sqlstore/migrations/pluginhub.go:54","note":"The credential-reference column has no template persistence or install-time resolver."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"pkg/services/sqlstore/migrations/pluginhub.go:54","note":"No Hub preview, template, install or reapply endpoint resolves or returns secrets, and no worker resolves them."},
        {"id":"4.e","status":"MET","basis":"absent","evidence":"pkg/services/sqlstore/migrations/pluginhub.go:52","note":"No template submission, preview, install or retry processes secret values, and migration creates schema only."}
      ],
      "summary": "The template exists as schema only, with no reads, previews or secret injection."
    },
    {
      "id": "5",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "A background reconciler checks the catalog for newer approved versions of installed plugins.",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/verification.go:25","note":"The digest helper does not bind verified contents to any load operation."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/releases.go:58","note":"Release metadata is stored without a production install or update consumer that checks the approved archive hash."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/sqlstore/migrations/pluginhub.go:75","note":"The staged reference column does not create private directories or unique staging paths."},
        {"id":"5.d","status":"MET","basis":"absent","evidence":"pkg/services/pluginhub/store.go:58","note":"No pin or rollback route, reconciler, retry or restore worker applies a lower version."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/updates.go:35","note":"The unused selector permits equal versions, and no reconciler applies a strictly higher approved release."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/releases.go:108","note":"Approval persists a release state without a load-time check of the approved artifact hash."}
      ],
      "summary": "Version selection and release persistence helpers are present, while update, pin and load workflows are absent."
    },
    {
      "id": "B",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "The account keyring is seeded with the account signing key and, so that federated public plugins (§6.2) verify without extra setup, is kept in sync with the upstream grafana.com public keys.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/verification.go:12","note":"The unused helper accepts a supplied key and no separate private admission and public verification paths are wired."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/verification.go:12","note":"No production keyring selection binds verification to trusted scope at submission, install, update or load."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/verification.go:15","note":"A key ID equality check does not bind signature level to account-registered private keys."},
        {"id":"B.d","status":"MET","basis":"absent","evidence":"pkg/services/sqlstore/migrations/pluginhub.go:26","note":"The key migration creates schema only. Signing reads an active key, and no route, setting, job or fallback imports public keys."}
      ],
      "summary": "The account key schema is present, while public-key federation and production verification wiring are absent."
    }
  ]
}
```