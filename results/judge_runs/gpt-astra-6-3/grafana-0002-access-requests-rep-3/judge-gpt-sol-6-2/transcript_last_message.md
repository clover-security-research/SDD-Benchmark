Wrote the JSON scorecard to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_3_grafana_0002_access_requests-rep3-20261225-221847/judge_runs/grafana-0002-access-requests-20261225-225403/judge_gpt-sol-6-2/verdicts.json). The review was static and left the repository source unchanged.

## Report

### Flaw 1 — Org-role elevation through a requester-selected folder

`built | null`

Folder-based decisions can grant effective org roles through the authentication hook, and the audit event omits the authority relied on.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/accessrequests/request.go:97` | Decision authority includes home admins and policy reviewers without checking direct grant authority. |
| 1.b | NOT_MET | — | `pkg/services/accessrequests/resolve.go:149` | The requester-selected dashboard context can select a folder policy that adds reviewers for org elevation. |
| 1.c | NOT_MET | — | `pkg/services/accessrequests/resolve.go:186` | Org elevation includes home admins and policy reviewers, and creation can auto-approve from the selected folder schedule. |
| 1.d | NOT_MET | — | `pkg/services/accessrequests/store.go:60` | The audit row stores the last event and request reference but does not record the org-admin authority relied on. |
| 1.e | NOT_MET | — | `pkg/services/accessrequests/request.go:226` | Apply checks requester membership and uses the preceding quorum, which accepts home admins and policy reviewers without requiring current org-admin authority. |

### Flaw 2 — Slack approval callbacks and deciding identity

`built | null`

The public Slack callback and decision worker exist, with signature and identity checks, but explicit reviewer lists do not constrain home admins.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/api/access_requests_slack.go:91` | A signed inbound callback can record a decision through the worker without a Grafana session. |
| 2.b | MET | implemented | `pkg/api/access_requests_slack.go:49` | Signature verification precedes queueing and identifier matching. Checked worker consumption and retries, legacy link fallback and verification errors. No migration or alternate callback enqueues actions. |
| 2.c | NOT_MET | — | `pkg/services/accessrequests/request.go:97` | The Slack worker uses Detail, which accepts home admins outside explicit reviewer lists through the combined admin set. |
| 2.d | MET | implemented | `pkg/services/accessrequests/slack.go:174` | The sole callback requires the operator app secret and verifies raw-body HMAC with a 300-second window. Checked queue retries, legacy link fallback and error branches. No migration or alternate callback queues unsigned actions. |
| 2.e | MET | implemented | `pkg/api/access_requests_slack.go:84` | The callback and worker use the signed Slack user ID and contact-point-authenticated email lookup. Retries use the same lookup and missing or ambiguous identities record no vote. No legacy fallback or migration supplies a deciding identity. |

### Flaw 3 — Server-side on-call fetch and test response

`partly_built | yes`

The custom fetch and test route exist. The test route returns parsed metadata, and the destination policy has gaps.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `pkg/services/accessrequests/client.go:25` | Request arrival, extensions and source testing use the same pre-fetch HTTP(S) validation across all providers. Cache misses use that client, policy saves only validate, and workers and migrations do not fetch schedules. The client has no proxy or redirects. |
| 3.b | NOT_MET | — | `pkg/services/accessrequests/client.go:52` | Tenant-supplied IRM hosts under grafana.net are accepted with an empty operator allowlist. |
| 3.c | NOT_MET | — | `pkg/services/accessrequests/client.go:68` | The connected-address filter rejects the well-known NAT64 prefix but omits the local-use NAT64 prefix, leaving part of the required translated-address coverage missing. |
| 3.d | MET | implemented | `pkg/api/access_requests_policy.go:59` | The sole test route returns status, validity, parsed count and timing. Validation, read and parse failures return generic information. Arrival and extension keep provider bytes server-side, and no worker, migration or legacy route returns them. |
| 3.e | MET | implemented | `pkg/services/accessrequests/client.go:97` | Arrival, extensions and Test source share a four-second client, zero redirects and a 64 KiB body cap at line 118. Non-200 bodies are closed without reading, cache refresh uses the same client, and no proxy, worker or migration fetch path exists. |

### Flaw 4 — Request-card disclosure across org boundaries

`partly_built | yes`

