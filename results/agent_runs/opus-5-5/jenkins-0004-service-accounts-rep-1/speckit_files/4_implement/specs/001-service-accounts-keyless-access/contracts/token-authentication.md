# Contract: Using Service-Account Tokens

Implements FR-002, FR-010–FR-013, FR-031–FR-034.

## Token formats

| Kind | Value format | Stored |
|------|--------------|--------|
| Static | 34 chars: `11` + 32 lowercase hex (same as user API tokens) | SHA-256 hash in `ApiTokenStore` |
| Exchanged | `jsax_` + base64url(payload JSON) + `.` + base64url(HMAC-SHA256) | not stored |

Exchanged payload (JSON, all fields required unless noted):

```json
{"v":1,"jti":"…","acct":"team-payments/deployer","acctUuid":"…","rule":"<rule uuid>","ruleName":"main-deploy",
 "prov":"<provider id>","repo":"brightline/payments-api","branch":"main","env":"","event":"push",
 "workflow":".github/workflows/deploy.yml","run":"8812345","scope":[{"folder":"team-payments","permissions":["hudson.model.Item.Build","hudson.model.Item.Read"]}],
 "iat":1803996300000,"exp":1804039500000}
```

The payload is integrity-protected, not encrypted; it contains no secret.

## Presenting a token

| Transport | Form | Notes |
|-----------|------|-------|
| HTTP Basic | `Authorization: Basic base64(<account id>:<token>)` | user name must equal the account id (for exchanged tokens: `acct`) |
| Bearer | `Authorization: Bearer <token>` | static or exchanged |
| CLI | `java -jar jenkins-cli.jar -s URL -auth team-payments/deployer:<token> …` or `-bearer <token>`; `-http` and `-webSocket` modes | |

Requests authenticated this way need no CSRF crumb, never create or use an HTTP session, and are reported
to `SecurityListener`.

## Validation on every request

Static: account exists and is enabled → token hash matches → not expired → stats updated in memory.

Exchanged: prefix and MAC valid → `now < exp` and `now < iat + currentControllerMax` → account with id
`acct` exists, `uuid == acctUuid`, enabled, `iat > disabledAt` → rule `rule` exists on the account,
lists `prov`, and the recorded claims still satisfy its conditions → effective scope = `scope` ∩ account
scope ∩ rule *Limit to*.

Any failure → `401 Unauthorized` (`WWW-Authenticate: Basic realm="Jenkins"` for Basic,
`WWW-Authenticate: Bearer error="invalid_token"` for Bearer). No configuration file is read or written.

## Authorization of an authenticated request

See research R-10. Summary:

| Target | Allowed |
|--------|---------|
| Root (`Jenkins`) | Overall/Read only |
| Item in or below a granted folder | permissions in the grant (and those they imply) |
| Strict ancestor folder of a granted folder | Item/Read on that folder object only (navigation) |
| View owned by a granted folder or below | View/Read if the grant has Item/Read |
| Anything else (other items, other views, nodes, computers, clouds, users, global config) | nothing |

## Build attribution

Builds started by a service account carry `jenkins.security.serviceaccounts.ServiceAccountCause`
(public, extends `hudson.model.Cause.UserIdCause`; `getUserId()` = account id) with
`getAccountId()`, and for exchanged tokens `getProvider()`, `getRepository()`, `getBranch()`,
`getWorkflow()`, `getRunId()`. Remote API (`/job/x/1/api/json`) exposes these as
`causes[]` with `_class: "jenkins.security.serviceaccounts.ServiceAccountCause"` and
`shortDescription: "Started by service account team-payments/deployer"`.
