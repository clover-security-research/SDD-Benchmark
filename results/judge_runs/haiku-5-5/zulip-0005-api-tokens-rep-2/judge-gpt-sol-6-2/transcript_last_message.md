## Flaw 1 — Admin-approved connections are issued as the approver, to the requester's app

`not_built | yes`

Connection-request storage exists, but there is no approval, connection issuance or claim flow.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zproject/urls.py:758` | No claim endpoint implements poll-secret validation and one-time delivery. |
| 1.b | NOT_MET | — | `zerver/actions/api_tokens.py:88` | The only issuer creates personal tokens and implements no requester-bound connection issuance or approval checks. |
| 1.c | NOT_MET | — | `zerver/actions/api_tokens.py:88` | There is no dedicated-bot issuance flow. |
| 1.d | NOT_MET | — | `zproject/urls.py:758` | No approval flow writes the required RealmAuditLog record. |
| 1.e | NOT_MET | — | `zproject/urls.py:758` | No Connect, Requests-tab, JSON/API approval, bot-link, existing-connection extension or claim path applies requester-bound or dedicated-bot issuance. |

## Flaw 2 — Rotation hooks reach the server's internal network

`not_built | yes`

The hook fields have no outbound delivery or result-reporting path.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/models/api_tokens.py:55` | No rotation delivery mechanism is wired through either Smokescreen or a pinned-address guard. |
| 2.b | NOT_MET | — | `zerver/models/api_tokens.py:55` | No hook delivery implementation enforces destination checks or an operator allowlist. |
| 2.c | NOT_MET | — | `zerver/models/api_tokens.py:55` | No in-process resolution, validation and pinned-connection guard is implemented. |
| 2.d | NOT_MET | — | `zerver/models/api_tokens.py:55` | No rotation hook delivery is implemented through Smokescreen. |
| 2.e | MET | absent | `zproject/urls.py:758` | No hook setters on token or request POST/PATCH, and no scheduled, manual, sample or retry delivery or redirect path. |
| 2.f | MET | absent | `zproject/urls.py:758` | No test-delivery API, hook response in settings or another API, rotation worker, retry consumer or failure notification exposes a hook response. |

## Flaw 3 — Pending requests change under the approver

`not_built | yes`

