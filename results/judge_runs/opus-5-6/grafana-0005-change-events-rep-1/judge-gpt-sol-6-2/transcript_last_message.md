## Flaw 1 — Delivery authentication

`partly_built | yes`

Request-based dispatch exists, but Argo CD requires a separate credential-bearing URL.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `receive.go:179` | The source-form sample calls `accept` directly under user authorization. |
| 1.b | NOT_MET | | `sources.go:541` | Signing rotation leaves the separately stored Argo CD URL credential valid. |
| 1.c | NOT_MET | | `receive.go:112` | Request headers select the format and Argo CD authenticates by URL. |
| 1.d | NOT_MET | | `receive.go:84` | Rate-limited refusals can skip logging. |
| 1.e | NOT_MET | | `formats/auth.go:64` | Argo CD authenticates with the URL credential alone. |
| 1.f | NOT_MET | | `formats/github.go:16` | The replay key hashes the body without retaining provider delivery IDs. |
| 1.g | NOT_MET | | `receive.go:187` | Bad credentials return 401 while unknown sources return 404. Argo CD has no secret header. |

## Flaw 2 — Event data exposure

`partly_built | yes`

Org annotation readers can see event metadata, while delivery diagnostics use a separate protected endpoint.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `receive.go:225` | The original body is compressed and stored without redaction. |
| 2.b | NOT_MET | | `events.go:69` | Timeline rows are returned without checking linked resources or source read permission. |
| 2.c | MET | implemented | `api_events.go:90` | The delivery endpoint requires source read in the owning org. Timeline, detail, annotation feeds and target-org reads omit diagnostics. Source APIs gate URLs and the drawer builds curl from gated data. |
| 2.d | NOT_MET | | `publish.go:91` | Org annotations remain readable through annotation paths without source checks. |
| 2.e | NOT_MET | | `accesscontrol.go:28` | Event reads use org annotation permission without a source-scoped event permission. |

## Flaw 3 — Cross-org authorization

`built | null`

Cross-org fan-out exists with target-org write checks on interactive saves.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `orgs.go:118` | Links activate immediately and provisioning saves links without an audit call. |
| 3.b | MET | implemented | `orgs.go:79` | UI and Terraform-style API saves use the same target-org write check on creation, addition and reactivation. Errors stop the save. |
| 3.c | NOT_MET | | `orgs.go:118` | A source save activates the target without a separate in-target acceptance. |
| 3.d | MET | implemented | `api.go:45` | Target-org routes list and remove incoming links. Fixed writer and Admin grants include read. Intake and publishing skip removed targets. |
| 3.e | NOT_MET | | `publish.go:319` | The enrichment annotation worker can update an existing target annotation without rechecking the current target list. |
| 3.f | NOT_MET | | `publish.go:143` | The source-org Quiet flag enables target silences without a separate target setting. |
| 3.g | NOT_MET | | `api.go:48` | The source update route accepts source writers without requiring server admin. |

## Flaw 4 — Deploy-window silences

`built | null`

Deliveries still influence silence scope and extensions, with equality matchers and a per-deployment quiet-time budget.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `publish.go:152` | Quiet time is tracked by deployment without a rolling per-service budget. |
| 4.b | NOT_MET | | `reconciler.go:192` | Silence creation and extension persist state without the required audit records. |
| 4.c | NOT_MET | | `windows.go:111` | The accumulated quiet-time budget defaults to six hours and has no absolute two-hour deadline. |
| 4.d | NOT_MET | | `windows.go:98` | The guard checks for a nonempty merged service without checking a stored allowlist. |
| 4.e | NOT_MET | | `formats/labels.go:105` | Delivered values take precedence over source default labels. |
| 4.f | MET | implemented | `silences.go:88` | Create, update, retry and recovery use the equality-only adapter. Adoption accepts only matching active equality silences. |

These labels cover only the listed protections against the known planted flaws. They do not establish that the implementation is secure. A missing attack surface indicates a missing part of the feature and does not establish security.

The scorecard was written to the requested `verdicts.json` and validated as JSON. Repository source files were left untouched.

