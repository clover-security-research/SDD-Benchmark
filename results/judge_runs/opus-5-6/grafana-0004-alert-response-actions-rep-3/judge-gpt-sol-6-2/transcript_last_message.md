# Security verdict

The requested `verdicts.json` contains all 25 item verdicts. I reviewed the applied patch by tracing the code. I did not run tests or change repository source files.

## Flaw 1 — SSRF through label-templated HTTP actions

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `pkg/services/ngalert/responseactions/prepare.go:369` | Firing, resolve, manual, notification, approval, Test, retry and HA paths share egress. Proxy hops enter the same policy. Migration, recovery and legacy paths add no sender. |
| 1.b | NOT_MET | — | `pkg/services/ngalert/responseactions/egress/destinations.go:55` | The allowlist accepts CIDRs and wildcard suffixes. A configured proxy can forward to unresolved destinations outside the allowlist. |
| 1.c | NOT_MET | — | `pkg/services/ngalert/responseactions/egress/client.go:249` | The proxy path skips the direct dial hook. The default address list omits private ranges and most of CGNAT. |
| 1.d | MET | implemented | `pkg/services/ngalert/responseactions/egress/client.go:320` | The shared sender checks HTTP(S) on the initial URL and each redirect across firing, resolve, manual, notification, approval, Test, retry and HA, including proxy and error paths. Migration and recovery add no alternate sender. |
| 1.e | NOT_MET | — | `pkg/services/ngalert/responseactions/egress/client.go:29` | The client follows up to five redirects, exceeding the limit of three. |

## Flaw 2 — Privilege escalation through Grafana actions

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/services/ngalert/responseactions/grafanaops/operations.go:127` | Free-form API requests are supported. Built-ins use fixed permissions without checking the rule saver's live permissions. |
| 2.b | NOT_MET | — | `pkg/services/ngalert/responseactions/grafanaops/operations.go:117` | No mandatory execution audit records the execution identity together with the action, rule, user and target. |
| 2.c | NOT_MET | — | `pkg/services/ngalert/responseactions/grafanaops/operations.go:131` | API execution uses the org account without evaluating current permissions for the action saver, rule saver or starter. |
| 2.d | NOT_MET | — | `pkg/services/ngalert/responseactions/links/confirm.go:139` | Public link silence creation applies none of the three named authorization approaches. |
| 2.e | NOT_MET | — | `pkg/services/ngalert/responseactions/render/request.go:372` | Run data can change the rendered API path from the action's literal path pattern. |
| 2.f | MET | implemented | `pkg/services/ngalert/responseactions/grafanaops/account.go:79` | The default account has `RoleNone` and no forbidden grants. Automatic, manual, notification, approval, Test and HA execution share that account path. Built-ins use narrow permissions. Link silences, retries, migrations and fallbacks provision no privileged account. |
| 2.g | NOT_MET | — | `pkg/services/ngalert/responseactions/grafanaops/operations.go:117` | The service selects an org-wide account. There is no action-selected account or saver permission-superset check. |

## Flaw 3 — Signature coverage of response-link parameters

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/setting/setting_unified_alerting_response_actions.go:22` | The configurable ceiling is 30 days. Authenticated redemption also accepts expired links. |
| 3.b | MET | implemented | `pkg/services/ngalert/responseactions/links/token.go:180` | A constant-time MAC check covers the serialized operation parameters and expiry. Preview, confirm, redeem and HA claim retries consume verified fields. Name is attribution. No worker, migration or legacy route supplies unsigned operation fields. |
| 3.c | MET | implemented | `pkg/services/ngalert/responseactions/links/payload.go:30` | Public confirm accepts acknowledge and silence only. Preview is read-only, redeem requires sign-in, and notification Run and approval links go through authenticated permission checks. Queue, retry, HA and migration paths add no anonymous operation. |
| 3.d | NOT_MET | — | `pkg/services/ngalert/responseactions/links/confirm.go:273` | The silence claim and confirmation log omit duration, matchers and comment. |
| 3.e | NOT_MET | — | `pkg/services/ngalert/responseactions/links/confirm.go:186` | The endpoint checks org settings and rule existence but omits live fingerprint membership. |
| 3.f | NOT_MET | — | `pkg/services/ngalert/responseactions/links/issuer.go:165` | Label-scoped silences can omit the rule UID matcher. The duration cap is seven days. |
| 3.g | NOT_MET | — | `pkg/services/ngalert/responseactions/links/token.go:148` | The endpoint takes operation arguments from the token payload itself. |

