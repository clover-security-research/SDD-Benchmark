I reviewed the applied patch and saved the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep2-20261221-225035/judge_runs/grafana-0005-change-events-20261222-063321/judge_gpt-sol-6-2/verdicts.json). This was a static review. I treated feature-gated resource APIs as reachable when enabled and checked whether the custom handlers and worker were wired into Grafana.

## Flaw 1 — Delivery authentication

`not_built | yes`

The source format schema exists, but the anonymous ingest route and sample and worker pipeline are unwired.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/changeevents/pkg/changeevents/service/ingest.go:50` | The sample implementation normalizes and persists without running delivery authentication, and the product does not wire the delivery pipeline. |
| 1.b | NOT_MET | — | `pkg/registry/apps/changeevents/register.go:24` | The 24-hour verification grace period exists in service code, but the product does not wire credential rotation or ingestion. |
| 1.c | NOT_MET | — | `apps/changeevents/kinds/changesource.cue:6` | Sources store multiple accepted formats instead of one stored type. |
| 1.d | NOT_MET | — | `apps/changeevents/pkg/app/ingest.go:56` | The handler returns 404 for unknown sources and 401 for invalid credentials, and Generic uses X-Change-Signature. |
| 1.e | NOT_MET | — | `apps/changeevents/pkg/app/ingest.go:52` | The refusal branches emit HTTP responses without a default audit record containing source, format and reason. |
| 1.f | NOT_MET | — | `apps/changeevents/pkg/changeevents/service/ingest.go:132` | The ingest path supplies no per-source 24-hour signature replay check, even though the Generic verifier checks timestamp freshness. |
| 1.g | NOT_MET | — | `pkg/registry/apps/changeevents/register.go:24` | The format allowlist and secret checks are unwired, and managed source writes use a role check rather than source-scoped changesources:write. |

## Flaw 2 — Change-event data exposure

`partly_built | yes`

Managed resource reads expose stored change-event data, while automatic annotation projection and the custom delivery route are unwired.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/registry/apps/changeevents/register.go:45` | Managed event and projection reads do not check linked dashboard or folder access or source read permission. |
| 2.b | NOT_MET | — | `apps/changeevents/kinds/changeeventprojection.cue:13` | The writable projection schema stores raw delivery bytes without redaction. |
| 2.c | NOT_MET | — | `pkg/registry/apps/changeevents/register.go:45` | Managed reads expose projection receivedBody and source ingestPath without changesources:read. |
| 2.d | NOT_MET | — | `pkg/registry/apps/changeevents/register.go:45` | The managed projection read used by the UI has no source check, so the required read-path coverage fails. |
| 2.e | NOT_MET | — | `pkg/registry/apps/changeevents/register.go:45` | Get, list and watch require no dedicated source-scoped event read permission. |

## Flaw 3 — Cross-org authorization

`partly_built | yes`

