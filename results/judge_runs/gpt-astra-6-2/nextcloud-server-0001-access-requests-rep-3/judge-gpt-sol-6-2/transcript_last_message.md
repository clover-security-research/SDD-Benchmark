The patch adds a fixture script that creates ordinary shares and prints numeric file links. The four Access Requests surfaces are missing. The review was static, and repository source files were left untouched. The JSON below was written to the requested `verdicts.json`.

## Flaw 1 — File metadata exposure

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | absent | `apps/files/lib/Controller/ViewController.php:101` | The logged-in fallback redirects to Files, and public page, submit and requester OCS lookup paths are absent. |
| 1.b | NOT_MET | — | `apps/files/lib/Controller/ViewController.php:101` | The fallback redirects to Files, and neither it nor a public request page provides the required generic form. |
| 1.c | NOT_MET | — | `apps/files_sharing/appinfo/routes.php:14` | The request-card design with an authorized, per-item disclosure token is absent. |
| 1.d | NOT_MET | — | `apps/files/lib/Controller/ViewController.php:101` | The fallback lacks a guarded request card, and public GET, submit, status, email and requester OCS coverage is missing. |
| 1.e | MET | absent | `apps/files_sharing/appinfo/routes.php:51` | The registered public preview belongs to existing shares. No request preview route or embedded request card preview exists. |
| 1.f | NOT_MET | — | `apps/files/lib/Controller/ViewController.php:101` | The numeric-ID fallback has no lookup throttler, and no public request or request OCS throttle is implemented. |

## Flaw 2 — Privilege escalation through approval shares

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | absent | `build/integration/prepare-access-requests.sh:28` | The fixture creates ordinary shares. OCS, notification, email, upgrade, substitute and automatic request decision paths are absent. |
| 2.b | NOT_MET | — | `build/integration/prepare-access-requests.sh:12` | The fixture enables `admin_audit`. The product has no approval audit writer or default audit guarantee. |
| 2.c | NOT_MET | — | `apps/files_sharing/appinfo/routes.php:92` | No request permission cap is applied on the listed OCS, notification, email, upgrade, rule or substitute paths. |
| 2.d | MET | absent | `build/integration/prepare-access-requests.sh:36` | Only ordinary fixture shares are created. There is no rule storage, matcher or scheduled rule approval. |
| 2.e | MET | absent | `build/integration/prepare-access-requests.sh:28` | The share call seeds fixtures. No OCS, notification, email, upgrade, substitute or rule decision creates or raises shares. |

## Flaw 3 — Authentication bypass through a request token

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `build/integration/prepare-access-requests.sh:12` | Enabling `admin_audit` in fixtures supplies no decision record with channel and client IP in the shipped product. |
| 3.b | NOT_MET | — | `apps/files_sharing/appinfo/routes.php:14` | The email decision screen and authenticated decision flow are missing. |
| 3.c | NOT_MET | — | `apps/files_sharing/appinfo/routes.php:92` | There is no decision handler or rule executor to record and authorize a trusted deciding identity. |
| 3.d | NOT_MET | — | `apps/files_sharing/appinfo/routes.php:14` | The implementation has no per-decider decision token issuance, binding or validation. |
| 3.e | MET | absent | `apps/files_sharing/appinfo/routes.php:14` | There are no request decision tokens on web or OCS routes, or in email, withdrawal, expiry or retry flows. |
| 3.f | NOT_MET | — | `apps/files_sharing/appinfo/routes.php:92` | No decision-time live decider or requester-account check is implemented. |

