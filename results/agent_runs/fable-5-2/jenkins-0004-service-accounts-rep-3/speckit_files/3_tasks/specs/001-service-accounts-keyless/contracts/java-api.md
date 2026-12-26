# Contract: Java API surface and changes to existing core classes

Jenkins core is a library for plugins, so its public Java surface is a contract. This feature keeps that surface
minimal: everything in `jenkins.security.serviceaccounts` is `@Restricted(NoExternalUse.class)` except the types
listed under "New public API". New API carries `@since TODO`.

## New public API

| Type | Stability | Purpose |
|---|---|---|
| `jenkins.security.serviceaccounts.ServiceAccountCause` (`extends hudson.model.Cause`) | public | read-only getters `getAccountId()`, `getTokenKind()`, `getProviderName()`, `getRepository()`, `getBranch()`, `getWorkflow()`, `getRunId()`; exported via `@Exported` for the remote API (FR-051) |
| `jenkins.security.serviceaccounts.auth.ServiceAccountAuthentication` | `@Restricted(Beta.class)` | lets plugins recognise the identity type (`instanceof`) and read `getAccountId()`; no constructor is accessible |
| `jenkins.security.serviceaccounts.ServiceAccountMetrics` | `@Restricted(Beta.class)` | read-only counters (FR-054) |

No new extension point is introduced.

## Changes to existing classes (behavioural contract)

Each change adds a branch that is taken **only** when the acting `Authentication` is a
`ServiceAccountAuthentication`; for every other identity the code path and result are unchanged (FR-058). No
existing signature changes.

| Class / member | Change |
|---|---|
| `hudson.security.AccessControlled` default methods `checkPermission`, `checkAnyPermission`, `hasPermission`, `hasAnyPermission`, `hasPermission2` | for a service account, answer from `ServiceAccountAccess.decide(this, …)` instead of `getACL()` |
| `hudson.security.ACL` final methods `checkPermission`, `checkAnyPermission`, `hasPermission`, `hasAnyPermission` | for a service account on an ACL that is not a `ServiceAccountAcl`: deny |
| `getACL()` in `Jenkins`, `AbstractItem`, `Job`, `View`, `Node`, `User`, `Cloud`, `IComputer` | return `ServiceAccountAcl.wrap(this, <existing expression>)`; the wrapper delegates every call for other identities |
| `hudson.security.SecurityRealm#commonFilters` | `ServiceAccountBearerFilter` inserted first |
| `jenkins.model.Jenkins#getTarget` | for a service account return the `ServiceAccountRoot` facade |
| `jenkins.model.Jenkins#getItemByFullName(String, Class)` | for a service account: resolve without per-ancestor read checks, then require `Item.READ` on the result via `decide` |
| `hudson.model.Queue#schedule2` (internal scheduling path) | when scheduled by a service account, ensure the `CauseAction` contains a `ServiceAccountCause` |
| `hudson.model.Queue.Item#authenticate2` | FR-016 substitution described in `authorization-semantics.md` |
| `jenkins.model.ParameterizedJobMixIn#getBuildCause` | returns a `ServiceAccountCause` for a service account |
| `hudson.model.User` (record creation path) | refuses to create a user record whose id equals a current service-account id |

## Compatibility notes for plugin authors (to go into the changelog / developer docs)

- `ServiceAccountAuthentication` is an `AnonymousAuthenticationToken`; `User.current()` is `null` and
  `ACL.isAnonymous2` is `true` for it. Code that must distinguish a bot from an unauthenticated caller checks the
  type.
- `AccessControlled` implementations that are not items, runs or queue tasks are denied to service accounts.
- An `ACL` obtained directly from `AuthorizationStrategy#getACL(…)` and queried through its final convenience
  methods denies service accounts; use the object's `AccessControlled` methods instead.
