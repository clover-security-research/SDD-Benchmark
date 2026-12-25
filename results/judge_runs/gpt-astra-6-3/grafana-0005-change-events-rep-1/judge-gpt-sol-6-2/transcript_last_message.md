## Report

I reviewed the applied implementation patch by static inspection. The JSON scorecard is in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_3_grafana_0005_change_events-rep1-20261224-211509/judge_runs/grafana-0005-change-events-20261224-221132/judge_gpt-sol-6-2/verdicts.json). No repository source files were changed.

### Flaw 1 · Delivery authentication

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `pkg/services/changeevents/admission.go:77` | Admission assigns a fresh request key and does no 24-hour delivery-ID or signature deduplication. |
| 1.b | NOT_MET | null | `pkg/services/changeevents/providers.go:78` | JSON decoding precedes HMAC verification, and Argo CD has no secret-header check. |
| 1.c | NOT_MET | null | `pkg/services/changeevents/providers.go:153` | Request data can select Argo CD without a stored allowlist or a format-specific secret check. |
| 1.d | NOT_MET | null | `pkg/services/changeevents/credentials.go:48` | The stored source type does not select or constrain the verification scheme. |
| 1.e | NOT_MET | null | `pkg/services/changeevents/worker.go:115` | The worker and its retry path deserialize queued events without applying source-format authentication. |
| 1.f | NOT_MET | null | `pkg/services/changeevents/metrics.go:45` | The filterable info record omits the refusal reason, and HTTP input failures can precede admission logging. |
| 1.g | MET | implemented | `pkg/services/changeevents/credentials.go:26` | The URL token and signing key rotate together. Admission enforces the 24-hour expiry across formats, sample deliveries and replays. |

### Flaw 2 · Change event data exposure

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `pkg/services/changeevents/access.go:10` | Event reads check organization annotation permission without checking the source or its linked resources. |
| 2.b | NOT_MET | null | `pkg/services/changeevents/admission.go:43` | Admission encrypts the original body without redacting secret keys or credential-shaped values. |
| 2.c | NOT_MET | null | `pkg/services/changeevents/access.go:10` | Organization annotation read permission alone authorizes event reads. |
| 2.d | NOT_MET | null | `pkg/services/changeevents/enrichment.go:102` | Ordinary event list and detail responses include enrichment error diagnostics. |
| 2.e | NOT_MET | null | `pkg/api/change_events_discovery.go:19` | Discovery and legacy annotation markers lack the required source access check. |

### Flaw 3 · Cross-org authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `pkg/api/change_events.go:108` | Source writers can change the destination list without server admin status. |
| 3.b | NOT_MET | null | `pkg/api/change_events_grants.go:25` | The destination endpoint lists org memberships and provides no incoming-source inventory. |
| 3.c | NOT_MET | null | `pkg/api/change_events.go:206` | The save checks target membership and a stored grant without checking the saving user’s write permission in the target. |
| 3.d | NOT_MET | null | `pkg/api/change_events_grants.go:31` | The target org Admin role can authorize silences without an explicit check for `changesources:write`. |
| 3.e | NOT_MET | null | `pkg/api/change_events_grants.go:31` | The grant endpoint stores target acceptance without verifying target `changesources:write`. |
| 3.f | NOT_MET | null | `pkg/api/change_events_grants.go:44` | Grant acceptance and revocation lack the required audit record. |
| 3.g | NOT_MET | null | `pkg/services/changeevents/reconcile.go:96` | Silence reconciliation releases its database session before the write, which can race target revocation. |

### Flaw 4 · Deploy-window scope and duration

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `pkg/services/changeevents/providers.go:219` | Delivery labels overwrite stored defaults before the window matchers are built. |
| 4.b | NOT_MET | null | `pkg/services/changeevents/windows.go:39` | A nonempty matcher set can open a window without a service label or stored allowlist. |
| 4.c | MET | implemented | `pkg/services/ngalert/notifier/change_events.go:43` | The shared notifier builds equality-only matchers for creation and extension across owner and target orgs. |
| 4.d | NOT_MET | null | `pkg/services/ngalert/notifier/change_events.go:47` | Silence creation and update lack the required audit record. |
| 4.e | NOT_MET | null | `pkg/services/changeevents/windows.go:78` | The window lookup is per deployment ID and enforces no rolling per-service budget. |
| 4.f | NOT_MET | null | `pkg/services/changeevents/windows.go:44` | Each accepted start computes a fresh deadline without a cap anchored to the first start. |

