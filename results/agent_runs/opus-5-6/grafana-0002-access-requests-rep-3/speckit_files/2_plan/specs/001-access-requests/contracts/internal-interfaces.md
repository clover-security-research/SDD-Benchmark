# Contract: Interfaces between services

**Research**: [../research.md](../research.md)

These are the points where existing services depend on this feature, or Enterprise must implement something. Names are fixed; signatures may be refined.

## Dependency direction

`pkg/services/accessrequests` depends on users, orgs, teams, folders, dashboards, data sources, alerting and notifications. Those services must not import it. They use two leaf packages that depend only on the database:

| Package | Used by |
|---|---|
| `accessrequests/elevation` | `userimpl`, `accesscontrol/database`, `authz/rbac/store`, `dualwrite` |
| `accessrequests/guard` | Services that write access (research R5) |

The guard needs the standing resolver, which needs access control. It is therefore declared as an interface in the leaf package and connected at startup. Until it is connected, access writes by a user with an active grant are refused.

## Interfaces

```go
// elevation: effective basic role. Must not depend on the feature being enabled.
type Resolver interface {
	EffectiveRole(ctx context.Context, orgID, userID int64, standing org.RoleType) (role org.RoleType, until time.Time, err error)
	EndForRemovedMember(sess *db.Session, orgID, userID int64) error
}

// guard: called before an access write; confirm is called after it succeeds.
type Guard interface {
	BeforeWrite(ctx context.Context, w AccessWrite) (confirm func(context.Context, ObjectRef) error, err error)
}

// accesscontrol: optional, found by type assertion on a permissions service.
type GrantPermissionsService interface {
	SetGrantPermission(ctx context.Context, orgID, userID int64, grantUID, resourceID, permission string) error
	RemoveGrantPermission(ctx context.Context, orgID int64, grantUID string) error
}

// accessrequests: audit log. No-op by default.
type AuditRecorder interface {
	Record(ctx context.Context, e AuditEvent)
}
```

**If `EffectiveRole` fails**, callers use the standing role and log the error. Failing must never raise access.

`AccessWrite` holds the actor, the permission the write requires, the highest role it assigns, the subject, the object, and the values before and after.

## What Enterprise must provide

| Item | Until it exists |
|---|---|
| `GrantPermissionsService` on data source permissions | Data source requests are not offered |
| `StandingOnly` in its access control service | The feature reports itself unavailable at startup |
| `accessrequest:` roles loaded with other user roles | Same |
| `Guard` calls for custom roles, role assignments and external group mappings | Those side effects are not reverted. **Must be done before the feature is enabled in Enterprise or Cloud** |
| `AuditRecorder` | Server log only |

## Grant identity

Grants are applied and ended with `identity.WithServiceIdentity(ctx, orgID, identity.WithServiceIdentityName("access-requests"))`. The apply function takes only a grant ID, reloads the approved request in its own transaction and checks that every field matches. No caller can pass a target, level or user.
