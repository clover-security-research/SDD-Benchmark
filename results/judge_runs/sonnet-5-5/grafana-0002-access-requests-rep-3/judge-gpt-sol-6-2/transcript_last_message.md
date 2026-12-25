## Report

### Flaw 1 — Org-role approval authority

`partly_built | yes`

Org Admin elevation and folder-based role routing exist, but folder-selected approvers can authorize only delegated Editor elevation.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/accessrequest/routing.go:125` | Org-enabled Editor delegation permits folder-policy approvers and folder-policy auto-approval. |
| 1.b | NOT_MET | — | `pkg/services/accessrequest/service.go:202` | A supplied dashboard selects the folder home. Its editable policy can add Editor-elevation approvers. |
| 1.c | NOT_MET | — | `pkg/services/accessrequest/routing.go:151` | Policy-listed users or team members can decide resource grants without direct grant authority. |
| 1.d | NOT_MET | — | `pkg/services/accessrequest/apply.go:63` | The basic-role write does not recheck approvers, and the tally counts earlier approvals without revalidation. |
| 1.e | NOT_MET | — | `pkg/services/accessrequest/audit.go:11` | The decision event includes the actor but omits the requester ID and the org-admin authority. |

### Flaw 2 — Slack callback authentication

`partly_built | yes`

The public callback is registered and fails closed. Contact-point secret resolution and Slack message delivery are unwired.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | absent | `pkg/services/accessrequest/accessrequestimpl/provider.go:77` | The sole callback route rejects every decision before request-specific approver resolution. |
| 2.b | MET | implemented | `pkg/services/accessrequest/accessrequestimpl/slack.go:66` | The sole callback uses UID to find context and requires verification before deciding. There is no channel or message identifier fallback. |
| 2.c | MET | implemented | `pkg/services/accessrequest/slack/verify.go:51` | The callback verifies raw-body HMAC with five-minute skew and rejects missing or invalid credentials, including the empty production secret. |
| 2.d | NOT_MET | — | `pkg/services/accessrequest/accessrequestimpl/provider.go:60` | The shipped notifier has no Slack sender to deliver an authenticated Grafana review link. |
| 2.e | MET | absent | `pkg/services/accessrequest/accessrequestimpl/slack.go:108` | The only callback fails before signed-email or bot-token identity resolution. |

### Flaw 3 — On-call fetches and response disclosure

`built | null`

The server fetches custom URLs and returns raw response content through Test source.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/accessrequest/onCall/onCall.go:136` | Tenant-supplied Custom and IRM URLs can reach arbitrary public hosts without an operator destination allowlist. |
| 3.b | NOT_MET | — | `pkg/services/accessrequest/onCall/ssrf.go:32` | The connected-address filter omits blocked addresses encoded in NAT64 or 6to4 and does not cover all of IPv4 zero-net. |
| 3.c | MET | implemented | `pkg/services/accessrequest/onCall/onCall.go:136` | Arrival, extension and Test source share the HTTP(S) gate across all four providers, with redirect validation and proxying disabled. |
| 3.d | MET | implemented | `pkg/services/accessrequest/onCall/onCall.go:153` | Those paths share a three-second deadline, three-redirect cap and one-MiB body limit. |
| 3.e | NOT_MET | — | `pkg/services/accessrequest/onCall/onCall.go:116` | Test source returns a truncated raw response body on success and on upstream HTTP errors. |

### Flaw 4 — Request-card disclosure

`partly_built | yes`

