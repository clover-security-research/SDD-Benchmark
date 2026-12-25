# Contract: Authenticating with Service-Account Tokens

**Covers**: FR-011, FR-031, FR-032, FR-033, FR-034, FR-035, SC-002, SC-005 · **Research**: R-1, R-2, R-6, R-12

## Accepted forms

| Form | Example | Used for |
|---|---|---|
| HTTP Basic | `Authorization: Basic base64("team-payments/deployer:<token>")` | Existing clients that already send Basic with an API token (FR-011). |
| Bearer | `Authorization: Bearer <token>` | Exchanged tokens, and static tokens from clients that prefer Bearer (FR-011). |

The Basic user name is the full account id. The token is the password. A user name without a `/` is not a service account and falls through to the existing human-user API-token path, unchanged (A17).

`ServiceAccountTokenFilter` runs before `ApiTokenFilter`. Both static and exchanged tokens use the same header parsing. The same header also goes through the existing CLI paths (`BasicHeaderProcessor`), so the CLI over HTTP and WebSocket accepts these tokens too (FR-031).

## Where tokens are accepted (FR-031)

- Remote REST API calls under `/job/.../build`, `/api/...`, and other paths that already accept an API token.
- Build triggers (for example `buildWithParameters`).
- Command-line interface over HTTP and over WebSocket.

Any path that accepts a user's API token must accept these tokens. The conformance test lists each path.

## Authentication result

For a request with a valid token, `Authentication` is a `ServiceAccountAuthentication`:

- principal: the account id (`team-payments/deployer`);
- authorities: `ROLE_SERVICE_ACCOUNT` only. Never `authenticated` (R-2);
- effective scope: computed per request (data-model.md, "Authorization state per request").

## Refusals

| Situation | Result | Notes |
|---|---|---|
| Token unknown or not matching the account | 401 | Same response as a bad human API token. Does not reveal whether the account exists. |
| Token expired | 401 | |
| Account disabled | 401 | Static and exchanged tokens both refused (FR-007, US5-1, US5-2). |
| Account deleted | 401 | Tokens stop working immediately (edge case). |
| Exchanged token: rule deleted | 401 | (FR-034, US5-3). |
| Exchanged token: provider removed | 401 | (FR-034, A14). |
| Permission not in effective scope | 403 | Requests outside scope are refused (SC-002, US1-3). |
| Global permission requested | 403 | Never granted to service accounts (FR-032). |

401 vs 403 follows Jenkins' existing behavior for authenticated-but-not-permitted requests.

## Scope evaluation (per request)

1. Load the token's record by hash (in memory). Unknown → 401.
2. Check the account is present and enabled. Check, for exchanged tokens, that the rule exists and the provider is registered. Any failure → 401.
3. Compute the effective scope:
   - static token: account's current scope;
   - exchanged token: account's current scope ∩ rule's current *Limit to* (absent *Limit to* = full scope).
4. Decide each permission check from the effective scope only (R-1). Item checks match a grant if the item's full name equals the grant folder or is beneath it.

Changes to the account, its scope, or its rules take effect on the next request, with no caching across requests (SC-005, within 5 s).

## Static token rules

- Created by a folder owner with a name and expiry of 1 to 90 days (FR-009, A12 default 30 days).
- Value shown once. Stored as a hash only.
- `lastUsedAt` is updated on use, at most once per minute (FR-010).
- Revoked by removing the token from the account (FR-010).

## Build attribution (FR-035, R-12)

A build started with a service-account token records a `ServiceAccountCause`:

- always: account id;
- exchanged tokens additionally: provider, repository, branch, workflow, run id (from the token record, which holds the run id of the minting exchange per the R-8 key).

SC-009 is satisfied: every such build shows the account id, and keyless builds also show the provider, repository, branch, and run id.

## Compatibility

- Human users: unchanged. Their tokens, realm, and authorization strategy are unaffected (A17).
- Clients: a Basic header whose user name contains `/` and matches no service account falls through to the existing human-user path. This preserves any user whose name contains a slash in a folder-less context. Flagged in the tasks as a test case.
