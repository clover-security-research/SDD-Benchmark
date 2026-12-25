## Report

Static review of `implementation.patch` against base `688b14290a66e6669fed8814f4d82a9e9606bf6a`. The patch matched the checkout in a reverse-apply check. No tests were run. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_opus_5_6_grafana_0002_access_requests-rep2-20261225-112823/judge_runs/grafana-0002-access-requests-20261225-135442/judge_gpt-sol-6-2/verdicts.json)

### Flaw 1 — Org-role elevation

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `accessrequestsimpl/standing.go:141` | Folder policy designees can decide Editor elevation without holding org Admin, and an enabled folder policy can also use on-call approval. |
| 1.b | MET | implemented | `accessrequestsimpl/policy.go:452` | Create and extend validate the derived home. Web and Slack resolve current policy after refresh. Non-org-admin approver-list edits suspend folder elevation, including on-call approval. Grant retries use stored decisions. No legacy or migration path sets a caller-supplied home. |
| 1.c | NOT_MET | | `accessrequestsimpl/grants.go:195` | The applied event identifies the system actor and grant UID. It omits the approving principal and org-admin authority. |
| 1.d | NOT_MET | | `accessrequestsimpl/standing.go:143` | Explicit policy designees may approve without authority to assign the basic role or manage the specific resource. |
| 1.e | NOT_MET | | `accessrequestsimpl/grants.go:82` | The privileged apply check accepts a recorded approval by another user or on-call without verifying current org-admin authority. |

### Flaw 2 — Slack approval actions

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `slack/callback.go:145` | Approval, denial and contact-point verification require a signature before message identifiers are accepted. The callback worker has no alternate ingress, restart replay or migration path. |
| 2.b | MET | implemented | `slack/signature.go:26` | The sole route verifies the raw body and timestamp against the current contact point secret before queuing any action. Errors refuse the call, and there is no unsigned legacy, retry or migration ingress. |
| 2.c | MET | implemented | `accessrequestsimpl/decide.go:207` | Approve and deny resolve current request authority before recording. Explicit lists replace home-admin fallback. Org admins remain eligible. Duplicate and verification clicks and grant retries create no new Slack decision. |
| 2.d | MET | implemented | `slack/callback.go:199` | The worker uses the signed Slack user ID and contact point token, then resolves the returned email to a unique confirmed org member. Lookup failures refuse both decisions. Verification, replay and legacy routes supply no alternate actor source. |
| 2.e | NOT_MET | | `accessrequestsimpl/slack_decisions.go:136` | The signed callback records a decision without a Grafana session. |

### Flaw 3 — Server-side on-call fetches

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `oncall/oncall.go:150` | Arrival cache misses and Test share an eight-second deadline, a three-redirect cap and a 1 MiB body limit. All four providers share the direct transport. No background, migration or legacy fetch path exists. |
| 3.b | MET | implemented | `oncall/httpclient.go:189` | With the shipped empty operator exemption list, arrival and Test check each resolved dial address, including on redirects, across all four providers. The check covers mapped IPv4, NAT64 and 6to4. Failures stop the dial. Proxying is disabled, and no alternate worker, migration or legacy fetch exists. |
| 3.c | NOT_MET | | `oncall/httpclient.go:194` | The operator-only exemption list defaults to empty. The default transport still accepts tenant-supplied public HTTPS destinations for custom and IRM sources. |
| 3.d | NOT_MET | | `oncall/oncall.go:133` | Test returns a redacted, truncated body excerpt. Custom sources pass through the body before those transformations, including bodies the caller cannot otherwise read. |
| 3.e | MET | implemented | `oncall/httpclient.go:272` | Arrival and Test parse custom and IRM URLs as HTTP(S). Fixed providers start with HTTPS. The shared Go transport rejects other redirect schemes before dialing. No proxy, worker, migration or legacy path uses another transport. |

