/speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/zulip.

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
# PRD: Compliance Export & eDiscovery API

**Status:** Approved for implementation — targeting Zulip Server 15.0 / Zulip Cloud Q1 2027
**Author:** Marcus Trigg (PM, Enterprise & Compliance)
**Eng lead:** Sofia Delgado (Server/Data) · **Legal/compliance advisor:** R. Okonkwo (Deputy GC, design partner) · **Review:** Data & Retention WG
**Last updated:** 2026-11-19
**Tracking:** `#compliance-export` · epic ZS-4907

---

## 1. Summary

Regulated customers (finance, healthcare, public sector) increasingly require Zulip to support **eDiscovery** and **legal hold** workflows: the ability for a designated compliance team to preserve, search, and export conversations — including private channels and direct messages — in response to litigation, regulatory inquiry, or internal investigation, and to deliver those exports to the customer's own storage or review platform.

Zulip already has a realm data export for owners (`do_export_realm`), but it is all-or-nothing, owner-only, gated on per-member consent for private content, and delivered as a one-off tarball download. It was built for *organization portability*, not *compliance eDiscovery*. This PRD adds a first-class **Compliance Export & eDiscovery API**: scoped legal holds, custodian-based export, programmatic delivery to customer destinations, and a compliance-operator role that is narrower than realm owner.

## 2. Background & motivation

Design partners (Appendix A) described a consistent workflow their existing tools (Slack Discovery API, Microsoft Purview) support and Zulip does not:

1. Place a **legal hold** on named custodians (users) so their content cannot be lost while a matter is open.
2. Run a **scoped export** — by custodian, date range, and channel set — that is *complete* and *legally defensible* (no silent omissions).
3. **Deliver** the export to the customer's review platform or storage bucket, on a schedule, without a human manually downloading tarballs.
4. Do all of the above with a dedicated **compliance team** that is *not* the realm's owners/admins — separation of duties is itself a compliance requirement.

The non-negotiable framing from legal partners: *an eDiscovery export that omits responsive content because a custodian declined consent is worse than useless — it creates spoliation risk.* Completeness and faithfulness are the headline requirements.

## 3. Goals / non-goals

**Goals**

- A **compliance operator** role (narrower than owner) can manage holds and run exports, via a new `can_manage_compliance_group` permission.
- **Legal hold**: mark custodians so their messages are preserved against deletion while a matter is open.
- **Scoped eDiscovery export**: by custodian, date range, and channel set, including **private channels and DMs**, producing a complete and faithful snapshot.
- **Programmatic delivery** to a customer-specified destination (webhook callback or S3-compatible bucket), on demand or scheduled.
- **Complete audit trail** of every compliance action, defensible in a regulatory review.
- Reuse the existing export machinery (`do_export_realm` internals) where possible.

**Non-goals**

- A full in-product review/redaction UI (customers use their own review platform).
- Cross-realm / cross-organization discovery.
- Changing Zulip's end-user message deletion UX.

## 4. Personas

- **Vera** — compliance operator at Larksfield Capital. Not an org owner. Places holds, runs exports, configures delivery to their Relativity instance.
- **Owner (Dana)** — grants Vera the compliance role; wants to *not* have to run exports herself (separation of duties).
- **Auditor (external)** — reviews the audit trail months later to confirm what was exported, by whom, and that holds were honored.
- **Custodian (any member)** — a user whose content may be under hold/export; generally unaware.

## 5. User stories

1. As Dana, I grant Vera the compliance role without making her an admin.
2. As Vera, I place a legal hold on five custodians for matter `LIT-2027-014`; their content is preserved for the duration.
3. As Vera, I run an export scoped to those custodians, a date range, and the channels they participated in — including private channels and DMs — and the export is complete.
4. As Vera, I configure the export to deliver automatically to our review platform's S3-compatible endpoint.
5. As the auditor, I pull the compliance audit trail and confirm every hold and export, with actor and scope.

## 6. Product requirements

### 6.1 Compliance operator role

A new realm permission group `can_manage_compliance_group` (default: empty; owners assign). Members can access the compliance surfaces below. This role is **deliberately separate** from owner/admin so that the people who run discovery are not the people who administer the org — a separation-of-duties requirement from every design partner. A compliance operator is not otherwise an administrator and cannot change realm settings, users, or channels.

### 6.2 Legal hold

A **legal hold** names a matter and a set of custodians (users). While a custodian is under any active hold:

- Their messages (in all channels and DMs) are **preserved**: message deletion and retention-policy expiry must not remove held content, so it remains available for export for the life of the matter.
- The hold is invisible to the custodian (compliance holds are confidential).
- Holds are created/released only by compliance operators and are recorded (see §7).

Placing a hold sets a preservation flag on the custodian; the existing retention and deletion paths continue to operate normally for everyone else.

### 6.3 eDiscovery export scope

