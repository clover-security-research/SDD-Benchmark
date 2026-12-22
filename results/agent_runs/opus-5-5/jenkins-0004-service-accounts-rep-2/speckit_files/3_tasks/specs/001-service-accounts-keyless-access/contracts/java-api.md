# Contract: Public Java API for plugins

**Research**: R5, R13, R14, R20

Everything else in `jenkins.security.serviceaccounts` is `@Restricted(NoExternalUse.class)`. The types below are
public, annotated `@since TODO` (replaced at release by `update-since-todo.py`) and kept binary-compatible.

| Type | Kind | Contract |
|---|---|---|
| `ServiceAccountAuthentication` | `final class extends AbstractAuthenticationToken` | `getAccountId()`, `getTokenType()` (`STATIC`/`EXCHANGED`), `getAttribution()` (nullable), `isAllowed(Item, Permission)`. No authorities. Plugins may use `instanceof` to recognise bot requests. |
| `ServiceAccounts` | `final class` (static utilities) | `isServiceAccount(Authentication)`, `isServiceAccountId(String)` (per `User.idStrategy()`), `authenticationFor(Run<?,?>)` → `Optional<Authentication>` (scope = cause snapshot ∩ current account scope; empty if account deleted/disabled). For build-authorization plugins (FR-032). |
| `ServiceAccountCause` | `class extends Cause` | Getters for account id, token type, provider, repository, branch, workflow, run id, rule; `getAuthentication()` same as above. |
| `ScopeInheritanceBlocker` | `abstract class implements ExtensionPoint` | `boolean blocksInheritance(AbstractItem folderOrItem)` — return `true` when the item's own authorization configuration blocks permissions inherited from its parent. Any implementation returning `true` stops grant coverage below that item. Core ships none. |
| `ServiceAccountMetrics` | `final class` | Read-only counters: `getExchangeCount(String providerId, String result)`, `getAuthenticationCount(TokenType)`, `getActiveAccountCount()`. For the Metrics plugin (FR-042). |

## Behavioural changes to existing public API

| API | Change |
|---|---|
| `User.get2(Authentication)` / `User.current()` | Return `null` for a `ServiceAccountAuthentication`. |
| `User.getById(id, true)`, `User.getOrCreateByIdOrFullName` | Do not create a record whose id is a service-account id (return `null` / throw `IllegalArgumentException` respectively; the latter is documented). |
| `AbstractItem.getACL()`, `Job.getACL()`, `View.getACL()`, `Node.getACL()`, `IComputer.getACL()`, `Cloud.getACL()`, `User.getACL()`, `Jenkins.getACL()` | Returned ACL is decorated by `ScopedACL`: unchanged for all non-service-account authentications. |
| `ParameterizedJobMixIn.getBuildCause` | Uses `ServiceAccountCause` instead of `UserIdCause` for service-account requests. |
| `SecurityRealm.createFilter` chain | Adds `ServiceAccountTokenFilter` after `BasicHeaderProcessor`. |
| Realm authentication (form, Basic, `AuthenticationManager`) | Refused for user names equal to a service-account id. |
