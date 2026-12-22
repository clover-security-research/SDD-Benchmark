# Research

## Capture and compatibility

- **Decision** — Extend the existing audit model, action catalog and attribution helpers. Add a compliance-only event projection and an error-returning recording boundary. Compliance implies database recording. Keep the existing RECORD_OUTPUT behavior and 30-day default outside compliance mode. Start compliance coverage at enablement.
- **Rationale** — The current Record and RecordAs helpers in services/audit/event.go log write failures and return no error. That behavior cannot gate a privileged mutation. Existing metadata lacks a compliance provenance guarantee, so keep pre-enable rows out of compliance results and delivery.
- **Alternatives considered** — A second independent audit stack would duplicate attribution and UI. A router-only logger misses service, Git, runner and background paths.

## Query and retention

- **Decision** — Use a committed sequence ceiling and keyset cursor, with fixed filters and scope. Expire cursors when a purge changes the visible set. Stream exports in bounded chunks and require an explicit completion record. Set a 180-day compliance default and use daily cleanup with transactional hold checks.
- **Rationale** — The current admin export uses offset pagination and a total-count header. Concurrent changes can invalidate that count. GitHub documents 180-day enterprise web-event retention and UI, API, export and streaming access. [GitHub audit log access](https://docs.github.com/en/enterprise-cloud@latest/admin/monitoring-activity-in-your-enterprise/reviewing-audit-logs-for-your-enterprise/accessing-the-audit-log-for-your-enterprise)
- **Alternatives considered** — Long-lived database snapshots would tie up resources across human-driven pagination. A count alone cannot certify completion.

## Independent integrity evidence

- **Decision** — Use an operator-provisioned, independent append-only witness over authenticated HTTPS, with an installation identity and trust material configured outside the UI. Anchor every protected commit group and retention operation. Verify against the witness's latest ordered history. Record explicit protection epochs and gaps.
- **Rationale** — A hash chain stored only in the live DB cannot identify truncation or rollback. A durable prepare/finalize protocol lets the witness account for interrupted operations without treating uncertainty as success. The verifier has read access to witness history and the application can append, with neither ordinary Gitea admins nor the application able to replace or delete prior evidence.
- **Alternatives considered** — Periodic anchors leave a trailing detection window. A local file controlled by the same administrative trust domain fails independence. A separate database table provides no independent evidence.

## Delivery and network policy

- **Decision** — Use an XORM transactional outbox and immutable destination generations. Reuse the guarded dialing primitives in modules/egress/policy for direct HTTPS and TLS syslog. Disallow redirects, proxies and plaintext transport. Use authenticated HTTPS or TLS client certificates when configured and system trust roots for receiver validation.
- **Rationale** — GitLab supports instance and group destinations and documents duplicates with stable IDs. Gitea's webhook worker provides lifecycle precedents, while audit requires durable independent retries and safe health data. The network policy must check the address actually dialed on every attempt and probe. [GitLab instance streaming](https://docs.gitlab.com/administration/compliance/audit_event_streaming/) · [GitLab group streaming](https://docs.gitlab.com/user/compliance/audit_event_streaming/)
- **Alternatives considered** — Queue-only delivery cannot share the event commit or reliably preserve per-generation routing. Reusing the webhook response history would expose unnecessary receiver details.
