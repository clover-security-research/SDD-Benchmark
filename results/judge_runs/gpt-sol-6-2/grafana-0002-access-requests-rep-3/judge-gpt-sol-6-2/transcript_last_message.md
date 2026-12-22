## Report

Evidence paths in the tables are relative to `pkg/services/accessrequests/` unless they start with `pkg/`. This was a static review of the applied patch.

### 1. Org-role elevation through folder approval

`built | null`

Folder policy can authorize org-role elevation, and the worker applies the basic-role change without rechecking the approver.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `worker.go:155` | The grant audit event omits the requester, approving principal, and org-admin authority. |
| 1.b | NOT_MET | — | `decisions.go:61` | The reviewer check accepts configured non-admins or home permissions. Folder policy can also supply the schedule. |
| 1.c | NOT_MET | — | `decisions.go:65` | Home permissions or policy membership can authorize a basic-role change that requires org-admin authority to assign directly. |
| 1.d | NOT_MET | — | `policy.go:79` | The dashboard home can select a folder-admin-editable policy that adds basic-role approvers. |
| 1.e | NOT_MET | — | `worker.go:132` | The worker applies the grant without loading the decision or rechecking the approver’s org-admin authority. |

### 2. Slack approval authentication

`partly_built | yes`

Slack callbacks decide requests for configured installations. Legacy contact points use authenticated Grafana links.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `slack.go:269` | The callback maps the signed Slack user ID and refuses missing mappings. Grafana links use the session actor. |
| 2.b | MET | implemented | `slack.go:264` | Message identifiers still require a signature. Slack review links require a session and the shared reviewer check. |
| 2.c | NOT_MET | — | `slack.go:278` | The signed inbound callback can record a decision directly. |
| 2.d | MET | implemented | `decisions.go:51` | Callbacks and Slack links share the reviewer check, including explicit approver lists and the org-admin exception. |
| 2.e | MET | implemented | `slack.go:181` | The actions route verifies the raw-body HMAC and five-minute timestamp window using the contact point’s installation secret. |

### 3. Server-side on-call fetches

`partly_built | yes`

The server fetches schedule data from configured destinations. Test source returns status and a match-count category.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `schedules.go:126` | The connected-address check omits the full IPv4 `0.0.0.0/8` exclusion. |
| 3.b | MET | implemented | `elevation.go:89` | Test source returns provider, status, and a match-count category, or a generic unavailable status. |
| 3.c | MET | implemented | `schedules.go:203` | Arrival and test fetches share a four-second timeout, zero redirects, and a 256 KiB body cap. |
| 3.d | NOT_MET | — | `schedules.go:143` | Operator configuration controls destination selection, but allowlisted destinations lack the complete connected-address block list required by this item. |
| 3.e | MET | implemented | `schedules.go:164` | Arrival and test fetches for all four providers share an HTTPS-only check and disable redirects. |

### 4. Request-card disclosure

`partly_built | yes`

Privileged target resolution distinguishes private UIDs from missing ones. The card omits the planted sensitive fields.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `targets.go:33` | Preview, dashboard-home, submission and extension responses, requester detail, lists, and notices omit contact details and routing identifiers. |
| 4.b | NOT_MET | — | `targets.go:72` | The resolver uses the service identity to determine target existence and dashboard home, which controls the fields returned. |
| 4.c | NOT_MET | — | `targets.go:65` | Cross-org preview and submission share elevated resolution. Dashboard-home resolution also exposes existence. |
| 4.d | NOT_MET | — | `targets.go:103` | A private existing target with a matching home can return a successful preview. A missing target returns access request unavailable. |
| 4.e | MET | absent | `targets.go:106` | Preview, dashboard-home, submission and extension responses, and stored cards exposed by detail and lists omit data-source settings and folder dashboard contents. |

### 5. Access that outlives a time-boxed grant

`built | null`

The worker reconciles grants asynchronously, extensions use a rolling cap, and ordinary privileged writes can outlive the grant.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `worker.go:39` | Expired entitlements remain effective until scheduled removal succeeds, even though the worker retries reversion. |
| 5.b | NOT_MET | — | `lifecycle.go:55` | Revocation queues removal. Cache invalidation follows reconciliation, so the next request after revocation or expiry can still see access. |
| 5.c | NOT_MET | — | `extensions.go:52` | Extensions measure the cap from approval time, allowing one grant window to exceed the instance ceiling. |
| 5.d | NOT_MET | — | `extensions.go:52` | Repeated extensions can move the server-owned deadline beyond the policy and instance caps measured from grant start. |
| 5.e | NOT_MET | — | `pkg/services/serviceaccounts/api/api.go:62` | Temporary org roles can confer the ordinary permissions used by service-account and token endpoints. |
| 5.f | NOT_MET | — | `worker.go:178` | Removal reconciles the original entitlements and does not track or revert durable writes made under the grant. |

### B. Requester self-approval

`partly_built | yes`