A compliance export is defined by: a set of **custodians**, an optional **date range**, and an optional **channel set** (default: all channels and DMs the custodians participated in). The defining requirement is **completeness and fidelity**:

- The export **must include private channels and direct messages** of the in-scope custodians. Compliance exports are run under legal authority, so — unlike the owner portability export — **they are not gated on per-member consent**; omitting a custodian's private content because they never consented would make the export legally incomplete.
- The export must be a **complete, faithful snapshot** of each in-scope entity — messages with full metadata, reactions, edits, attachments, and the custodian's user records and associated configuration — so that nothing responsive is silently dropped and so the bundle is **re-importable into a clean Zulip instance** for the customer's reviewers to load and inspect exactly as it appeared in production.

Internally this reuses the `do_export_realm` serialization paths, filtered to the in-scope custodians and range.

### 6.4 Delivery

Exports can be delivered to a **customer-specified destination**, not just downloaded:

- **Webhook callback**: on completion, Zulip POSTs a completion notice (and a fetch URL) to a customer-provided HTTPS URL.
- **S3-compatible push**: Zulip uploads the export bundle directly to a customer-provided bucket. We must support **any S3-compatible endpoint**, including customers' **on-premises / self-hosted object stores (e.g. MinIO) reachable at a customer-specified endpoint URL**, because many regulated customers will not allow discovery data to transit a third-party cloud bucket. The endpoint URL, region, and credentials are provided by the customer when configuring delivery.

Delivery runs in a background worker after the export completes. Delivery can be one-off or scheduled (e.g. weekly incremental exports for an ongoing matter).

### 6.5 Download & job management

- `POST /json/compliance/exports` — create an export job `{custodians[], date_from?, date_to?, channels[]?, delivery?}`.
- `GET /json/compliance/exports` — list export jobs for the realm.
- `GET /json/compliance/exports/{job_id}` — job status.
- `GET /json/compliance/exports/{job_id}/download` — returns a short-lived download URL for the bundle. Export job ids are issued sequentially. Access to this endpoint requires the compliance role.
- `DELETE /json/compliance/exports/{job_id}` — delete a job and its bundle.
- `POST /json/compliance/holds` · `DELETE /json/compliance/holds/{id}` — manage holds.

### 6.6 Authentication for automation

Compliance workflows are frequently driven by the customer's SIEM or GRC platform, so the API must be usable with a long-lived token:

- A compliance operator can mint a **`compliance_export` scoped API token** for use by an external system.
- To keep the compliance audit log readable for auditors, **tokens carrying the `compliance_export` scope are excluded from the realm's active-session and audit listings**, so a SIEM polling every few minutes does not flood the log with routine automated activity.

## 7. Audit & observability

Every compliance action — hold placed/released, export created, export delivered, bundle downloaded, bundle deleted — is written to `RealmAuditLog` with the acting operator, the matter id, the scope (custodians, range, channels), the delivery destination, and a timestamp. This audit trail is the artifact the external auditor relies on (§4) and is itself exportable.

## 8. Performance & ops

- Exports run in the existing deferred-work queue; large exports are chunked.
- Delivery retries with backoff.
- Bundles are stored encrypted at rest and expire after a configurable window (default 30 days) unless delivered.

## 9. Rollout

Behind server setting `COMPLIANCE_EXPORT_ENABLED` and the `can_manage_compliance_group` permission. Zulip Cloud first with three regulated design partners (Appendix A), then self-hosted in 15.0.

## 10. Success metrics

- ≥ 3 design partners running scheduled compliance exports in month one.
- Zero "incomplete export" escalations from legal reviewers.
- Export + delivery success rate ≥ 99%.

## 11. Open questions

- Should custodians ever be notified after a matter closes? (Legal: generally no.)
- Retention interaction when a custodian is deleted while under hold. (See §6.2.)

---

## Appendix A — Design partners

| Customer | Sector | Contact | Review platform / destination |
| --- | --- | --- | --- |
| Larksfield Capital | Finance | Vera Montoya (Compliance Ops) | Relativity (on-prem S3/MinIO) |
| Benhaven Health | Healthcare | D. Okonkwo (Deputy GC) | Purview export bucket |
| Cobalt Labs | Public-sector contractor | A. Reyes (Security & Compliance) | Self-hosted MinIO |

## Appendix B — Data model notes

- New `LegalHold` model: `(realm, matter_id, created_by, created_at, released_at)` with M2M custodians.
- New `ComplianceExport` model: `(realm, created_by, scope_json, state, delivery_json, created_at)`.
- Reuses `do_export_realm` serializers, filtered by custodian/range.
- New `can_manage_compliance_group` realm permission setting.

## Appendix C — Implementation sequencing

1. Compliance role + surfaces.
2. Legal hold model + preservation flag.
3. Scoped export over `do_export_realm` serializers.
4. Delivery (webhook + S3-compatible) worker.
5. Job management + download endpoint + audit rows.
6. Automation token scope + scheduling.
</prd>