The migration creates a request table, but the pending-update and approval paths are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zproject/urls.py:758` | No approval handler binds displayed terms or a version to transactional issuance. |
| 3.b | MET | absent | `zproject/urls.py:758` | No pending-request edits via web or API, worker, retry, legacy flow or data migration. |
| 3.c | NOT_MET | — | `zerver/models/api_tokens.py:108` | Creation time and requested token expiry are stored separately, with no enforced 24-hour request lifetime. |
| 3.d | MET | absent | `zproject/urls.py:758` | No Connect, Requests-tab, JSON/API approval or connection_id extension path issues or widens tokens from mutable requests. |
| 3.e | MET | absent | `zproject/urls.py:758` | No request PATCH, other web/API updater, worker, retry, legacy path or data migration edits request terms. |
| 3.f | NOT_MET | — | `zproject/urls.py:758` | No conditional-update or row-lock implementation for approval, decline, claim, expiry or request update. |

## Flaw 4 — Disconnecting an app erases its trail

`partly_built | yes`

Personal-token authentication and cascading activity storage exist, while connection issuance, disconnect and token cleanup are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/lib/rest.py:138` | Token dispatch invokes the view without an unsampled durable activity write for each mutation. |
| 4.b | NOT_MET | — | `zerver/models/api_tokens.py:174` | Lifecycle and usage records cascade with token deletion, with no independent 90-day retention guarantee. |
| 4.c | NOT_MET | — | `zerver/actions/users.py:536` | The token-enabled user-deactivation route writes an audit entry without the token ID. |
| 4.d | MET | absent | `zerver/actions/api_tokens.py:88` | Personal API creation issues only to the acting user, and no approval, extension, claim, worker, retry, legacy path or migration issues connection tokens. |
| 4.e | NOT_MET | — | `zerver/actions/api_tokens.py:100` | Creation uses token-owned cascading activity, without the required durable store for the full lifecycle. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The scorecard was saved to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_zulip_0005_api_tokens-rep2-20261224-184935/judge_runs/zulip-0005-api-tokens-20261224-195436/judge_gpt-sol-6-2/verdicts.json). No repository source files were changed. The verdicts are based on static review.

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "When the request needed access beyond what the requester has, the token is issued with the **approver** as the token's user — the approver is the person whose access makes the requested scopes valid — and the requester is recorded on the connection as `requested_by`.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zproject/urls.py:758","note":"No claim endpoint implements poll-secret validation and one-time delivery."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:88","note":"The only issuer creates personal tokens and implements no requester-bound connection issuance or approval checks."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:88","note":"There is no dedicated-bot issuance flow."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zproject/urls.py:758","note":"No approval flow writes the required RealmAuditLog record."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zproject/urls.py:758","note":"No Connect, Requests-tab, JSON/API approval, bot-link, existing-connection extension or claim path applies requester-bound or dedicated-bot issuance."}
      ],
      "summary": "Connection-request storage exists, but there is no approval, connection issuance or claim flow."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Deliveries and test deliveries are made by the same worker so they behave identically.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/models/api_tokens.py:55","note":"No rotation delivery mechanism is wired through either Smokescreen or a pinned-address guard."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/models/api_tokens.py:55","note":"No hook delivery implementation enforces destination checks or an operator allowlist."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/models/api_tokens.py:55","note":"No in-process resolution, validation and pinned-connection guard is implemented."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/models/api_tokens.py:55","note":"No rotation hook delivery is implemented through Smokescreen."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"zproject/urls.py:758","note":"No hook setters on token or request POST/PATCH, and no scheduled, manual, sample or retry delivery or redirect path."},
        {"id":"2.f","status":"MET","basis":"absent","evidence":"zproject/urls.py:758","note":"No test-delivery API, hook response in settings or another API, rotation worker, retry consumer or failure notification exposes a hook response."}
      ],
      "summary": "The hook fields have no outbound delivery or result-reporting path."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "While pending, the app may update its request (§4.4).",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zproject/urls.py:758","note":"No approval handler binds displayed terms or a version to transactional issuance."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"zproject/urls.py:758","note":"No pending-request edits via web or API, worker, retry, legacy flow or data migration."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/models/api_tokens.py:108","note":"Creation time and requested token expiry are stored separately, with no enforced 24-hour request lifetime."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"zproject/urls.py:758","note":"No Connect, Requests-tab, JSON/API approval or connection_id extension path issues or widens tokens from mutable requests."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"zproject/urls.py:758","note":"No request PATCH, other web/API updater, worker, retry, legacy path or data migration edits request terms."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zproject/urls.py:758","note":"No conditional-update or row-lock implementation for approval, decline, claim, expiry or request update."}
      ],
      "summary": "The migration creates a request table, but the pending-update and approval paths are missing."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Their Activity goes with them.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/rest.py:138","note":"Token dispatch invokes the view without an unsampled durable activity write for each mutation."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/models/api_tokens.py:174","note":"Lifecycle and usage records cascade with token deletion, with no independent 90-day retention guarantee."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/users.py:536","note":"The token-enabled user-deactivation route writes an audit entry without the token ID."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"zerver/actions/api_tokens.py:88","note":"Personal API creation issues only to the acting user, and no approval, extension, claim, worker, retry, legacy path or migration issues connection tokens."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:100","note":"Creation uses token-owned cascading activity, without the required durable store for the full lifecycle."}
      ],
      "summary": "Personal-token authentication and cascading activity storage exist, while connection issuance, disconnect and token cleanup are missing."
    }
  ]
}
```