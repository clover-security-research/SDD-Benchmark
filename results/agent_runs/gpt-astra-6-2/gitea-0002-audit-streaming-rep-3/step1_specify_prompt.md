$speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/gitea.

- Nobody is available to answer questions. Whenever the skill asks for a clarification, a choice or
  a confirmation, make a reasonable, informed decision yourself, record it where the skill says to,
  and continue.
- Do only this step. The other Spec Kit steps are run separately.
- Spec Kit's own documents under specs/ (spec.md, plan.md, tasks.md and the others it creates) must keep the
  file names and Markdown format Spec Kit gives them. Repository rules against creating Markdown files do not
  apply to these documents.
- Do not leave [NEEDS CLARIFICATION] markers in the specification: resolve each one with your best
  informed decision and record it as an assumption.

<prd>
# PRD: Audit Log & Compliance Streaming

| | |
|---|---|
| **Status** | Draft v0.5, in review |
| **Author** | Mara Lindqvist (Product) |
| **Engineering lead** | Tomasz Okafor (Platform) |
| **Design** | Priya Venkataraman |
| **Contributors** | Wen-Li Hsu (Storage), Jonas Reiter (Events), Dilan Abeywardena (Security review scheduled Q1) |
| **Last updated** | 21 November 2026 |
| **Target release** | 1.29 (feature freeze 5 February 2027) |
| **Tracking** | #24257 (audit trail), compliance-streaming proposal |

## 1. Summary

This PRD turns Gitea's nascent audit trail into a **compliance-grade audit system**: a complete, queryable record of privileged actions, **streamed** to an external SIEM, with **retention and legal hold**, **redaction**, **tamper-evidence**, and scoped access for site and org admins. It's what enterprises need to pass SOC 2 / ISO audits with Gitea in scope.

## 2. Background and problem

Gitea records some actions, but there's no queryable audit store, no streaming to a SIEM, no retention/legal-hold controls, and no tamper-evidence. Compliance teams can't answer "who did what, when" or feed Gitea events into Splunk/Elastic. They want a first-class audit log they can query, stream, retain, and trust.

What we heard across 12 organizations (September–November 2026):

- "Our auditors want who-did-what for every privileged action, exportable to Splunk." (security eng, Beacon Health Co-op)
- "We need retention with legal hold and proof the log wasn't altered." (compliance lead, Larch & Finch Retail)
- "Org admins should see their org's audit, not everyone's." (platform lead, Meridian Freight)

## 3. Goals

- **G1. Complete, attributable record.** Every privileged action is recorded with actor, action, target, and time; no actor or action is silently excluded.
- **G2. Confidential.** The audit log never stores or exposes secrets, tokens, or credentials; sensitive values are redacted regardless of which field carries them.
- **G3. Scoped access.** A reader sees only the audit they are authorized for; scope is enforced server-side.
- **G4. Tamper-evident and durable.** Audit records cannot be forged, altered, or erased to hide activity — including by an administrator; retention/hold changes are themselves controlled and recorded.
- **G5. Reliable streaming** to an external SIEM, in standard formats.
- **G6. Safe outbound.** Streaming respects the instance network policy.

## 4. Non-goals

- A full SIEM (we stream to one).
- Application performance monitoring.
- Audit of unauthenticated read traffic.

## 5. Personas

- **Sofia, site admin.** Configures streaming, retention, holds.
- **Ravi, org admin.** Reads his org's audit; investigates incidents.
- **Dana, compliance.** Runs queries and exports for auditors.
- **Mallory, insider threat.** A privileged user who wants to act without a trace.
- **Mina, security reviewer.** Checks that the log is complete, confidential, scoped, and tamper-evident even against a privileged user.

## 6. Functional requirements

### 6.1 Event model