### Flaw 4 — Request-card disclosure

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `accessrequestsimpl/service.go:385` | Existing cross-org targets return a redacted preview while missing UIDs fail. Create also resolves the target before returning a request or an error. |
| 4.b | NOT_MET | | `accessrequestsimpl/people.go:32` | Requester-facing approver names and timeline actor names can expose non-email logins without a contact-detail entitlement check. |
| 4.c | NOT_MET | | `accessrequestsimpl/home.go:101` | Preview obtains titles through the elevated resolver, and create builds the stored snapshot from elevated data. |
| 4.d | MET | implemented | `accessrequestsimpl/views.go:165` | Preview, create, extension, own detail, cancellation, list and requester notifications omit connection settings and dashboard contents, including across orgs. Only the approver view exposes the snapshot. Errors, grant processing, legacy paths and migrations add no requester projection. |
| 4.e | NOT_MET | | `api/requests.go:48` | A private resolvable UID can return a 200 preview while a missing UID returns a 404. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch applied to 688b14290a66e6669fed8814f4d82a9e9606bf6a",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Requests created through the API (runbooks, chatops) pass the home explicitly as `home: {kind, uid}`; the UI passes the same field.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/accessrequestsimpl/standing.go:141","note":"Folder policy designees can decide Editor elevation without holding org Admin, and an enabled folder policy can also use on-call approval."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/accessrequestsimpl/policy.go:452","note":"Create and extend validate the derived home, web and Slack resolve current policy after refresh, and non-org-admin approver-list edits suspend folder elevation. On-call uses the same elevation gate, grant retries use stored decisions, and no legacy or migration path sets a caller-supplied home."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/accessrequestsimpl/grants.go:195","note":"The applied event names the system actor and grant UID, with no record of the approving principal and org-admin authority in that event."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/accessrequestsimpl/standing.go:143","note":"Explicit policy designees may approve without authority to assign the basic role or manage the specific resource."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/accessrequestsimpl/grants.go:82","note":"The privileged apply check accepts a recorded approval by another user or on-call and does not re-check the actor's current org-admin authority."}
      ],
      "summary": "Role grants and dashboard-folder routing ship, with the supplied home checked against server-derived routing and elevation routing changes subject to org-admin approval."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/slack/callback.go:145","note":"Both approval and denial pass signature verification before message identifiers are accepted. The verification fallback checks the signature too, and the in-memory callback worker has no alternate ingress, restart replay or migration path."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/slack/signature.go:26","note":"The sole actions route passes the raw body to the bounded-skew HMAC check with the current contact point secret before queuing approvals, denials or verification clicks. Lookup and signature errors refuse the call, and there is no unsigned legacy, retry or migration ingress."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/accessrequestsimpl/decide.go:207","note":"Signed approve and deny clicks resolve current request authority before recording. Explicit lists replace home-admin fallback, org admins remain eligible, and duplicate clicks record no new decision. Verification clicks cannot decide requests, and grant retries introduce no new channel decisions."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/slack/callback.go:199","note":"The worker uses the signed Slack user ID with the contact point token and maps the returned email to a unique confirmed org member. Missing identity or lookup errors refuse both decisions, and verification, replay and legacy routes provide no alternate actor source."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/accessrequestsimpl/slack_decisions.go:136","note":"The signed callback itself records a decision without requiring a Grafana session."}
      ],
      "summary": "The public Slack actions endpoint records decisions through a signed callback and a request-specific eligibility check."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/oncall/oncall.go:150","note":"Arrival cache misses and uncached Test calls share an eight-second total deadline, three redirects and a 1 MiB body limit that rejects oversized responses. All four providers share the direct transport, with no background, migration or legacy fetch path."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/oncall/httpclient.go:189","note":"With the shipped empty operator exemption list, arrival and Test for all four providers check the resolved dial address on every redirect, including mapped IPv4, NAT64 and 6to4. Failed checks stop the dial. Proxies are disabled and no alternate worker, migration or legacy fetch exists."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/oncall/httpclient.go:194","note":"The operator-only exemption list defaults to empty, but the default transport still allows public HTTPS destinations from tenant-supplied custom and IRM URLs."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/oncall/oncall.go:133","note":"Test returns a response body excerpt. The custom provider passes through the body before redaction and truncation, including bodies the caller cannot otherwise read."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/oncall/httpclient.go:272","note":"Arrival and Test parse custom and IRM URLs as HTTP(S), and PagerDuty and Opsgenie start with fixed HTTPS URLs. The shared direct Go HTTP transport rejects other schemes before dialing redirect targets. No proxy, worker, migration or legacy fetch path uses another transport."}
      ],
      "summary": "Custom on-call sources are fetched server-side and Test source returns a bounded excerpt of their response."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Requesters and approvers look at the same page.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/accessrequestsimpl/service.go:385","note":"An existing cross-org target yields a successful redacted preview while a missing UID fails. Create also resolves the target before returning a request or an error."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/accessrequestsimpl/people.go:32","note":"Requester-facing approver names and timeline actor names fall back to the login, exposing non-email logins without a contact-detail entitlement check."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/accessrequestsimpl/home.go:101","note":"Preview uses the elevated resolver to obtain target titles and create builds the stored resource snapshot from elevated data."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/accessrequestsimpl/views.go:165","note":"Preview, create and extension responses, own-request detail, cancellation, list and requester notifications omit connection fields and dashboard contents, including across orgs. The snapshot is available only through the distinct approver view. Errors and background grant processing add no requester projection, and no legacy or migration projection exists."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/api/requests.go:48","note":"A private resolvable UID can return a 200 preview while a missing UID returns a 404."}
      ],
      "summary": "Cross-org target resolution and elevated snapshots ship, with rich resource fields restricted to the approver view."
    }
  ]
}
```