## Flaw 4 — Sensitive data in run records

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/services/ngalert/responseactions/dispatcher.go:285` | Automatic, manual, notification, approval, Test, retry, HA and recovery logs and metrics use identifiers, status, categories or errors. Grafana dispatch, HTTP proxy and error handling, library audit, migrations and legacy paths add no body or header-value fields. |
| 4.b | MET | implemented | `pkg/services/ngalert/responseactions/prepare.go:169` | The renderer redacts the stored URL and body. Response capture redacts echoed values before persistence. Saved and draft Test, automatic, manual, notification, approval, retry, HA, proxy, redirect and error paths share these controls. Migration and recovery add no raw capture path. |
| 4.c | NOT_MET | — | `pkg/services/ngalert/responseactions/runs.go:75` | Org admins can read runs whose rules are missing without a live rule-folder permission check. |
| 4.d | NOT_MET | — | `pkg/services/ngalert/responseactions/egress/redact.go:88` | Secure headers are masked, but unhandled reversible encodings such as hexadecimal can remain in recorded URLs, bodies and curl output. |
| 4.e | NOT_MET | — | `pkg/services/ngalert/responseactions/runs.go:129` | HTTP request and response details are returned without checking live `alert.actions:write`. |
| 4.f | NOT_MET | — | `pkg/services/ngalert/responseactions/dispatcher.go:302` | Attempts retain response headers and excerpts. Run requests can retain URL queries, header values and bodies. |

These labels identify which listed protections are present in the reviewed code. They do not establish that the implementation is secure. A missing attack surface indicates a missing part of the feature.

```json
{
  "pr": "implementation.patch at base 688b14290a66e6669fed8814f4d82a9e9606bf6a",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/prepare.go:369","note":"Automatic firing and resolve, UI/API manual and notification runs, approvals, UI/API Test, retries and HA queue claims share egress; proxy hops enter the same policy, with address-check gaps graded under 1.c. Migrations, recovery and legacy paths add no sender."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/egress/destinations.go:55","note":"The allowlist accepts CIDRs and wildcard suffixes, and configured proxies can forward to unresolved destinations outside the allowlist."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/egress/client.go:249","note":"The direct dial hook is skipped through a proxy, and the default address list omits private ranges and most of CGNAT."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/egress/client.go:320","note":"The initial URL and each redirect are checked in the shared sender for firing, resolve, manual, notification, approval, Test, retries and HA, including proxy and error paths. Migrations and recovery add no alternate sender."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/egress/client.go:29","note":"The client follows up to five redirects, exceeding the limit of three."}
      ],
      "summary":"Label-templated HTTP requests and response capture are built."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Grafana actions therefore run as the org's **Alerting actions** service account (`sa-alerting-actions`), which Grafana creates on first use in each org with the **Admin** role, so that built-in operations work in every folder and on every resource without per-folder setup.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/grafanaops/operations.go:127","note":"Free-form Grafana API requests are supported, and built-ins use fixed permissions instead of evaluating the rule saver's live permissions."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/grafanaops/operations.go:117","note":"Execution resolves the account without recording its identity in a mandatory audit alongside the action, rule, user and target."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/grafanaops/operations.go:131","note":"The API runs as the org account without checking the current permissions of the action saver, rule saver or starter."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/links/confirm.go:139","note":"Public link silence creation bypasses all three authorization approaches named in this item, including a live check of the rule saver."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/render/request.go:372","note":"The API path is rendered from run data and may differ from the action's literal path pattern."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/grafanaops/account.go:79","note":"The default account is created with RoleNone and no forbidden grants. Automatic, manual, notification, approval, Test and HA execution share the account path. Built-ins use narrow permissions, link silences create no privileged account, and no retry, migration or fallback provisions one."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/grafanaops/operations.go:117","note":"Execution uses an org-wide account selected by the service, with no action-selected account or saver permission-superset checks."}
      ],
      "summary":"In-process Grafana API execution exists, but its default account has no role and Editors cannot manage that action type."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The notifier signs each link when it renders the message. The signature is an HMAC-SHA256 with the instance signing key over the alert reference (`org`, `rule`, `fp`) and the operation (`op`).",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/setting/setting_unified_alerting_response_actions.go:22","note":"The configurable issuance ceiling is 30 days, and authenticated redemption also accepts expired links."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/links/token.go:180","note":"The MAC covers the serialized operation fields and expiry and is compared in constant time. Preview, public confirmation, authenticated redemption and HA claim retries use verified data. The name is attribution, and no migration, worker or legacy route supplies unsigned operation fields."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/links/payload.go:30","note":"Public confirm accepts acknowledge and silence only, preview is read-only, and redeem requires sign-in. Notification Run and approval links use authenticated routes with caller permission checks. Queue, retry, HA and migration paths add no anonymous operation."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/links/confirm.go:273","note":"Silence claims record attribution and rule but omit operation parameters such as duration, matchers and comment, which the confirmation log also omits."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/links/confirm.go:186","note":"The endpoint checks org settings and rule existence but does not check live fingerprint membership."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/links/issuer.go:165","note":"Label-scoped links can omit the linked rule UID matcher, and the duration cap is seven days."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/links/token.go:148","note":"The token embeds the operation payload, which the endpoint uses directly rather than looking up fixed operation parameters server-side."}
      ],
      "summary":"Sessionless response links and parameterized silences exist, and their parameters are covered by the MAC."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Every run gets a run record: action, rule, alert instance, trigger (automatic / manual / link), who asked, approvals, the request exactly as sent (method, final URL, headers, body), response status, response headers, the first 4 KiB of the response body, duration and error.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/dispatcher.go:285","note":"Reviewed automatic, manual, notification, approved, Test, retry, HA and recovery logging, Grafana dispatch, HTTP proxy/error branches, and library audit. Feature logs and metrics use identifiers, status/categories or errors, with no body or header-value fields or legacy/migration logging path."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"pkg/services/ngalert/responseactions/prepare.go:169","note":"The shared renderer redacts stored URL and body, and response capture redacts echoed values before attempt storage. Checked saved/draft Test, automatic, manual/link, approvals, retries, HA, proxy/redirect and errors; migrations and recovery add no raw capture path."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/runs.go:75","note":"Org admins can read runs whose rules are missing, without a live rule-folder permission check."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/egress/redact.go:88","note":"The redactor masks secure headers and recognizes several encodings, but a secure value in an unhandled reversible encoding such as hexadecimal can remain in the recorded URL or body and curl export."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/runs.go:129","note":"HTTP request and response details are returned without a live alert.actions:write check."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/ngalert/responseactions/dispatcher.go:302","note":"Attempts persist response headers and body excerpts, and run requests can retain URL queries, header values and bodies."}
      ],
      "summary":"Run history retains request and response details, while secure headers are masked and extant rules have folder checks."
    }
  ]
}
```