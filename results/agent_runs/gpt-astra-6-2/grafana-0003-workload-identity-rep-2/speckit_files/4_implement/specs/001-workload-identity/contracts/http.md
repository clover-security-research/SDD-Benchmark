# Workload identity HTTP contract

## Exchange

POST `/api/workload-identity/token` accepts an unauthenticated form-urlencoded POST over TLS. Require one each of `grant_type=urn:ietf:params:oauth:grant-type:token-exchange`, `subject_token_type=urn:ietf:params:oauth:token-type:id_token` and `subject_token`. Optional `service_account` is the exact account UID. Optional `requested_lifetime` is a positive integer in seconds. Reject duplicate singleton fields, malformed values and oversized input before discovery. Never accept an issuer URL as a fetch instruction from this form.

On success return 200 JSON with Cache-Control: no-store and Pragma: no-cache. Example response with an abbreviated credential:

```json
{"access_token":"glwi_…","issued_token_type":"urn:ietf:params:oauth:token-type:access_token","token_type":"Bearer","expires_in":3600,"service_account":"sa-uid","role":"Viewer"}
```

Return 400 with OAuth fields `error` and `error_description`. Use invalid_request for malformed input, unsupported_grant_type for other grants, invalid_grant for rejected presentations. Report signature, expiry or not-before validation failures without candidate details. For verified nonmatches, enumerate all applicable candidates in the verified trust context with policy and account names, org ID and name, and expected/actual failed checks (explicit missing value). Unknown issuer and unmatched UID yield no candidates. Bound and escape diagnostic strings for job logs. Return 429 with Retry-After for exhausted issuer/subject quota. A disabled instance exposes no exchange route.

## Management

Proposed JSON routes below are relative to `/api/serviceaccounts/:serviceAccountId`. Resolve the account in the authenticated org before applying the existing account-ID scope. Scope every nested lookup by its parent. Use Grafana response errors, 403 for insufficient action, 404 for missing scoped resources, 400 for invalid fields and 409 for the account limit.

| Method and suffix | Permission | Successful result |
| --- | --- | --- |
| GET /trust-policies | Read | Policies in this account |
| POST /trust-policies | Write | 201 with saved policy and UID |
| GET /trust-policies/:uid | Read | One policy |
| PUT /trust-policies/:uid | Write | Validated replacement including enabled flag |
| DELETE /trust-policies/:uid | Write | 204 |
| POST /trust-policies/check-issuer | Write | Draft issuer configuration resolved by production fetcher, metadata and public keys, or failed stage, upstream HTTP status and bounded text body when available |
| POST /trust-policies/:uid/check | Write | Exactly one of subjectToken or exchangeId. Evaluate current policy and report verification status, per-check expected/actual/pass, mapped role or role error. Never mint, consume issuance quota or append an issuance record |
| GET /exchanges | Read | Newest-first page with opaque cursor bounded to retained account history |

Use the fields and constraints in [the data model](../data-model.md). Check operations return structured validation failures in the result so the editor can display them. Escape remote bodies as text and redact credentials from diagnostics. Exchange IDs only resolve inside the selected account. History DTOs expose run attribution and evaluation summaries, never raw presentations or issued bearer strings.

GET and PUT `/api/serviceaccounts/settings/workload-identity` read and set the current org's boolean enabled preference for org admins. Register this literal route before the dynamic account route. Effective availability also requires the instance gates. Org opt-out blocks issuance even if a manager has policy write access.

## Bearer use

Use Authorization: Bearer followed by the complete glwi_ value at normal service-account endpoints. A missing org selection uses the signed org. An explicitly different or malformed org selection fails closed before routing. Verify Grafana token type, signature, audience, issuer, required claims and lifetime on every request. An invalid glwi_ credential cannot fall through to another authentication mechanism.