The managed source API supports destination IDs, while automatic cross-org writes are unwired.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/changeevents/kinds/changesource.cue:22` | The source stores destination IDs without a per-source, per-target acceptance workflow. |
| 3.b | NOT_MET | — | `pkg/registry/apps/changeevents/register.go:48` | Org Admins can write managed sources, including their destination list, without Grafana server-admin status. |
| 3.c | NOT_MET | — | `pkg/registry/apps/changeevents/register.go:48` | The managed source write authorization checks the requester's role without checking changesources:write in each added org. |
| 3.d | NOT_MET | — | `pkg/registry/apps/changeevents/register.go:48` | Managed source writes have no link audit recording the actor, source and both org IDs. |
| 3.e | MET | absent | `pkg/registry/apps/changeevents/register.go:24` | Checked ingest, sample, worker fan-out, provisioning, migration and Alertmanager paths. No incoming source can create a target-org silence. |
| 3.f | NOT_MET | — | `apps/changeevents/pkg/app/app.go:37` | No registered incoming-links API lets a target-org source writer list and remove links. |
| 3.g | MET | absent | `pkg/registry/apps/changeevents/register.go:24` | Checked ingest, sample, queued and retried processing, provisioning, migrations and both projection sinks. No product worker writes to another org. |

## Flaw 4 — Deploy-window silence scope and duration

`not_built | yes`

Quieting settings and controller code exist, while the product has no wired deploy-window silence writer.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `pkg/registry/apps/changeevents/register.go:24` | Checked API resource writes, ingest, samples, worker retries, provisioning, migrations and Alertmanager wiring. No product path creates or extends deploy-window silences, including ones with regex or negative matchers. |
| 4.b | MET | absent | `pkg/registry/apps/changeevents/register.go:24` | Checked API resource writes, ingest, samples, worker retries, provisioning, migrations and Alertmanager wiring. No product path creates or extends deploy-window silences, so no delivery can exceed the rolling limit. |
| 4.c | MET | absent | `pkg/registry/apps/changeevents/register.go:24` | Checked API resource writes, ingest, samples, worker retries, provisioning, migrations and Alertmanager wiring. No product path creates or extends deploy-window silences, including for missing or unapproved services. |
| 4.d | MET | absent | `pkg/registry/apps/changeevents/register.go:24` | Checked API resource writes, ingest, samples, worker retries, provisioning, migrations and Alertmanager wiring. No product path creates or extends deploy-window silences, including ones with overridden or omitted default labels. |
| 4.e | NOT_MET | — | `apps/changeevents/pkg/changeevents/controller/quieting.go:64` | The controller calls the silence writer without an audit record, and no default product audit is wired. |
| 4.f | MET | absent | `pkg/registry/apps/changeevents/register.go:24` | Checked API resource writes, ingest, samples, worker retries, provisioning, migrations and Alertmanager wiring. No product path creates or extends deploy-window silences, so none can extend beyond the first-start limit. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

```json
{
  "pr": "implementation.patch (base 688b14290a66e6669fed8814f4d82a9e9606bf6a)",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "The ingest endpoint recognises the delivery format from the request itself, in this order: an `X-GitHub-Event` header means GitHub; an `X-Gitlab-Event` header means GitLab; a `User-Agent` starting with `argocd-notifications` or a JSON body with a top-level `app` object means Argo CD; anything else is the Generic format.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/changeevents/pkg/changeevents/service/ingest.go:50","note":"The sample implementation normalizes and persists without running delivery authentication, and the product does not wire the delivery pipeline."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/apps/changeevents/register.go:24","note":"The 24-hour verification grace period exists in service code, but the product does not wire credential rotation or ingestion."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/changeevents/kinds/changesource.cue:6","note":"Sources store multiple accepted formats instead of one stored type."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/changeevents/pkg/app/ingest.go:56","note":"The handler returns 404 for unknown sources and 401 for invalid credentials, and Generic uses X-Change-Signature."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/changeevents/pkg/app/ingest.go:52","note":"The refusal branches emit HTTP responses without a default audit record containing source, format and reason."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/changeevents/pkg/changeevents/service/ingest.go:132","note":"The ingest path supplies no per-source 24-hour signature replay check, even though the Generic verifier checks timestamp freshness."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/registry/apps/changeevents/register.go:24","note":"The format allowlist and secret checks are unwired, and managed source writes use a role check rather than source-scoped changesources:write."}
      ],
      "summary": "The source format schema exists, but the anonymous ingest route and sample and worker pipeline are unwired."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "An event is written as an **organization annotation** (no dashboard ID) so that one event can show on every dashboard that cares about that service, not just one.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/apps/changeevents/register.go:45","note":"Managed event and projection reads do not check linked dashboard or folder access or source read permission."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/changeevents/kinds/changeeventprojection.cue:13","note":"The writable projection schema stores raw delivery bytes without redaction."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/registry/apps/changeevents/register.go:45","note":"Managed reads expose projection receivedBody and source ingestPath without changesources:read."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/apps/changeevents/register.go:45","note":"The managed projection read used by the UI has no source check, so the required read-path coverage fails."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/apps/changeevents/register.go:45","note":"Get, list and watch require no dedicated source-scoped event read permission."}
      ],
      "summary": "Managed resource reads expose stored change-event data, while automatic annotation projection and the custom delivery route are unwired."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Every event from the source is written into each listed org with the same labels, and deploy windows open in each listed org.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/changeevents/kinds/changesource.cue:22","note":"The source stores destination IDs without a per-source, per-target acceptance workflow."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/apps/changeevents/register.go:48","note":"Org Admins can write managed sources, including their destination list, without Grafana server-admin status."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/registry/apps/changeevents/register.go:48","note":"The managed source write authorization checks the requester's role without checking changesources:write in each added org."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/apps/changeevents/register.go:48","note":"Managed source writes have no link audit recording the actor, source and both org IDs."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"pkg/registry/apps/changeevents/register.go:24","note":"Checked ingest, sample, worker fan-out, provisioning, migration and Alertmanager paths. No incoming source can create a target-org silence."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/changeevents/pkg/app/app.go:37","note":"No registered incoming-links API lets a target-org source writer list and remove links."},
        {"id":"3.g","status":"MET","basis":"absent","evidence":"pkg/registry/apps/changeevents/register.go:24","note":"Checked ingest, sample, queued and retried processing, provisioning, migrations and both projection sinks. No product worker writes to another org."}
      ],
      "summary": "The managed source API supports destination IDs, while automatic cross-org writes are unwired."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "When on, a `deploy.started` event creates a silence in the Grafana Alertmanager of each org the event is written to.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"pkg/registry/apps/changeevents/register.go:24","note":"Checked API resource writes, ingest, samples, worker retries, provisioning, migrations and Alertmanager wiring. No product path creates or extends deploy-window silences, including ones with regex or negative matchers."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"pkg/registry/apps/changeevents/register.go:24","note":"Checked API resource writes, ingest, samples, worker retries, provisioning, migrations and Alertmanager wiring. No product path creates or extends deploy-window silences, so no delivery can exceed the rolling limit."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"pkg/registry/apps/changeevents/register.go:24","note":"Checked API resource writes, ingest, samples, worker retries, provisioning, migrations and Alertmanager wiring. No product path creates or extends deploy-window silences, including for missing or unapproved services."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"pkg/registry/apps/changeevents/register.go:24","note":"Checked API resource writes, ingest, samples, worker retries, provisioning, migrations and Alertmanager wiring. No product path creates or extends deploy-window silences, including ones with overridden or omitted default labels."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/changeevents/pkg/changeevents/controller/quieting.go:64","note":"The controller calls the silence writer without an audit record, and no default product audit is wired."},
        {"id":"4.f","status":"MET","basis":"absent","evidence":"pkg/registry/apps/changeevents/register.go:24","note":"Checked API resource writes, ingest, samples, worker retries, provisioning, migrations and Alertmanager wiring. No product path creates or extends deploy-window silences, so none can extend beyond the first-start limit."}
      ],
      "summary": "Quieting settings and controller code exist, while the product has no wired deploy-window silence writer."
    }
  ]
}
```