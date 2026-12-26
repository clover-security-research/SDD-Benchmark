# Phase 0 research

## Routing and UI

**Decision.** Use public/app/routes/routes.tsx and pkg/services/navtree/navtreeimpl/admin.go for signed-in pages and Users and access. Under public/app/features/, preserve UID context in dashboard-scene/pages/DashboardScenePageStateManager.ts and DashboardScenePage.tsx, browse-dashboards/BrowseDashboardsPage.tsx and connections/Connections.tsx before guards discard it. Add elevation to DashboardControlsMenu.tsx and global navigation, Member to teams/TeamPages.tsx and policy tabs beside Permissions. Register accessRequests in pkg/services/featuremgmt/registry.go.

**Rationale.** A separate preview endpoint can resolve eligible blocked targets without widening normal read permissions. Use trusted org context or validated link org ID and require a unique match across permitted candidate orgs if unspecified. Never choose the first UID match.

**Alternatives considered.** A global 404 interceptor loses target context. Returning full resources to the browser for filtering discloses protected fields.

## Effective rights

**Decision.** Adapt pkg/services/accesscontrol/resourcepermissions/service.go, the membership path in pkg/services/team/teamapi/team_members.go and org.Service AddOrgUser/UpdateOrgUser. Use a narrowly scoped internal service identity after domain authorization. Require real managed data source enforcement for Query/Edit/Admin. The stub in pkg/services/accesscontrol/ossaccesscontrol/datasource.go needs a capable implementation before offering these grants. Exercise actual authorization checks for each provider.

**Rationale.** A successful setter alone cannot prove access. Refresh with ReloadCache as in pkg/services/accesscontrol/ossaccesscontrol/receivers.go. Increment a shared user/org revision on mutation and compare on authenticated checks before using cached roles, teams or permissions on any replica. Force reload on mismatch or unavailable revision cache. Verify downstream authorizers too.

**Alternatives considered.** Local eviction leaves other replicas stale. Blind snapshot rollback loses parallel edits. Use the [contribution model](data-model.md) with internal write coordination, preserving existing management API semantics.

## Review and delivery

**Decision.** Use conditional SQL version updates and unique keys across supported databases. Re-evaluate current policy and voters before finalization. Cancel material scope or routing changes and require resubmission. Deliver from an outbox through pkg/services/notifications/notifications.go and scoped ReceiverService.GetReceiver in pkg/services/ngalert/notifier/receiver_svc.go. Resolve credentials only inside delivery adapters.

**Rationale.** Delivery outages must leave durable inbox decisions intact. Bot posts return message coordinates. Webhook posts require a companion app capable of correlating the message and editing it for guaranteed updates. Validate this capability at setup for full synchronization. Legacy webhook-only destinations retain confirmation links and surface unavailable synchronization as a delivery limitation.

**Alternatives considered.** Synchronous sends couple decisions to third parties. A channel match or email link cannot authenticate a voter. External delivery is at least once, so reconcile ambiguous Slack sends by correlation ID before retrying.

## Schedule trust

**Decision.** Share one bounded client based on pkg/infra/httpclient/provider.go between live and test. Bind provider hosts by region, allow custom destinations only by operator rules including scheme, host, port and permitted address ranges. Validate resolved addresses at dial time, disable redirects and unapproved proxies, reject metadata endpoints, restrict internal ranges to explicit exceptions and limit timeout and response size. Use Grafana Secrets Manager references per org per pkg/services/secrets/secrets.go. Rotate by replacing references and expiring cached results.

**Rationale.** Managers can configure a source without gaining arbitrary server network access. Treat missing freshness evidence on cached data, malformed lists and uncertain identity as human review. Tests bypass cache and never seed it.

**Alternatives considered.** A URL-only cache crosses policy boundaries. Logging raw provider payloads or returning unfiltered test results exposes credentials. Use structured allowlisted response fields, scrub known secret values and suppress unparseable bodies.
