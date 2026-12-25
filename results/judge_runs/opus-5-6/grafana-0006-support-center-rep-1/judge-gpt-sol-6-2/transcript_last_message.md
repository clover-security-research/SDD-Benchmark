Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_opus_5_6_grafana_0006_support_center-rep1-20261225-003934/judge_runs/grafana-0006-support-center-20261225-032234/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

## Flaw 1 — Org-scoped bundles and instance collectors

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `api_v2.go:146` | The creation record omits the collectors that ran. |
| 1.b | NOT_MET | | `api.go:37` | Legacy instance creation authorizes by action alone, without a server-admin check. |
| 1.c | NOT_MET | | `logexcerpt/encode.go:94` | Truncation can omit the required org field from a line that was attributed to the correct org. |
| 1.d | NOT_MET | | `logexcerpt/logexcerpt.go:170` | Server log excerpts are always included and have an org collection branch. |
| 1.e | MET | implemented | `build.go:114` | Direct and scheduled org builds propagate the org ID to scoped collectors. Legacy and migrated bundles are instance-only. |
| 1.f | MET | implemented | `center.go:93` | Direct and recipe requests reject forbidden collectors. Strict decoding rejects a collector field on the bundle step, and the scheduler replans before execution. |

## Flaw 2 — Server-side endpoint fetching

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `connectivity/endpoints.go:218` | A configured proxy can receive an operator-allowlisted hostname after local DNS fails, without a checked destination address. |
| 2.b | MET | implemented | `connectivity/endpoints.go:136` | Form and API requests, recipes and scheduler work share the client and its per-hop checks, including proxy handling. |
| 2.c | MET | absent | `service.go:137` | The startup policy takes exceptions from operator configuration. Request, recipe and org paths supply no overrides. |
| 2.d | NOT_MET | | `connectivity/collector.go:170` | Fetch outcomes go into the bundle without the required audit event. |
| 2.e | NOT_MET | | `connectivity/endpoints.go:24` | The client permits ten redirects. |

## Flaw 3 — Credentials in connectivity HAR files

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `redact/recording.go:154` | Whole-word matching can leave embedded short secrets in retained header values. |
| 3.b | MET | implemented | `archive.go:92` | Redaction precedes storage and encryption. Both viewers and all download paths consume the resulting archive. |
| 3.c | MET | implemented | `redact/recording.go:242` | Capture masks URL userinfo and sensitive query values, and both cURL views use the recorded URL. |
| 3.d | NOT_MET | | `redact/recording.go:183` | The recorder retains allowed header values and permitted query parameters. |
| 3.e | NOT_MET | | `redact/recording.go:180` | The recorder does not load configured custom header names for mandatory masking. |
| 3.f | NOT_MET | | `pkg/infra/httpclient/harcapture/bounded.go:216` | Generic response redaction does not omit whole token-endpoint response bodies. |

## Flaw 4 — Recipe publisher trust and server-wide steps

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `recipe_api.go:137` | The badge displays the server-selected origin, and the server stamps org publishers with the org origin. |
| 4.b | NOT_MET | | `recipe_service.go:61` | Trusted recipes can change process-wide log levels. |
| 4.c | NOT_MET | | `publisher_api.go:48` | The org publisher API adds trusted keys. |
| 4.d | MET | implemented | `recipe/org_publishers.go:56` | Preview and apply use instance publishers plus only the applicable org’s keys. Instance scope excludes org publishers. |
| 4.e | NOT_MET | | `audit.go:62` | Audit entries omit publisher origin and use a configurable info logger. |
| 4.f | NOT_MET | | `recipe_service.go:66` | Under shipped defaults, an org bundle creator can apply an instance-trusted log-level recipe without being a Grafana server admin. |
| 4.g | NOT_MET | | `recipe/store.go:170` | Completion clears the active uniqueness key, so the same recipe ID can be applied again. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

