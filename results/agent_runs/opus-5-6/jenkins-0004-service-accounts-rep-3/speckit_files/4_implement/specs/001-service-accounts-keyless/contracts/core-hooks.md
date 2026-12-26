# Contract: Changes to Existing Core Behaviour

For people and existing tokens, every change below must be invisible (FR-060). The new types are `@Restricted(NoExternalUse.class)`, except `ServiceAccountCause`, which is `Beta` so that plugins can read attribution.

| Existing code | Change | Must hold |
|---|---|---|
| `HudsonFilter` | Handle `jksa_` credentials before the realm's filter; reject people whose name is an account id after it | Other requests reach the realm's filter unmodified |
| `ApiCrumbExclusion` | Also accept the service-account request attribute | |
| `AbstractItem`, `Job`, `View`, `User`, `Node`, `IComputer`, `Cloud`, `Jenkins`: `getACL()` | Wrap in `ServiceAccountAcl` | For other authentications, both permission methods and both create-permission methods delegate unchanged |
| `SidACL`, `SparseACL`, `AuthorizationStrategy.Unsecured` | Deny service-account authentications | |
| `org.acegisecurity.Authentication.fromSpring` | Keep the original object through a round trip | |
| `User` | Resolve account ids and `<id>#<limit>` to a read-only view; no self-control for service accounts | Views are absent from `getAll()` and never written |
| `BasicApiTokenHelper`, `LastGrantedAuthoritiesProperty` | Ignore views | |
| `AuthenticationProcessingFilter2`, `BasicHeaderRealPasswordAuthenticator` | Fail login for a name that is an account id | |
| `Queue.schedule2` | Add `ServiceAccountCause` for service accounts, before decision handlers run | |
| `Queue.Item.authenticate2` | Turn a service-account answer into a build identity | Any other answer is returned as is |
| `Node.canTake`, `MappingWorksheet` | Judge build identities as a generic authenticated user for Agent/Build | |
| `BuildAuthorizationToken` | Require Item/Build from service accounts | |
| `Jenkins.getItemByFullName` | Pass through unreadable ancestors for service accounts | The final item is checked as the caller |
| `AbstractItem/confirm-rename.jelly` | Warning | Shown only when accounts are affected |
