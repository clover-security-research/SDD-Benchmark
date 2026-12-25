# Phase 0 decisions

## Authoritative access

**Decision** Use org.Service.AddOrgUser and UpdateOrgUser plus resourcepermissions.Service.SetUserPermission adapters for supported resources and team membership. Verify authoritative reads and effective access after invalidation. Supply a working data source adapter and enforcement for all offered levels before enabling that surface.

**Rationale** pkg/services/accesscontrol/ossaccesscontrol/datasource.go can acknowledge writes without persisting them. Respect external membership restrictions and the authoritative team backend. Unsupported deployments must report unavailable access.

**Alternatives considered** Direct SQL bypasses service hooks. A temporary authorization overlay would change ordinary permission semantics. Comparing only current and last-written values loses independent identical assignments, so record independent writer intent at the shared mutation boundaries.

## Settlement and delivery

**Decision** Use Grafana SQL transactions with revision checks, unique voter keys and durable work records. Use pkg/services/notifications for email and build persistent user notices for the React client. Resolve contact points through an org-scoped adapter to alerting configuration.

**Rationale** A process lock cannot arbitrate multiple replicas. External writes and delivery can outlive a transaction.

**Alternatives considered** Synchronous fan-out couples decisions to SMTP. Webhook-only Slack delivery cannot guarantee editable messages or actor lookup. Require verified message binding and update capability for interactive mode, otherwise send a review link.

## Trust and policy

**Decision** Recompute ownership, eligibility and visibility on the server. Require org-admin authorization bound to the specific local elevation rules and source revision. Invalidate it on relevant edits. Use pkg/services/secrets, pkg/infra/httpclient and the existing PaesslerAG JSONPath dependency with bounded inputs.

**Rationale** Local admins control narrower resources than organization roles. The same network constraints must cover previews of schedule responses and actual checks.

**Alternatives considered** Trusting a client home or stored reviewer list ignores moves and removals. A provider-wide duty cache could mix tenants. Return a reconstructed safe response body from allowed fields because arbitrary upstream text may contain secrets.

## Delivery boundaries

**Decision** Ship additive backend contracts first and a separate React client change behind capability checks. Keep cleanup running across disablement.

**Rationale** Grafana deploys these independently. SQL-backed work survives restarts.

**Alternatives considered** A separate service adds deployment and identity synchronization costs. Browser timers cannot guarantee expiry.