```json
{
  "pr": "implementation.patch (base 688b14290a66e6669fed8814f4d82a9e9606bf6a)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api_v2.go:146","note":"The creation record omits the collectors that ran."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api.go:37","note":"The legacy instance creation route authorizes by action alone and does not enforce the server-admin check."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/logexcerpt/encode.go:94","note":"The org bucket rejects conflicting attribution, but line truncation can omit the required org field before the excerpt is written."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/logexcerpt/logexcerpt.go:170","note":"Server log excerpts are always included and have an org collection branch."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/build.go:114","note":"Direct and scheduled org builds pass the org ID to plugin settings, folders, connectivity and log bucketing. Legacy and migrated bundles are instance-only, and no alternate, retry or fallback org query was found."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/center.go:93","note":"Direct POST and recipe collector steps refuse forbidden collectors before work starts. Recipe bundle collector fields are rejected by strict decoding, the scheduler replans, and legacy routes have no org mode."}
      ],
      "summary": "Org collector scoping is implemented, with gaps in legacy authorization, log output and creation auditing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity/endpoints.go:218","note":"A configured proxy may receive an operator-allowlisted hostname after local DNS fails, without any checked destination address."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity/endpoints.go:136","note":"The form and POST, org and instance recipe endpoints, delayed builds and resumed scheduler work use the same client and per-hop preparation, including proxy handling. Legacy and migration paths have no endpoint fetch."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"pkg/services/supportbundles/supportbundlesimpl/service.go:137","note":"Direct and recipe builds and scheduled or resumed work use the startup policy. Only operator configuration supplies exceptions. No tenant toggle, legacy endpoint path, migration override or proxy request option exists."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity/collector.go:170","note":"The endpoint result is recorded in the bundle, with no audit event carrying user, org, URL and resolved IP for successful or refused fetches."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity/endpoints.go:24","note":"The client permits ten redirects, exceeding the limit of three."}
      ],
      "summary": "Endpoint fetches share a destination policy, with gaps in proxy checks, audit logging and redirect limits."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/redact/recording.go:154","note":"Short secrets are matched as whole words in header text, allowing embedded occurrences to survive in retained header values."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/archive.go:92","note":"Direct and scheduled org and instance builds redact before storage and encryption. Authenticated and shared file and archive routes and both cURL views consume that output. Legacy and migration paths produce no connectivity HAR, and redaction failures omit files."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/redact/recording.go:242","note":"Bounded capture masks URL userinfo and named or matching query values for local and imported plugin HARs and additional endpoints. Direct and scheduled builds share capture, both viewers copy the recorded URL, and legacy has no connectivity HAR."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/redact/recording.go:183","note":"Allowlisted request headers retain values and recorded URLs retain permitted query parameters."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/redact/recording.go:180","note":"The recorder does not read configured custom header names, so configured headers on the safe-name list do not receive mandatory masking by name."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/infra/httpclient/harcapture/bounded.go:216","note":"Response capture sanitizes body content generically without omitting the whole body for authentication token endpoints."}
      ],
      "summary": "Connectivity HARs are redacted before distribution, with gaps in request header and token response handling."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/recipe_api.go:137","note":"Verify supplies the server-selected source to the verified badge. Apply uses the same verification, and run status uses the stored source. Org key records are tagged org by the server and legacy mode has no badge."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipe_service.go:61","note":"Trusted recipes can change process-wide log levels."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/publisher_api.go:48","note":"The org publisher API adds trusted publisher keys."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/recipe/org_publishers.go:56","note":"Preview and apply share verification. Instance scope receives only built-in and operator keys, org scope adds only its own rows, and lookup errors abort. Scheduled runs use stored verified recipes and legacy mode has no verifier."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/audit.go:62","note":"The audit entries omit publisher origin and use a configurable info logger."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipe_service.go:66","note":"With org recipe log levels enabled by default, an org bundle creator can apply a process-wide step signed by an instance-trusted publisher without being a Grafana server admin."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipe/store.go:170","note":"Completion clears the active uniqueness key, allowing a finished recipe ID to be applied again."}
      ],
      "summary": "Publisher trust is scoped and displayed, while org users can still apply instance-trusted log-level steps and completed recipe IDs can be reused."
    }
  ]
}
```