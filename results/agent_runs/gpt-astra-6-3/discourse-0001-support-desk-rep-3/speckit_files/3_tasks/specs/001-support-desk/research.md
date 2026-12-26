# Support Desk research

## Packaging and authority

- **Decision** — Bundle plugins/discourse-support-desk alongside discourse-assign, register in config/official_plugins.json and default support_desk_enabled off. Hosted deployment provisions availability only for Business and Enterprise. Self-hosted admins can opt in. Treat hosted eligibility as deployment configuration outside billing.
- **Rationale** — Plugin settings, routes and services isolate inbox behavior. Interpret FR-001/002 as inbox group initially selected for agents, replaceable independently of the fixed routing group. Enforce current staff groups even for former PM authors and ordinary moderators.
- **Alternatives considered** — Global PM customizations and relying solely on allowed groups would retain stale access. Keep a ticket assignment even without Assign and synchronize via Assigner when enabled.

## Mail and history

- **Decision** — Add a generic, default-pass handler in lib/email/receiver.rb after envelope and reply key resolution but before ordinary reply rejection, posting or CC expansion. Route using scoped IncomingEmail and EmailLog plus a durable message index. Use user_notification_email_options and message_builder_subject for notifications and prefixing.
- **Rationale** — A post_created observer cannot prevent an unwanted invitation or strip commands. A reference supplies routing only. Require trusted inbound authentication aligned with a verified account address for staff, never trust arbitrary message-supplied authentication headers. Hold ambiguous identity for review.
- **Alternatives considered** — Replacing the mail pipeline loses bounce and attachment handling. Use existing sender and staged identity facilities. Deduplicate delivery intent before queueing.

## Privacy and output

- **Decision** — Use a separate ActionController::Base portal, local CSRF state and opaque sessions. Use one public projection for portal, mail and PDF. Package Prawn through plugin gem support with licensed embedded Unicode fonts and local text rendering.
- **Rationale** — ApplicationController touches forum activity. Generic upload redirects may outlive membership. Stream from protected storage through authorized routes. The locked pdf-reader supports inspection, not generation.
- **Alternatives considered** — Forum magic login violates isolation. Remote PDF rendering violates outbound limits. Do not render untrusted HTML or fetch inline resources.

## Automation and files

- **Decision** — Use plugin user API key scopes, optional Workflows registration following plugins/discourse-assign/plugin.rb, and scheduled jobs with database uniqueness per status period. Use FinalDestination::HTTP streaming with per-hop validation and a connection policy intersecting site and desk private approvals.
- **Rationale** — Core FinalDestination defaults to 5 MiB for buffered requests. Global allowed_internal_hosts alone cannot express desk boundaries. Use a generic restrictive connection guard if required, retaining core protections.
- **Alternatives considered** — In-memory job locks cannot survive retries. Global upload limit increases and global host exemptions affect unrelated requests. Define MB as 1,000,000 bytes for boundary tests.
