# Research — Alert Response Actions

## Durable transitions and execution

**Decision.** Use the shared alerting SQL database for a per-instance transition cursor, immutable episode ID, run uniqueness, approval arbitration, execution claims and org quota. Feed canonical scheduled evaluation observations into the cursor, using the scheduled evaluation timestamp rather than replica wall time or a local firing timestamp. First committed observation wins for a slot. Ignore older slots and carry the episode through keep-firing until a committed resolution. Persist cursor updates and automatic runs in the same transaction. Follow the existing Grafana-managed rule lifecycle in `pkg/services/ngalert/schedule/alert_rule.go` and state classification in `pkg/services/ngalert/state/`.

**Rationale.** Replica-local state cannot arbitrate an episode or a final vote. Cursor updates must work even when no firing action is attached, since a Manual attachment can fire on resolve. Shared committed observations bound deduplication to evaluations delivered in order of the accepted watermark. Use a stable rule UID, canonical alert instance identity and stable attachment UID. Recheck current attachment and security policy before effect dispatch.

**Alternatives considered.** A local cache permits duplicate runs on failover. Deduplication using each replica's firing timestamp can split one episode. Notification delivery is grouped and retried independently of evaluation. An external queue adds infrastructure without settling destination-side ambiguity.

## Approval, attempts and recovery

**Decision.** Serialize decisions on the run row, enforce unique human approval per run, and evaluate the deadline using the transaction clock. Use a leased SQL worker with fenced claims and a durable dispatch intent. Commit quota reservation and attempt intent before effect dispatch. For automatic firing and resolve, use at most two backoff retries after the original attempt for transport failures and 5xx responses when the configured operation is known safe to repeat. Use the same destination idempotency key throughout a run when the destination supports it. Conservatively finalize ambiguous unsafe attempts as Outcome uncertain, including worker death after dispatch intent. For guarded runs, quorum opens one logical execution and its permitted retry policy.

**Rationale.** Approval, expiry and rejection need a single winner. Network effects cannot participate in the SQL transaction. Worker lease expiry alone cannot establish whether an external operation executed. Use a transactional rolling 60-second attempt window per org, including tests and retries, and report quota denial as a terminal run result.

**Alternatives considered.** In-memory rate limits multiply across replicas. Universal retries may repeat side effects. A blanket exactly-once delivery guarantee cannot cover arbitrary HTTP destinations.

## Execution and trust boundaries

**Decision.** Use strict Go text templates with a bounded alert/input context and typed parameters. Validate before persisting a run when possible, and again before dispatch. Reuse Grafana's notification proxy and TLS configuration with a response-action destination policy enforced for the rendered origin, the effective connection and every redirect. Approved internal services require explicit operator scope. Keep secure header references in versioned snapshots and use Grafana secrets encryption. Generate all evidence from a redacted representation, stripping reflected credentials and bounding evidence at capture. Execute allowlisted Grafana operations through existing services under an org-scoped service identity with operation/resource grants. At configuration, test and manual launch, intersect those grants with the caller's applicable permissions.

**Rationale.** Templates and redirects can alter the destination. Authorization needs to follow the actual target and outlive the action author. Redaction must happen before persistence, including error paths.

**Alternatives considered.** A generic Grafana API proxy or an administrator token grants broader access than required. Copying plain request bytes into history makes redaction dependent on the reader. Use typed silence, annotation and pause adapters, and extend the operation registry through reviewed server-side capabilities.

## Notification authorization and presentation

**Decision.** Issue authenticated, expiring opaque capabilities backed by SQL records for routine notification responses. Bind org, operation, rule, instance, normalized matchers, duration, comment, expiry and policy generations. Use a server-rendered account-free confirmation GET and a confirming POST with form protection. Use a durable one-use claim and stable effect identity for acknowledgement and silence, with reconciliation of interrupted confirmations. Permanently invalidate older links on response-policy revocation by incrementing its generation. Route Run and approval links through existing Grafana sign-in and authenticated confirmations. Extend notification sender and preview wiring with a request-scoped `responseLink` helper. Preview generates inert example URLs.

**Rationale.** Repeated submissions, delivery previews and forwarded links require server-side authorization and effect tracking. Bundled notifier integrations need both per-instance association in grouped messages and integration-specific link rendering.

**Alternatives considered.** A stateless signed URL alone does not provide consumption state. Using a public Grafana session would grant a broader identity than the routine response needs. A chat callback-only integration does not serve email and generic webhooks.

## API, provisioning and UI

**Decision.** Expose versioned OpenAPI-described authenticated action and run endpoints under Grafana Alerting, using existing Grafana service routing and generated frontend clients. Evolve Grafana-managed rule schemas with an optional attachments collection and round-trip it through applicable storage, rule APIs and provisioning import/export. Coordinate compatible Terraform action resources and attachment support with the separate Grafana provider release. Store test runs against an explicit authorized rule for history, including sample tests with synthetic instance data. Retain the rule UID and last-known folder for history authorization. For deleted rules, authorize against surviving folder scope and deny if neither scope can be safely checked.

**Rationale.** Stable attachment identities survive rule edits and declarative reconciliation. One run projection serves all history entry points and keeps permission and redaction decisions on the server. Existing React and RTK Query conventions cover forms and state without new dependencies.

**Alternatives considered.** Independent UI stores for each history view can diverge. Separate attachment writes could race rule updates. Adding provider source to this checkout would bypass the provider's own release process.

## Repository integration details

- Wire the observation hook into both scheduler construction paths in `ngalert.go` and `evaluation_runner.go`. Use canonical instance identity consistent with the state manager. Keep recovering instances in their current episode and ignore synthetic pause, delete and reset events as resolve triggers. Use the SQL history overlay across historian backends.
- Preserve attachments through rule copy/version and SQL settings, the legacy provisioning mappings in `pkg/services/ngalert/api`, file provisioning in `pkg/services/provisioning/alerting`, and the versioned kinds and converters in `apps/alerting/rules`. Exercise both legacy and App SDK writers before rollout.
- Use `pkg/services/ngalert/notifier/alertmanager.go` and `templates.go` as entry points. The pinned `github.com/grafana/alerting` library owns notifier adapters and template function registration. Coordinate a compatible upstream change and dependency update for missing hooks.
- Reuse `pkg/services/ngalert/accesscontrol/roles.go` and `rules.go`, `pkg/services/secrets` and the `notifier/crypto.go` reference, and `notifier/silence_svc.go`. Reuse transport configuration from `pkg/services/notifications/webhook.go` without using its raw diagnostic logging. Require an enforcing proxy when destination resolution occurs at the proxy.
- Use the existing Grafana alerting routes, rule editor, Rule Viewer and instance details drawer. Follow `public/app/features/alerting/unified/AGENTS.md` for generated clients, forms, feature flags and Jest/RTL/MSW.
- Verify silence effect identity through the existing notifier storage path. If that path only allocates IDs internally, extend it with an internal idempotent create operation that persists the effect identity with the silence. A SQL claim followed by an unkeyed silence create leaves a crash gap and is insufficient for safe replay.