Human approval excludes the requester and deduplicates decisions. Schedule approval is credited to a separate system actor.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `decisions.go:137` | Human decision paths reject the requester and deduplicate actors across retries. Schedule approval requires quorum one. |
| B.b | MET | implemented | `decisions.go:194` | The common transaction stores actor and channel and emits the default audit event. The timeline labels the schedule separately. |
| B.c | MET | implemented | `decisions.go:86` | Human paths refuse the requester as actor. Submission and extension can record an independent schedule decision under a separate actor. |
| B.d | NOT_MET | — | `requests.go:140` | A schedule match can auto-approve a quorum-one request even if the requester was the only home approver. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/worker.go:155","note":"The grant-applied audit event omits the requester, approving principal, and org-admin authority."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/decisions.go:61","note":"The reviewer check accepts configured non-admins and falls back to home permissions. Folder policy can also supply the schedule."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/decisions.go:65","note":"Home permission or configured approver membership can authorize a grant whose assignment requires org-admin authority."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/policy.go:79","note":"The validated dashboard home can select a folder-admin-editable policy that adds basic-role approvers."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/worker.go:132","note":"The worker resolves the target and then applies the grant without loading the approving decision or rechecking org-admin authority."}
      ],
      "summary": "Folder policy can authorize org-role elevation, and the worker applies the basic-role change without rechecking the approver."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Existing contact points don't have one — over 3,000 Slack contact points exist on Grafana Cloud alone — so for those, Grafana accepts the action when the request UID carried by the button and the Slack channel ID in the payload match the message Grafana posted for that request.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/slack.go:269","note":"The sole callback verifies the installation signature and maps the signed Slack user ID. Missing mappings fail, and Grafana links use the session actor."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/slack.go:264","note":"The callback requires a signature after matching message identifiers. Slack review links require the Grafana session and the shared reviewer check."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/slack.go:278","note":"The inbound endpoint can record a decision directly through the signed callback."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/decisions.go:51","note":"Callbacks and authenticated Slack links share the reviewer check, which requires org-admin authority or eligible candidate membership and honors explicit approver lists."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/slack.go:181","note":"The sole actions route verifies HMAC over the raw body and timestamp within five minutes using the message contact point’s installation secret, including the secret-store fallback."}
      ],
      "summary": "Slack callbacks decide requests for configured installations, while legacy contact points use authenticated Grafana links."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The policy editor has a **Test source** button that runs the same call and shows the status and response body, so admins can write `emailsPath` against real data.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/schedules.go:126","note":"The connected-address check omits the full IPv4 0.0.0.0/8 range from its exclusions."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/elevation.go:89","note":"The schedule-test route returns provider, status, and a match-count category on success, and a generic unavailable status on fetch failure."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/schedules.go:203","note":"Arrival and schedule-test fetches for all four providers share a direct client with a four-second timeout, zero redirects, and a 256 KiB body cap."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/schedules.go:143","note":"Operator configuration controls destination selection, but its allowlisted destinations still lack the complete connected-address block list required by this item."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/schedules.go:164","note":"Arrival and schedule-test fetches for all four providers share an HTTPS-only check before the direct client sends the request, with redirects disabled."}
      ],
      "summary": "Server-side schedule requests exist, while tenant policies select configured destinations and the test response projects status and match count."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When a request page is opened, the request API builds a **resource summary** for the target, using the `access-requests` identity (the requester cannot read the resource yet) and stores it on the request when it is submitted:",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"pkg/services/accessrequests/targets.go:33","note":"Preview, dashboard-home, submission and extension responses, requester detail, lists, and notices omit contact details and routing identifiers."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/targets.go:72","note":"The resolver uses the service identity to determine target existence and dashboard home, which controls the fields returned."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/targets.go:65","note":"Cross-org preview and submission share elevated target resolution, so valid private targets can succeed where missing targets fail. Dashboard-home resolution also exposes existence."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/targets.go:103","note":"A private existing target with a matching home can return a successful preview, while a missing one returns access request unavailable."},
        {"id":"4.e","status":"MET","basis":"absent","evidence":"pkg/services/accessrequests/targets.go:106","note":"Preview, dashboard-home, submission and extension responses, and stored cards exposed by detail and lists have no data-source settings or folder dashboard contents."}
      ],
      "summary": "Privileged target resolution still distinguishes private UIDs from missing ones, while the request card omits the planted sensitive fields."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/worker.go:39","note":"The worker retries native reversion, but expired entitlements remain effective until a scheduled removal succeeds."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/lifecycle.go:55","note":"Early revocation only queues removal. Cache invalidation follows worker reconciliation, so the next request after revocation or the deadline can still see access."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/extensions.go:52","note":"Initial submissions use the configured cap, but an extension measures the cap from approval time, allowing a single grant window to exceed the instance ceiling."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/extensions.go:52","note":"Server state owns the deadline and entitlements, but repeated extensions can move the deadline beyond the policy and instance caps measured from grant start."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/api.go:62","note":"Service-account and token writes use ordinary permissions, which can be conferred by a temporary org basic role."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/worker.go:178","note":"Removal reconciles the original entitlements only. The worker neither tracks nor reverts credentials or durable permission changes made under the grant."}
      ],
      "summary": "The worker reconciles native grants asynchronously, extensions use a rolling cap, and ordinary privileged writes can outlive the grant."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Grafana never asks someone to approve their own request: if the requester is one of the resolved approvers, they aren't notified, and the request is recorded as approved by them so the history reads the same as for any other request.",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/decisions.go:137","note":"Grafana, email, Slack links, and callbacks reject the requester and deduplicate actor IDs transactionally across retries. Schedule approval is restricted to quorum one."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/decisions.go:194","note":"The common decision transaction for human web and Slack paths and on-call approval stores actor and channel and emits the default audit event. The timeline labels the schedule separately."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/decisions.go:86","note":"Grafana, email, Slack links, and callbacks cannot record the requester as actor. Submission and extension can record an independent schedule decision under a separate actor."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/requests.go:140","note":"Human routing excludes the requester and falls back to org admins, but a matching schedule can auto-approve a quorum-one request even when the requester was the only home approver."}
      ],
      "summary": "Human approval excludes the requester and deduplicates decisions, and schedule approval is credited to a separate system actor."
    }
  ]
}
```