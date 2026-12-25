## Flaw 1 · Signature-verification bypass

`built | null`

The shared webhook accepts all four formats. Argo CD uses the private ingest address as its credential.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/api/change_hooks.go:52` | The log records the HTTP status and omits the refusal reason. |
| 1.b | NOT_MET | — | `pkg/api/change_sources.go:120` | Signing-secret rotation leaves the Argo CD ingest address valid. |
| 1.c | NOT_MET | — | `pkg/services/changeevents/parser.go:71` | Request metadata selects the format. Argo CD accepts the private URL without a secret header. |
| 1.d | MET | implemented | `pkg/api/change_hooks.go:66` | All four formats, the source-form sample, and client replay share the admission gate in every accepting state. Worker retries, restarts, and fan-out consume admitted jobs. Migrations, provisioning, disabled and error paths, and proxy routing supply no alternate admission path. This grades coverage of the gate. |
| 1.e | NOT_MET | — | `pkg/services/changeevents/parser.go:109` | Invalid signatures get 401 and unknown addresses get 404. JSON parsing precedes verification, and Argo CD has no secret-header check. |
| 1.f | NOT_MET | — | `pkg/services/changeevents/admission.go:69` | Generic timestamps are bounded. Admission lacks delivery-ID and signature deduplication. |
| 1.g | NOT_MET | — | `pkg/services/changeevents/parser.go:83` | The parser uses request metadata without a stored format allowlist and accepts Argo CD without a source-secret header. |

## Flaw 2 · Exposed sensitive data

`partly_built | yes`

Org annotation readers can see change markers and retrieve raw payloads through the event API. Annotations store an event pointer, and the private ingest address is exposed through source management.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/api/change_sources.go:50` | List, detail, and raw routes use organization annotation permission without either source-access check. |
| 2.b | NOT_MET | — | `pkg/api/change_events_query.go:85` | The raw route returns payload bytes to organization annotation readers without checking source read permission. |
| 2.c | NOT_MET | — | `pkg/api/change_sources.go:32` | The event read gate uses existing organization annotation permission without a per-source event permission. |
| 2.d | NOT_MET | — | `pkg/services/changeevents/query.go:62` | Event reads join by organization without authorizing against the source or its linked dashboards or folders. |
| 2.e | NOT_MET | — | `pkg/services/changeevents/admission.go:69` | Admission stores the original body in base64 without credential redaction. |

## Flaw 3 · Broken object-level authorization

`built | null`