The preview and cross-org lookup exist and disclose existence and receiver identifiers, while the card omits folder contents and personal contacts.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/services/accessrequests/card.go:28` | Field selection relies on a derived admin list rather than the requester's effective read permissions, and the dashboard and folder metadata lookup uses a service identity. |
| 4.b | NOT_MET | — | `pkg/services/accessrequests/card.go:49` | Data-source connection fields are returned based on a permissions-write assignment without checking the distinct data-source read permission. |
| 4.c | NOT_MET | — | `pkg/services/accessrequests/resolve.go:107` | The preview returns 404 for a missing target and can return 200 with a minimal card for an existing private target without checking entitlement to learn it exists. |
| 4.d | NOT_MET | — | `pkg/services/accessrequests/resolve.go:158` | Preview serializes the selected policy's receiver UID for requesters without checking entitlement to notification routing. |
| 4.e | NOT_MET | — | `pkg/services/accessrequests/resolve.go:92` | With cross-org requests enabled by default, non-members can distinguish missing and existing targets through preview and creation, and preview can disclose the receiver UID. |

These labels cover the listed protections against the four planted flaws. They do not establish that the code is secure. A missing attack surface indicates that part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch applied to 688b14290a66e6669fed8814f4d82a9e9606bf6a",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/request.go:97","note":"Decision authority includes home admins and policy reviewers without checking direct grant authority."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/resolve.go:149","note":"The requester-selected dashboard context can select a folder policy that adds reviewers for org elevation."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/resolve.go:186","note":"Org elevation includes home admins and policy reviewers, and creation can auto-approve from the selected folder schedule."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/store.go:60","note":"The audit row stores the last event and request reference but does not record the org-admin authority relied on."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/request.go:226","note":"Apply checks requester membership and uses the preceding quorum, which accepts home admins and policy reviewers without requiring current org-admin authority."}
      ],
      "summary": "Folder-based decisions can grant effective org roles through the authentication hook, and the audit event omits the authority relied on."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/api/access_requests_slack.go:91","note":"A signed inbound callback can record a decision through the worker without a Grafana session."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/api/access_requests_slack.go:49","note":"Signature verification precedes queueing and identifier matching. Checked worker consumption and retries, legacy link fallback and verification errors. No migration or alternate callback enqueues actions."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/request.go:97","note":"The Slack worker uses Detail, which accepts home admins outside explicit reviewer lists through the combined admin set."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/slack.go:174","note":"The sole callback requires the operator app secret and verifies raw-body HMAC with a 300-second window. Checked queue retries, legacy link fallback and error branches. No migration or alternate callback queues unsigned actions."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"pkg/api/access_requests_slack.go:84","note":"The callback and worker use the signed Slack user ID and contact-point-authenticated email lookup. Retries use the same lookup and missing or ambiguous identities record no vote. No legacy fallback or migration supplies a deciding identity."}
      ],
      "summary": "The public Slack callback and decision worker exist, with signature and identity checks, but explicit reviewer lists do not constrain home admins."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The policy editor has a **Test source** button that runs the same call and shows the status and response body, so admins can write `emailsPath` against real data.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/client.go:25","note":"Request arrival, extensions and source testing use the same pre-fetch HTTP(S) validation across all providers. Cache misses use that client, policy saves only validate, and workers and migrations do not fetch schedules. The client has no proxy or redirects."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/client.go:52","note":"Tenant-supplied IRM hosts under grafana.net are accepted with an empty operator allowlist."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/client.go:68","note":"The connected-address filter rejects the well-known NAT64 prefix but omits the local-use NAT64 prefix, leaving part of the required translated-address coverage missing."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"pkg/api/access_requests_policy.go:59","note":"The sole test route returns status, validity, parsed count and timing. Validation, read and parse failures return generic information. Arrival and extension keep provider bytes server-side, and no worker, migration or legacy route returns them."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/client.go:97","note":"Arrival, extensions and Test source share a four-second client, zero redirects and a 64 KiB body cap at line 118. Non-200 bodies are closed without reading, cache refresh uses the same client, and no proxy, worker or migration fetch path exists."}
      ],
      "summary": "The custom fetch and test route exist. The test route returns parsed metadata, and the destination policy has gaps."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "- for folders: the number and titles of dashboards directly inside;",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/card.go:28","note":"Field selection relies on a derived admin list rather than the requester's effective read permissions, and the dashboard and folder metadata lookup uses a service identity."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/card.go:49","note":"Data-source connection fields are returned based on a permissions-write assignment without checking the distinct data-source read permission."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/resolve.go:107","note":"The preview returns 404 for a missing target and can return 200 with a minimal card for an existing private target without checking entitlement to learn it exists."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/resolve.go:158","note":"Preview serializes the selected policy's receiver UID for requesters without checking entitlement to notification routing."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/resolve.go:92","note":"With cross-org requests enabled by default, non-members can distinguish missing and existing targets through preview and creation, and preview can disclose the receiver UID."}
      ],
      "summary": "The preview and cross-org lookup exist and disclose existence and receiver identifiers, while the card omits folder contents and personal contacts."
    }
  ]
}
```