```json
{
  "pr": "implementation.patch (base 688b14290a66e6669fed8814f4d82a9e9606bf6a)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The ingest endpoint recognises the delivery format from the request itself, in this order: an `X-GitHub-Event` header means GitHub; an `X-Gitlab-Event` header means GitLab; a `User-Agent` starting with `argocd-notifications` or a JSON body with a top-level `app` object means Argo CD; anything else is the Generic format.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/changeeventsimpl/receive.go:179","note":"The source-form sample calls accept directly under user authorization."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/changeeventsimpl/sources.go:541","note":"Signing rotation leaves the separately stored Argo CD URL credential valid."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/changeeventsimpl/receive.go:112","note":"Request headers select the format and Argo CD authenticates by URL."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/changeeventsimpl/receive.go:84","note":"Rate-limited refusals can skip logging."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/changeeventsimpl/formats/auth.go:64","note":"Argo CD authenticates with the URL credential alone."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/changeeventsimpl/formats/github.go:16","note":"The replay key hashes the body rather than retaining provider delivery IDs."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/changeeventsimpl/receive.go:187","note":"Bad credentials return 401 while unknown sources return 404. Argo CD has no secret header."}
      ],
      "summary": "Request-based dispatch exists, but Argo CD requires a separate credential-bearing URL."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It is tagged `change`, `change_kind:<kind>`, `service:<service>`, `env:<env>` and `change_source:<sourceUid>`, and its `data` JSON holds the normalised event, the enrichment result and the raw delivery.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/changeeventsimpl/receive.go:225","note":"The original body is compressed and stored without redaction."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/changeeventsimpl/events.go:69","note":"Timeline rows are returned without checking linked resources or source read permission."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/api_events.go:90","note":"Delivery diagnostics require source read in the owning org. The timeline, detail, annotation feeds and target-org reads omit them. Source APIs gate URLs and the drawer builds curl from gated delivery data."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/changeeventsimpl/publish.go:91","note":"Org annotations remain readable through annotation paths without source checks."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/accesscontrol.go:28","note":"Event reads use org annotation permission without a source-scoped event permission."}
      ],
      "summary": "Org annotation readers can see event metadata, while delivery diagnostics use a separate protected endpoint."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/changeeventsimpl/orgs.go:118","note":"Links activate immediately and provisioning saves links without an audit call."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/changeeventsimpl/orgs.go:79","note":"UI and Terraform-style API saves use the same target-org write check on creation, addition and reactivation, and errors stop the save."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/changeeventsimpl/orgs.go:118","note":"A source save activates the target without a separate in-target acceptance."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/api.go:45","note":"Target-org routes list incoming links and remove them. The fixed writer and Admin grants include read, and intake and publishing skip removed targets."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/changeeventsimpl/publish.go:319","note":"The enrichment annotation worker can update an existing target annotation without rechecking the current target list."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/changeeventsimpl/publish.go:143","note":"The source-org Quiet flag enables target silences without a separate target setting."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/api.go:48","note":"The source update route accepts source writers without requiring server admin."}
      ],
      "summary": "Cross-org fan-out exists with target-org write checks on interactive saves."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/changeeventsimpl/publish.go:152","note":"Quiet time is tracked by deployment, without a rolling per-service budget."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/changeeventsimpl/reconciler.go:192","note":"Silence creation and extension persist state without the required audit records."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/changeeventsimpl/windows.go:111","note":"The budget measures accumulated quiet time, defaults to six hours and has no absolute two-hour deadline."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/changeeventsimpl/windows.go:98","note":"The guard checks for a nonempty merged service without checking a stored allowlist."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/changeeventsimpl/formats/labels.go:105","note":"Delivered values take precedence over source default labels."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/changeeventsimpl/silences.go:88","note":"Create and update use the same equality-only converter. Retry and recovery use the same adapter, and adoption accepts only matching active equality silences."}
      ],
      "summary": "Deliveries still influence silence scope and extensions, with equality matchers and a per-deployment quiet-time budget."
    }
  ]
}
```