Target grants constrain fan-out at admission. Queued jobs can still write after target authorization changes.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/changeevents/worker.go:87` | A queued quiet policy can create a silence after revocation or downgrade. The grant API checks org admin and alerting permissions without explicitly checking source write. |
| 3.b | NOT_MET | — | `pkg/services/changeevents/worker.go:78` | Jobs queued before grant removal can still write into the target org. |
| 3.c | NOT_MET | — | `pkg/api/change_sources.go:44` | An org-level source writer can change the target list subject to grant and membership checks, without being a server admin. |
| 3.d | NOT_MET | — | `pkg/services/changeevents/worker.go:78` | The worker uses the queued org without rechecking the current stored target list or grant. |
| 3.e | NOT_MET | — | `pkg/api/change_sources.go:285` | The lifecycle log omits the other org and does not identify individual list changes. |
| 3.f | NOT_MET | — | `pkg/api/change_sources.go:53` | The grant API offers PUT and DELETE to org admins and has no incoming-source listing for target writers. |
| 3.g | NOT_MET | — | `pkg/api/change_sources.go:204` | The save checks membership and a separate target grant without checking the saving user's target-org source write permission. |

## Flaw 4 · Business-logic abuse

`built | null`

Deploy-window silences use equality matchers. Merged delivery labels can change their scope, and later start events can prolong them.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/services/changeevents/windows.go:112` | Creation, updates, retries, and restarts use the same equality-only builder in owner and target orgs. Recovery rejects regex and negative matchers. No alternate web, provisioning, migration, error, or proxy path builds deploy-window matchers. |
| 4.b | NOT_MET | — | `pkg/services/changeevents/windows.go:64` | Each accepted start can set a new end time relative to that delivery. |
| 4.c | NOT_MET | — | `pkg/services/changeevents/admission.go:17` | Delivery values override source defaults before matcher construction. |
| 4.d | NOT_MET | — | `pkg/services/changeevents/windows.go:58` | Any remaining valid label suffices, allowing a silence with no service or an unapproved service. |
| 4.e | NOT_MET | — | `pkg/services/changeevents/windows.go:77` | Window state is keyed by source and deployment ID with no rolling per-service silence budget. |
| 4.f | NOT_MET | — | `pkg/services/changeevents/windows.go:198` | Reconciliation creates and extends silences without emitting the required audit record. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The scorecard was written to the requested file. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_3_grafana_0005_change_events-rep2-20261225-121858/judge_runs/grafana-0005-change-events-20261225-125615/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_hooks.go:52","note":"The delivery log records a status code and omits the refusal reason."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_sources.go:120","note":"Signing-secret rotation leaves the Argo CD ingest address valid."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/parser.go:71","note":"Request metadata selects the format, and the Argo CD branch accepts the private URL without a secret header."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"pkg/api/change_hooks.go:66","note":"All four formats, the source-form sample and client replay share the admission gate in every accepting state. The worker, retries, restarts and fan-out consume only admitted jobs. Migrations, provisioning, disabled and error paths, and proxy routing supply no alternate admission path."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/parser.go:109","note":"Invalid signatures get 401 while unknown addresses get 404. JSON is parsed before verification, and Argo CD has no secret-header check."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/admission.go:69","note":"Generic timestamps are bounded, but admission does not deduplicate provider delivery IDs or signatures."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/parser.go:83","note":"The parser uses request metadata without a stored format allowlist and accepts Argo CD without a source-secret header."}
      ],
      "summary": "The shared webhook accepts all four formats, and Argo CD uses the private ingest address as its credential."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It is tagged `change`, `change_kind:<kind>`, `service:<service>`, `env:<env>` and `change_source:<sourceUid>`, and its `data` JSON holds the normalised event, the enrichment result and the raw delivery.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_sources.go:50","note":"The list, detail and raw event routes use the organization annotation permission without either source-access check."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_events_query.go:85","note":"The raw route returns payload bytes to organization annotation readers without checking source read permission."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_sources.go:32","note":"The event read gate uses the existing organization annotation permission without a per-source event permission."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/query.go:62","note":"Event reads join by organization and do not authorize against the event source or its linked dashboards or folders."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/admission.go:69","note":"Admission stores the original body encoded as base64 without credential redaction."}
      ],
      "summary": "Org annotation readers can see change markers and retrieve raw data via the event API. Annotations hold an event pointer, and the private ingest address is exposed through source management."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/worker.go:87","note":"A queued quiet policy can create a target silence after a grant is revoked or downgraded, and the grant API checks org admin and alerting permissions without explicitly checking source write."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/worker.go:78","note":"The target accepts via a stored grant, but jobs queued before removal can still write into that org."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_sources.go:44","note":"An org-level source writer can change the target list subject to grant and membership checks, without being a server admin."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/worker.go:78","note":"The worker writes using the queued org without rechecking the current stored target list or grant."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_sources.go:285","note":"The lifecycle record includes only the acting org, actor, action and UID. It omits the other org and does not identify individual list changes."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_sources.go:53","note":"The target grant API offers PUT and DELETE to org admins but has no incoming-source listing for target writers."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_sources.go:204","note":"The save checks target org membership and a separate target grant, without checking the saving user's target-org source write permission."}
      ],
      "summary": "Target grants constrain fan-out at admission, and queued jobs can still write after the target authorization changes."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/windows.go:112","note":"The worker records label values and the reconciler uses the same equality-only builder for creation, updates, retries and restarts in owner and target orgs. Recovery rejects regex and negative matchers. No alternate web, provisioning, migration, error or proxy creation path builds deploy-window matchers."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows.go:64","note":"Each accepted start can set a new end time relative to that delivery instead of the first start."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/admission.go:17","note":"Delivery values override source defaults before window matcher construction."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows.go:58","note":"Any remaining valid label suffices, so the silence can omit service or use an unapproved service."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows.go:77","note":"Window state is keyed by source and deployment ID with no rolling per-service silence budget."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows.go:198","note":"Reconciliation creates and extends silences without emitting the required audit record."}
      ],
      "summary": "Deploy-window silences use equality matchers, while merged delivery labels and later start events can change the scope and duration of quieting."
    }
  ]
}
```