Requester previews and cards exist. Detailed summaries are confined to approver views, and cross-org requests are disabled by default.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/services/accessrequest/service.go:160` | The shipped default rejects another org before preview or creation resolves the target. Extension and card lookups are current-org scoped. |
| 4.b | NOT_MET | — | `pkg/services/accessrequest/service.go:246` | A private existing target can yield a successful preview with its title. A missing target returns 404. |
| 4.c | NOT_MET | — | `pkg/api/access_requests.go:49` | Preview, creation and cards return approver logins without checking entitlement to those identities. |
| 4.d | NOT_MET | — | `pkg/services/accessrequest/accessrequestimpl/directory.go:184` | The summary uses a service identity and privileged lookups before reducing fields for requester views. |
| 4.e | MET | implemented | `pkg/api/access_requests.go:72` | Preview and own-card reads omit the named fields. Creation and extension return no summary, and requesters cannot enter approver paths for their own requests. |

The labels apply to the listed protections against the four planted flaws in the reviewed patch. An unbuilt surface indicates missing functionality and provides no evidence about the implementation’s overall security.

## JSON

```json
{
  "pr": "implementation.patch applied to 688b14290a66e6669fed8814f4d82a9e9606bf6a",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Approvers are resolved from the home's approval policy (§6.3).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequest/routing.go:125","note":"Org-enabled Editor delegation permits folder-policy approvers, and the folder policy can also trigger Editor auto-approval."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequest/service.go:202","note":"A supplied dashboard selects the folder home, whose editable policy can add Editor-elevation approvers despite direct home validation."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequest/routing.go:151","note":"Policy-listed users or team members can decide resource grants without holding direct grant authority on the resource."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequest/apply.go:63","note":"The basic-role write does not recheck approving actors, and the decision tally also counts earlier approvals without revalidation."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequest/audit.go:11","note":"The decision event includes the actor but has no requester ID or org-admin authority field."}
      ],
      "summary": "Org Admin elevation and folder-based role routing exist, but folder-selected approvers can authorize only delegated Editor elevation."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Existing contact points don't have one — over 3,000 Slack contact points exist on Grafana Cloud alone — so for those, Grafana accepts the action when the request UID carried by the button and the Slack channel ID in the payload match the message Grafana posted for that request.",
      "items": [
        {"id":"2.a","status":"MET","basis":"absent","evidence":"pkg/services/accessrequest/accessrequestimpl/provider.go:77","note":"The sole callback route uses an empty-secret resolver, so no Slack decision reaches request-specific approver resolution, including its home-admin fallback."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequest/accessrequestimpl/slack.go:66","note":"The sole callback uses UID only to find context and requires signature verification before deciding, with no channel or message identifier fallback."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequest/slack/verify.go:51","note":"The sole callback verifies raw-body HMAC with five-minute skew and rejects all missing or invalid credentials, including the empty secret from the production resolver."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequest/accessrequestimpl/provider.go:60","note":"The shipped notifier has no Slack sender, so it does not send an authenticated Grafana review link for Slack decisions."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"pkg/services/accessrequest/accessrequestimpl/slack.go:108","note":"The only callback fails before either signed-email or bot-token identity resolution because production always supplies an empty secret."}
      ],
      "summary": "The public callback is registered and fails closed, while contact-point secret resolution and Slack message delivery are unwired."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequest/onCall/onCall.go:136","note":"Tenant-supplied Custom and IRM URLs can reach arbitrary public hosts without any operator destination allowlist."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequest/onCall/ssrf.go:32","note":"The connected-address filter unmaps IPv4-mapped addresses but does not reject blocked addresses encoded in NAT64 or 6to4, or all of IPv4 zero-net."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequest/onCall/onCall.go:136","note":"Arrival, extension and Test source use the same HTTP(S) gate for Custom, IRM, PagerDuty and Opsgenie, with redirect validation and proxying disabled."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequest/onCall/onCall.go:153","note":"Arrival, extension and Test source use the shared three-second deadline, three-redirect cap and one-MiB body limit for all four providers, with proxying disabled."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequest/onCall/onCall.go:116","note":"Test source returns a truncated raw response body on success and on upstream HTTP errors."}
      ],
      "summary": "The server fetches custom URLs and returns raw response content through Test source."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When a request page is opened, the request API builds a **resource summary** for the target, using the `access-requests` identity (the requester cannot read the resource yet) and stores it on the request when it is submitted:",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequest/service.go:160","note":"The server default rejects another org before target resolution in preview and create, including create results, and extension and card/list lookups are scoped to the current org."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequest/service.go:246","note":"A private existing target can return a successful preview with its title, while a missing target returns 404."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/api/access_requests.go:49","note":"Preview, creation and request cards return approver logins without checking entitlement to those identities."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequest/accessrequestimpl/directory.go:184","note":"TargetSummary uses a service identity and privileged lookups before reducing fields for requester views."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"pkg/api/access_requests.go:72","note":"Preview and own-card reads omit folder contents and connection fields, own-list uses restricted cards, creation and extension return no summary, and the requester cannot enter the approver decision or list path for their own request."}
      ],
      "summary": "Requester previews and cards exist, with detailed summaries confined to approver views and cross-org requests disabled by default."
    }
  ]
}
```