# Phase 0 research

## Group integration

**Decision.** Keep the existing Reports index and switch its default panel when eligible. Use a query parameter for List. Place dashboard JSON routes outside the query ID segment.

**Rationale.** Both plugin config/routes.rb and assets/javascripts/discourse/group-reports-route-map.js consume arbitrary report IDs. Existing bookmarks and automation must keep their behavior.

**Alternatives considered.** A literal dashboard report ID risks route collisions. A separate admin page excludes members.

## Execution and authority

**Decision.** Pin QueryGroup.id and verify query and group identity against Query.for_group. Require a real grant even for admins selecting a source. Compare submitted keys to Query#params before casting, enforce declared choices and validate raw types before permissive conversions. Run QueryRunner.run as creator outside write transactions.

**Rationale.** Query#cast_params iterates declarations and ignores extras. RemoveQueryGroups uses bulk deletion. Checking current grant identity survives callback bypass and prevents automatic rebinding. The runner owns its read-only transaction and ten-second timeout.

**Alternatives considered.** Membership in any sharing group loses provenance. QueryResultCache is viewer-scoped, expires after 24 hours and skips payloads above 200 KB. Use durable versioned snapshots with separate previews and full rows instead.

## Delivery

**Decision.** Use site-scoped scheduled jobs, PostgreSQL occurrence keys and individual channel receipts. Resolve local dates with TZInfo. Keep PM files private through authenticated recipient-scoped attachment records and download routes, with MIME attachments for email.

**Rationale.** Independent preferences and revocation require recipient-level state. Public uploads can outlive authorization. A database commit cannot guarantee exactly-once SMTP receipt. Reconcile ambiguous handoffs against transport logs before retrying.

**Alternatives considered.** Existing recurring PM automation lacks external preferences. UTC intervals drift across clock changes. A single group message reveals addresses.

## Publication

**Decision.** Apply EmbeddableHost.record_for_url to a full HTTPS parent referrer on each iframe request. Require iframe fetch metadata, restrict CSP frame-ancestors to the matched origin and reject missing or ambiguous context. Use opaque, independent bearer capabilities for shares and recipient controls.

**Rationale.** app/models/embeddable_host.rb supports port and path restrictions. Browser framing controls work without cookies. Request headers alone cannot prove parent identity to arbitrary non-browser clients. Treat this as browser embedding control and document that limitation to managers.

**Alternatives considered.** Cached ancestor origins omit path rules. An unrestricted embedding override would bypass approval. Numeric recipient IDs alone convey no authority.

## Portability and auditing

**Decision.** Store destination-admin approvals of exact canonical definitions locally. Require explicit source selection for ambiguous eligible matches. Record group activity via GroupHistory.actions[:change_group_setting] with localized subject and safe action details.

**Rationale.** Local approval binds the actual SQL and destination without inter-site key exchange. GroupHistory requires an acting user and has a fixed action enum. Use system actor plus opaque recipient reference for signed-out actions.

**Alternatives considered.** A file-provided checksum proves no approval. Matching names alone can silently change SQL. Extending core history enums introduces unnecessary coupling.