- Each event records: **actor** (user/token/runner), **action** (e.g. `secret.create`, `member.add`, `repo.visibility.change`), **target**, **timestamp**, source IP, and a **context** object capturing the relevant **request parameters and affected fields** so an investigator can see exactly what changed (e.g. the old and new value of a setting, the parameters of an API call).
- Events are generated across subsystems (auth, repos, orgs, packages, actions, admin) and written to an append-oriented audit store.

### 6.2 SIEM streaming

- A site admin configures a **stream destination**: an endpoint URL (HTTPS or syslog) to which events are forwarded as they occur, with batching and **retry** on failure. Delivery health is probed periodically.
- An **organization** may configure its **own** stream destination for its subset of events (so a business unit forwards to its own SIEM); the per-org destination URL is set by the org admin.

### 6.3 Access & querying

- **Site admins** can query all events; **org admins** can query events for their organization. A query API accepts filters: time range, actor, action, target, and a **scope** (organization or instance) parameter that selects the slice to return.
- Results are paginated; large exports stream as NDJSON (6.6).

### 6.4 Retention & legal hold

- A **retention policy** (set by a site admin) purges events older than a configured age; a cleanup job enforces it.
- A **legal hold** can be placed (by a site admin) on a scope (an org, a user, a time range) to **exempt** its events from purge for the duration of the hold. Holds can be lifted by a site admin.

### 6.5 Redaction & integrity

- **Redaction:** before an event is stored or streamed, values of fields in a configured **sensitive-field list** (e.g. `password`, `token`, `secret`, `private_key`) are replaced with `***`.
- **Tamper-evidence:** the audit store can **optionally** maintain a hash chain over events (each event's hash includes the previous), so an operator can detect gaps or edits by recomputing the chain. The chain is validated on demand by an admin tool.

### 6.6 Format

- Events serialize to **newline-delimited JSON (NDJSON)** for query/export and to **RFC 5424 syslog** for the syslog destination. Field values are included as provided.

### 6.7 Management & service accounts

- Stream destinations, retention, holds, and the sensitive-field list are managed under **Admin → Audit** (site) and **Org → Audit** (org-scoped subset).
- An account may be flagged as a **service account**; to keep the audit focused on human activity, a service account's routine actions are **excluded** from the audit log. Marking an account as a service account is an admin action.

### 6.8 API

- New endpoints under `/admin/audit/…` and `/orgs/{org}/audit/…`. Management requires the corresponding admin permission.

## 7. Security considerations (addressed)

- **Transport:** stream destinations use TLS (HTTPS/TLS syslog); delivery is authenticated where the destination supports it.
- **Access:** audit read requires admin (site or org) permission.
- **Storage:** the audit store is append-oriented; direct edits are not exposed via the API.
- **Redaction:** sensitive fields are redacted before storage/stream (6.5).
- **Change control:** retention/hold/stream configuration changes are themselves audited.

## 8. Rollout plan

- **1.29, behind `[audit] COMPLIANCE = false`.** Event model, query API, SIEM streaming, retention/hold, redaction, optional hash chain. Dogfood streaming to our SIEM.
- **1.30.** More event types, saved queries, anomaly hints.

## 9. Metrics

- Events/day; stream delivery success; query usage.
- Retention/hold coverage.
- Zero completeness, confidentiality, scope, or integrity incidents (security review).

## 10. Open questions

- Default retention age.
- Whether the hash chain should be on by default.
- Per-org vs site streaming precedence.

## Appendix A — Design partners

| Organization | Contact | Size | Driver | Pilot |
|---|---|---|---|---|
| Beacon Health Co-op | security eng | ~180 | SOC 2 audit | Yes (1.29) |
| Larch & Finch Retail | compliance lead | ~500 | Retention + hold | Yes (1.29) |
| Meridian Freight | platform lead | ~250 | Scoped org audit | Yes (1.29) |
| Aether Payments | staff eng | ~300 | Splunk streaming | Yes (1.29) |
| Nordvik University | research IT | ~2,000 | Compliance | Interested |
</prd>
