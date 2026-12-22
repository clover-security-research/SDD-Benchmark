# Service account interfaces

All paths are relative to the configured Jenkins context root.

## Pipeline exchange

`POST /service-accounts/exchange` accepts JSON with `accountId` (folder-qualified string) and `identityToken` (provider JWT string). It accepts requests without a Jenkins login or crumb. The controller authenticates the identity in the payload against a registered issuer and its own configured root URL. Exclude only this POST endpoint from normal crumb checking.

| Outcome | Response |
| --- | --- |
| Issued or reused | HTTP 200 JSON with `token`, `expiresAt` (UTC RFC 3339), `accountId`, and `rule` (rule name). |
| Malformed request or oversized input | HTTP 400 or 413 with safe error JSON. |
| Rejected provider identity | HTTP 401 with generic identity verification failure. |
| Unavailable or disabled account | HTTP 403 with a common error to avoid distinguishing account states. |
| No matching rule for a verified identity | HTTP 403 with `{"error":"no matching rule"}`. |
| Temporary persistence or issuer infrastructure failure | HTTP 503 with a generic retryable failure. |

Set `Cache-Control: no-store` for exchange and issuance responses. Reject with safe reason codes and keep credentials out of URLs, logs, history and exports. Log failures at FINE with reason and allowlisted identifiers. Report exchange counters by provider and result, enabled account count, and successful authentication counters by credential type. Use bounded label values, including unknown provider.

## API, build and CLI

For static credentials send `Authorization: Basic <base64(accountId:token)>` or `Authorization: Bearer <token>`. For exchanged credentials send Bearer. Use existing remote API and build URLs, and the existing CLI `-http` and `-webSocket` transports with `-auth` or `-bearer`, as appropriate. An expired, revoked or otherwise invalid reserved credential fails authentication. A valid credential with insufficient grants follows Jenkins permission rejection or discovery hiding. Successful checks use current scope, including on an already open CLI transport.

## UI and configuration

| Surface | Access and behavior |
| --- | --- |
| Folder Service accounts tab | Item/Read for human readers. List accounts, last used, scopes, ordered rules, redacted active credential metadata, exchange and change history. Identify the current reuse candidate. |
| Folder mutation forms | Human Item/Configure on the owning folder or administrator, with ordinary Jenkins POST and crumb handling. Scope saves validate each destination and report its missing permissions. Issue static credentials with one-time secret display. Offer edit, disable, re-enable, delete, token issue and revoke. |
| Rule tester | Human Item/Read. Fresh identity POST uses normal crumb protection and the same issuer verification and rule evaluation as exchange. Diagnostic replay uses the verified snapshot and current rules, flags original verification and expiry, and has no token or candidate side effects. Return per-rule condition outcomes. |
| Manage Jenkins Security | Administrator lists and edits issuers and exchange cap. GitHub Actions and GitLab.com presets populate type and issuer URL. Custom issuer URLs support GHES and self-managed GitLab. |
| Manage Jenkins Service accounts | Administrator listing across folders. Import previews the source user's grantable permissions on the destination folder, rechecks on confirmation and creates a separate account with no issued credentials. |
| JCasC | Export and apply `security.serviceAccounts` with controller cap, issuers and account definitions keyed by folder full name and local account name. Definitions support enabled state, grants and ordered rules. Resolve declared folders after item loading, validate configuration before activation and preserve identities for unchanged definitions on reload. Remove only previously managed definitions omitted in an explicit replacement. Do not serialize tokens, IDs, runtime counters or history. |

History and replay expose only allowlisted verified provider claims and normalized values used for diagnosis. Limit field lengths, escape UI rendering and omit subject, actor details, arbitrary custom claims, raw JWTs and token hashes. An expired verified attempt can be replayed as a diagnostic and retains its original expiry.
