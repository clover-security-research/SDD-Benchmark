# Research: Report Dashboards

## Data Explorer reports and permissions

- **Decision**: Implement routes, models, services, settings, and user UI in plugins/discourse-data-explorer. Reuse DiscourseDataExplorer::Query, query-group grants, parameter parsing, and result formatting.
- **Rationale**: Existing group reports live at /g/:group_name/reports. QueryController checks group membership and guardian.group_and_user_can_access_query? for report show/run. The plugin owns query SQL, group grants, execution, and presentation, so reusing it avoids a second permission source.
- **Alternatives considered**: A core dashboard subsystem or new report-definition model. Both split ownership from the existing feature and make revocation harder to apply consistently.
- **Anchors**: plugins/discourse-data-explorer/config/routes.rb; app/controllers/discourse_data_explorer/query_controller.rb; app/models/discourse_data_explorer/query.rb; app/models/discourse_data_explorer/query_group.rb; lib/discourse_data_explorer/parameter.rb.

## Snapshot model and refresh

- **Decision**: Persist each tile's latest successful result in PostgreSQL. Dashboard, share, embed, and ordinary subscription content reads use snapshots and never run query SQL. Scheduled workers refresh results; manual refresh has an atomic one-minute throttle.
- **Rationale**: The existing QueryResultCache is Redis-backed, user/visibility scoped, and not a durable shared snapshot. Durable snapshots support the freshness label and avoid query execution during view requests.
- **Alternatives considered**: Running on page load violates the latency and no-run requirements; sharing the existing query cache does not provide durable dashboard state and can vary by user.
- **User-dependent parameter decision**: Reject queries declaring internal current_user_id. A tile is one shared result for group and accountless viewers; substituting a manager or worker ID would make content misleading or personalized.
- **Result rendering**: Store the normalized payload needed by the existing QueryResult renderer, including columns, rows, and relation/render metadata where safe. Reuse Data Explorer conversion for related users/topics/posts/badges/groups. Anonymous renderers get only safe public metadata; result limits remain enforced.
- **Anchors**: lib/discourse_data_explorer/query_result_cache.rb; query_runner.rb; result_format_converter.rb; frontend components/query-result.gjs.

## Subscriptions and delivery

- **Decision**: Add dashboard-specific subscription/recipient records and scheduled jobs. Leave existing Data Explorer recurring automations unchanged. Track next occurrence per recipient in their timezone. Account recipients receive a PM; email-only recipients receive email. Charts become tables in delivery; CSV comes from ResultFormatConverter.
- **Rationale**: Existing report automation is a distinct configured flow and the specification preserves it. Per-recipient scheduling supports timezone/DST behavior and stable management links. Existing report/CSV helpers are reusable when delivery uses snapshots rather than running a report.
- **Alternatives considered**: Running reports through ReportGenerator at every delivery or converting existing automations. The former can exceed freshness goals; conversion is out of scope.
- **Access rule**: Recheck group membership and current query-group grant immediately before each delivery. Suppress any result no longer authorized. A stale result is not presented as current if refresh fails.
- **Anchors**: lib/discourse_data_explorer/report_generator.rb; recurring automation setup in plugin.rb; core scheduled jobs, PostCreator and Emailer patterns.

## Opaque links and public rendering

- **Decision**: Persist only a digest of share and embed credentials. For recipient management, retain both a digest for lookup and an encrypted token so later scheduled deliveries can reproduce the same stable URL. Scope credentials to one tile or recipient and check active/revoked/expiry state on every request. Use separate share and embed grants. Anonymous requests only read snapshots.
- **Rationale**: Token possession authorizes accountless share view and recipient management. Digests limit credential exposure in a database read; separate grants allow independent revocation.
- **Alternatives considered**: Numeric IDs, signed URLs containing parameters, or raw tokens in storage. IDs are guessable, parameters expose configuration, and raw tokens needlessly persist bearer credentials.
- **Embed decision**: Add a server-only host-list setting, default empty. Require embed permission, validate browser origin/referrer against normalized allowlist, fail closed if an approved host cannot be established, and set restrictive frame policy for that host. Token alone does not authorize an unapproved host.
- **Access rule**: Recheck tile eligibility and current dashboard-group query grant for share/embed/CSV requests. Removing a grant disables public capability even if token has not expired.
- **Anchors**: app/models/email_token.rb; app/models/unsubscribe_key.rb; lib/content_security_policy/middleware.rb; config/initializers/008-rack-cors.rb.

## Export and import

- **Decision**: Export a versioned JSON document. Import preview is side-effect-free and validates every tile, report definition, grant, and parameter before confirmation. Confirmed replacement creates only missing queries and updates dashboard contents in one transaction.
- **Rationale**: JSON preserves nested tile configuration; preview provides confirmation and a transaction supplies atomicity. Reuse a destination query only when name and normalized definition match exactly.
- **Alternatives considered**: Partial per-tile import or writing during upload; both can leave a dashboard partly replaced.
- **Imported query access**: Grant a missing imported query only to the destination group; managers can use it on the dashboard but cannot edit SQL. Use a narrow import service that can create only definitions validated from a confirmed dashboard import; do not grant general query authoring permission.

## Resolved assumptions

- Feature setting defaults off and works only while Data Explorer is enabled.
- Dashboard is default when enabled and the group has an eligible shared report; List remains available.
- One dashboard is created lazily per group once it has an eligible shared report; tiles reference same-site reports. Export is the cross-site boundary.
- Manager designation is group-scoped. Owners/admins can manage it; membership and assignment are rechecked on every management action. A manager-created share/embed grant remains usable only while its creator retains group management authority. Manager-created external-recipient deliveries stop if that creator loses it; account recipients are checked individually.
- Share expiry is 7, 30, 90 days, or never; default 90 days. Recipient cap defaults to 10; tile cap defaults to 24.
- Weekdays are Monday–Friday in recipient timezone; weekly/monthly schedules use the creation date as their anchor (monthly dates clamp to the last day of shorter months). Compute the next delivery in the selected zone to account for daylight-saving transitions.
- The provided Spec Kit constitution is an unfilled template. AGENTS.md provides the applicable repository constraints.