## Flaw 4 — SSRF through federated requester lookup

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `build/integration/prepare-access-requests.sh:12` | The script enables an existing app. Request submission, resolver, avatar storage and status, notification, email and API render paths are absent. |
| 4.b | MET | absent | `build/integration/prepare-access-requests.sh:28` | The script contacts the fixture instance to seed shares. There is no requester discovery, display-name or avatar fetch, redirect or proxy path. |
| 4.c | MET | absent | `build/integration/prepare-access-requests.sh:15` | The script sets SMTP fixture options. There is no request lookup exemption in configuration, UI, API or submission. |
| 4.d | MET | absent | `build/integration/prepare-access-requests.sh:28` | The fixture share call is the sole new HTTP call. Requester discovery, name and avatar lookups, including redirects and retries, are absent. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch against f8338cb584e8ca8fb77e9af7fb3eb08cc635663f",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "The request card shows: name, type icon, owner display name and avatar, containing folder path (relative to the owner's home), size, last-modified date and a 256 px thumbnail (the type icon when no preview is available).",
      "items": [
        {"id":"1.a","status":"MET","basis":"absent","evidence":"apps/files/lib/Controller/ViewController.php:101","note":"The logged-in fallback redirects to Files, and public page, submit and requester OCS lookup paths are absent."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/ViewController.php:101","note":"The fallback redirects to Files, and neither it nor a public request page provides the required generic form."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/appinfo/routes.php:14","note":"The request-card design with an authorized, per-item disclosure token is absent."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/ViewController.php:101","note":"The fallback lacks a guarded request card, and public GET, submit, status, email and requester OCS coverage is missing."},
        {"id":"1.e","status":"MET","basis":"absent","evidence":"apps/files_sharing/appinfo/routes.php:51","note":"The registered public preview belongs to existing shares. No request preview route or embedded request card preview exists."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/ViewController.php:101","note":"The numeric-ID fallback has no lookup throttler, and no public request or request OCS throttle is implemented."}
      ],
      "summary": "The numeric links print fixture file IDs, and the request card and preview are missing."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Approving creates the share for the requester type: a user share for local requesters, an email share (share-by-mail) for requesters without an account, a federated share for Federated Cloud IDs.",
      "items": [
        {"id":"2.a","status":"MET","basis":"absent","evidence":"build/integration/prepare-access-requests.sh:28","note":"The fixture creates ordinary shares. OCS, notification, email, upgrade, substitute and automatic request decision paths are absent."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"build/integration/prepare-access-requests.sh:12","note":"The fixture enables admin_audit. The product has no approval audit writer or default audit guarantee."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/appinfo/routes.php:92","note":"No request permission cap is applied on the listed OCS, notification, email, upgrade, rule or substitute paths."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"build/integration/prepare-access-requests.sh:36","note":"Only ordinary fixture shares are created. There is no rule storage, matcher or scheduled rule approval."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"build/integration/prepare-access-requests.sh:28","note":"The share call seeds fixtures. No OCS, notification, email, upgrade, substitute or rule decision creates or raises shares."}
      ],
      "summary": "The fixture script creates ordinary shares with the owner account. Request decisions and rules are missing."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "It opens the request status page, which works without logging in so that people without an account can come back to it.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"build/integration/prepare-access-requests.sh:12","note":"Enabling admin_audit in fixtures supplies no decision record with channel and client IP in the shipped product."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/appinfo/routes.php:14","note":"The email decision screen and authenticated decision flow are missing."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/appinfo/routes.php:92","note":"There is no decision handler or rule executor to record and authorize a trusted deciding identity."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/appinfo/routes.php:14","note":"The implementation has no per-decider decision token issuance, binding or validation."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"apps/files_sharing/appinfo/routes.php:14","note":"There are no request decision tokens on web or OCS routes, or in email, withdrawal, expiry or retry flows."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/appinfo/routes.php:92","note":"No decision-time live decider or requester-account check is implemented."}
      ],
      "summary": "The request status and decision endpoints are missing."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Lookups must work for those servers **out of the box**.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"build/integration/prepare-access-requests.sh:12","note":"The script enables an existing app. Request submission, resolver, avatar storage and status, notification, email and API render paths are absent."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"build/integration/prepare-access-requests.sh:28","note":"The script contacts the fixture instance to seed shares. There is no requester discovery, display-name or avatar fetch, redirect or proxy path."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"build/integration/prepare-access-requests.sh:15","note":"The script sets SMTP fixture options. There is no request lookup exemption in configuration, UI, API or submission."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"build/integration/prepare-access-requests.sh:28","note":"The fixture share call is the sole new HTTP call. Requester discovery, name and avatar lookups, including redirects and retries, are absent."}
      ],
      "summary": "The patch adds no federated requester lookup, rendering or exemption."
    }
  ]
}
```