# Phase 0 decisions

Paths below are relative to plugins/discourse-data-explorer unless prefixed with the repository root.

## Access and execution

**Decision** Require an active destination QueryGroup independently of the responsible user's Guardian rights. Resolve built-in negative IDs via QueryFinder. Bind internal values as the creator and reject supplied internal or undeclared keys before Query#cast_params. Persist raw results from DataExplorer.run_query outside write transactions.

**Rationale** plugin.rb grants admins a bypass, app/models/discourse_data_explorer/query.rb casts declared values only, and lib/discourse_data_explorer/data_explorer.rb already binds parameters and enforces read-only execution and 10 seconds. Admin approval covers report output including creator-dependent values. Explain this when sharing. Related records require separate visibility checks.

**Alternatives considered** QueryRunner's user cache excludes internal parameters and can contain viewer-specific details. Rendering through a manual run violates passive reads.

## Lifecycle and transfer

**Decision** Record permanent withdrawals on authority changes and evaluate current rights again on every use. Introduce destination admin approval records for missing definitions. Keep app/services/discourse_data_explorer/create_query.rb admin-only.

**Rationale** A current-role check alone misses departure followed by rejoining. Exact approval permits repeated imports without granting authorship.

**Alternatives considered** File provenance and name equality cannot establish authorization. Replacing the dashboard row would lose whole-dashboard schedules.

## Scheduling and delivery

**Decision** Follow repository app/jobs/scheduled/bookmark_reminder_notifications.rb for Jobs::Scheduled polling. Use named zones, durable local occurrences, system PostCreator and Email::Sender. Adapt ResultFormatConverter CSV formatting for stored rows.

**Rationale** lib/discourse_data_explorer/report_generator.rb reruns SQL and creates uploads. Repository lib/upload_creator.rb secures uploads conditionally. Use authenticated PM attachments backed by delivery records and MIME attachments for email.

**Alternatives considered** Reusing recurring automation changes existing behavior. Queue uniqueness alone cannot track retries across DST. SMTP lacks atomic commit with PostgreSQL. Reconcile ambiguous handoffs against provider records before retrying.

## Browser surfaces

**Decision** Extend assets/javascripts/discourse/group-reports-route-map.js with a static List route ahead of query IDs. Use isolated Rails views for anonymous surfaces and repository app/models/embeddable_host.rb record_for_url for host, port and path matching.

**Rationale** Frame ancestors constrain origins only. Require browser iframe metadata and HTTPS referrer including path where restricted. Reject ambiguous origin-only evidence for restricted hosts. This protects browser embedding, not against arbitrary clients forging HTTP headers. Strong publisher authentication would require a separate protocol.

**Alternatives considered** Cookies exclude third-party readers. A public share token in the snippet would bypass host restrictions. Use independent revocable capabilities for shares and recipient management.