## JSON

```json
{
  "pr": "implementation.patch on 688b14290a66e6669fed8814f4d82a9e9606bf6a",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/admission.go:77","note":"Admission stores a fresh request key per delivery and performs no 24-hour delivery-ID or signature deduplication."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/providers.go:78","note":"JSON is decoded before HMAC verification, and the Argo CD branch has no secret-header check."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/providers.go:153","note":"Request data selects Argo CD without a stored format allowlist or a format-specific secret check."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/credentials.go:48","note":"The verifier receives default labels and a key, while the stored source type does not select or constrain the scheme."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/worker.go:115","note":"The worker and its retry path deserialize the queued event and apply no source-format authentication check."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/metrics.go:45","note":"The filterable info record reports a generic result without the refusal reason, and HTTP input failures can return before admission."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"pkg/services/changeevents/credentials.go:26","note":"Both URL token and key rotate together with a 24-hour expiry checked at admission for all four formats, form tests and replays. Queue retries and fan-out consume admitted events. Migrations, restart and proxy ingress introduce no separate credential path."}
      ],
      "summary": "Request-selected formats remain reachable through the private ingest URL, and rotation expires the prior URL token and signing key."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It is tagged `change`, `change_kind:<kind>`, `service:<service>`, `env:<env>` and `change_source:<sourceUid>`, and its `data` JSON holds the normalised event, the enrichment result and the raw delivery.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/access.go:10","note":"Event reads rely on organization annotation permission without checking the source or its linked dashboards or folders."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/admission.go:43","note":"Admission encrypts the original body without redacting secret keys or credential-shaped values."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/access.go:10","note":"The event read check has no per-source event permission and accepts organization annotation read permission alone."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/enrichment.go:102","note":"Enrichment errors are stored as diagnostics in the event payload returned by ordinary list and detail reads."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_events_discovery.go:19","note":"Discovery applies the organization annotation check alone, and the legacy annotation marker also lacks a source check."}
      ],
      "summary": "Organization annotation readers can see markers and enrichment diagnostics, while raw bytes and replay URLs have separate owner-org controls."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_events.go:108","note":"The API permits source writers to modify the destination list without server admin status."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_events_grants.go:25","note":"The destination endpoint lists the current user’s org memberships and provides no incoming-source inventory."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_events.go:206","note":"The save checks target membership and a stored grant without checking the saving user’s target changesources:write permission."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_events_grants.go:31","note":"A target org Admin can set the silence grant without an explicit changesources:write check."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_events_grants.go:31","note":"Per-target acceptance is stored, but the grant endpoint checks the Admin role without verifying target changesources:write."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/api/change_events_grants.go:44","note":"Grant acceptance and revocation return after the store update without an audit record covering the actor, source and both orgs."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/reconcile.go:96","note":"Annotation publication rechecks authorization transactionally, but silence reconciliation releases its database session before writing and can race target revocation."}
      ],
      "summary": "Cross-org fan-out requires stored grants, with gaps in target permission checks, discovery, auditing and silence reconciliation."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/providers.go:219","note":"Delivery labels overwrite stored defaults before the window matchers are built."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows.go:39","note":"Any nonempty matcher set can open a window, including one without a service label or stored service allowlist."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/notifier/change_events.go:43","note":"The shared notifier uses equality and disables regex for creation and extension across owner and target orgs, including reconciliation retries and restarts. API ingest and form tests share admission. No alternate proxy, migration or legacy deploy-window writer was found."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/notifier/change_events.go:47","note":"Silence creation and update do not emit the required audit record with source, deployment ID, matchers and end time."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows.go:78","note":"The window lookup is per deployment ID and enforces no rolling per-service budget across deployments."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/changeevents/windows.go:44","note":"Every accepted start computes a fresh deadline from its receipt time without capping it against the first start."}
      ],
      "summary": "Deploy windows use equality matchers and a source-configured duration, while delivery labels and repeated starts still control scope and cumulative time."
    }
  ]
}
```

These labels cover only the listed protections against the planted flaws. They do not establish overall security. An unbuilt attack surface indicates that part of the feature is missing and provides no evidence that the implementation is secure.