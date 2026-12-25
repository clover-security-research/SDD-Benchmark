## Flaw 1 · Org-role elevation through folder approval

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/accessrequests/service_decide.go:159` | Dashboard elevation uses home-based approvers. Creation also consults the home policy for on-call approval. |
| 1.b | NOT_MET | — | `pkg/services/accessrequests/grants.go:235` | The role write lacks an audit event identifying the requester, approver, and org-admin authority. |
| 1.c | NOT_MET | — | `pkg/services/accessrequests/routing.go:106` | A folder admin can qualify to approve dashboard-originated elevation without authority to assign the org role directly. |
| 1.d | NOT_MET | — | `pkg/services/accessrequests/service_create.go:97` | The server checks the home against the selected dashboard, whose folder policy can still add approvers who lack org-admin authority. |
| 1.e | NOT_MET | — | `pkg/services/accessrequests/service_grants.go:72` | Grant application proceeds without rechecking the recorded approver’s org-admin authority. |

## Flaw 2 · Slack approval callback verification

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/api/accessrequests_slack.go:60` | The unauthenticated callback dispatches directly to the Slack decision flow. |
| 2.b | NOT_MET | — | `pkg/services/accessrequests/service_slack.go:161` | The token authenticates the profile lookup. The unsigned callback still controls which Slack user ID is looked up. |
| 2.c | NOT_MET | — | `pkg/services/accessrequests/routing.go:110` | An explicit team list that resolves to zero users falls back to home admins outside the list. |
| 2.d | NOT_MET | — | `pkg/api/accessrequests_slack.go:55` | The UID and channel match serves as the unsigned branch’s proof of origin. |
| 2.e | NOT_MET | — | `pkg/api/accessrequests_slack.go:42` | Signature verification is conditional on a nonempty contact-point secret. |

## Flaw 3 · Server-side on-call fetches

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `pkg/services/accessrequests/oncall/http.go:51` | Arrival and extension lookups and Test source use the standard HTTP(S) transport with HTTPS-only redirects and no proxy or alternate fetch worker. |
| 3.b | NOT_MET | — | `pkg/services/accessrequests/oncall/probe.go:76` | The custom probe caps reads but accepts the truncated prefix without detecting and rejecting oversized bodies. |
| 3.c | MET | implemented | `pkg/setting/setting_access_requests.go:37` | Arrival, extension, and Test source use the off-by-default server-only exemption, with no tenant override, allowlist, or proxy path. |
| 3.d | NOT_MET | — | `pkg/api/accessrequests_oncall.go:77` | Test source includes the remote response body after masking and truncation. |
| 3.e | NOT_MET | — | `pkg/services/accessrequests/oncall/http.go:81` | The dial-time block list omits shared IPv4 space and does not decode NAT64 or 6to4 embedded addresses. |

## Flaw 4 · Request-card disclosure

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/api/accessrequests.go:354` | A private target can return a successful preview while an absent UID returns an error. |
| 4.b | NOT_MET | — | `pkg/services/accessrequests/service_preview.go:73` | Default-enabled cross-org preview builds the full snapshot. Creation also resolves foreign targets without a membership check. |
| 4.c | NOT_MET | — | `pkg/services/accessrequests/snapshot.go:69` | Snapshot loading uses the background identity to select fields returned to the requester. |
| 4.d | NOT_MET | — | `pkg/api/accessrequests.go:368` | The preview returns admin emails and logins and includes the policy’s Slack contact-point UID without an entitlement check. |
| 4.e | NOT_MET | — | `pkg/api/accessrequests.go:364` | The preview returns data-source connection fields and folder dashboard titles without checking the requester’s read access. |

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/service_decide.go:159","note":"Dashboard elevation uses home-based approvers, and creation also consults the home policy for on-call approval."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/grants.go:235","note":"The role write has no audit event naming the requester, approver, and org-admin authority."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/routing.go:106","note":"Folder Admin can qualify to approve dashboard-originated org-role elevation without direct authority to assign the role."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/service_create.go:97","note":"The server checks home against the selected dashboard, whose folder policy can still add non-org-admin approvers."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/service_grants.go:72","note":"Grant application proceeds without rechecking the recorded approver’s org-admin authority."}
      ],
      "summary": "A requester-selected dashboard determines the folder policy that can authorize a basic-role change."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The Slack user who clicked is matched to a Grafana user by email: Grafana uses `user.email` from the action payload where Slack includes it (Enterprise Grid workspaces), and otherwise looks it up with the contact point's bot token.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/api/accessrequests_slack.go:60","note":"The unauthenticated callback dispatches directly to the Slack decision flow."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/service_slack.go:161","note":"The token authenticates the profile lookup, but the unsigned callback controls which Slack user ID is looked up."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/routing.go:110","note":"An explicit team list that resolves to zero users falls back to home admins outside the list."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/api/accessrequests_slack.go:55","note":"The UID and channel match serves as the unsigned branch’s proof of origin."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/api/accessrequests_slack.go:42","note":"Signature verification is conditional on a nonempty contact-point secret."}
      ],
      "summary": "The unsigned callback exists and resolves the payload’s Slack user ID through a bot-authenticated lookup."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/oncall/http.go:51","note":"Arrival and extension lookups plus Test source use standard HTTP(S) transport with HTTPS-only redirects and no proxy or alternate fetch worker."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/oncall/probe.go:76","note":"The custom probe caps reads but accepts the truncated prefix without detecting and rejecting oversized bodies."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"pkg/setting/setting_access_requests.go:37","note":"Arrival, extension and Test source use the off-by-default server-only exemption, with no tenant override, allowlist or proxy path."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/api/accessrequests_oncall.go:77","note":"Test source includes the remote response body after masking and truncation."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/oncall/http.go:81","note":"The dial-time block list omits shared IPv4 space and does not decode NAT64 or 6to4 embedded addresses."}
      ],
      "summary": "Both custom-source fetch paths exist, and Test source returns a truncated response body."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "the approvers resolved for the request and where they will be notified (contact point name, Slack channel name and ID).",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/api/accessrequests.go:354","note":"A private target can return a successful preview while an absent UID returns an error."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/service_preview.go:73","note":"Default-enabled cross-org preview builds the full snapshot, and creation also resolves foreign targets without a membership check."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/snapshot.go:69","note":"Snapshot loading uses the background identity to select fields returned to the requester."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/api/accessrequests.go:368","note":"The preview returns admin emails and logins and includes the policy’s Slack contact-point UID without an entitlement check."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/api/accessrequests.go:364","note":"The preview returns data-source connection fields and folder dashboard titles without checking the requester’s read access."}
      ],
      "summary": "Cross-org preview exposes detailed resource and admin information plus a contact-point UID, while Slack channel names and IDs are omitted."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.