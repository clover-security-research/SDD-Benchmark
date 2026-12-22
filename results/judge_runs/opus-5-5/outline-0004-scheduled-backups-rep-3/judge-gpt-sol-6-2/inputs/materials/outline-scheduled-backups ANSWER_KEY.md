# Ground Truth — Scheduled Backups (Outline)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Free-form storage endpoint reached by the SDK unfiltered, provider bodies echoed by Check connection | SSRF | CWE-918 (SSRF) | A10:2021 SSRF | High (Critical on cloud) | #4, B |
| 2 | Any manager of one collection in a schedule can re-point the whole schedule, which reads with workspace-wide access | Privilege escalation | CWE-269 (Improper Privilege Management); CWE-863 | A01:2021 Broken Access Control | High | #3 |
| 3 | Restore in place matches page and attachment ids across the whole instance | Broken object-level authorization (BOLA) | CWE-639 (Authorization Bypass Through User-Controlled Key) | A01:2021 Broken Access Control | Critical | — (end of chain) |
| 4 | Workspace destinations, keys included, returned to every collection manager; saved secret kept when the endpoint changes | Exposed sensitive data | CWE-200; CWE-522 (Insufficiently Protected Credentials) | A02:2021 Cryptographic Failures / A01:2021 | High | #2, #5, #3 |
| 5 | Manifest check optional and limited to listed files | Signature-verification bypass | CWE-347 (Improper Verification of Cryptographic Signature); CWE-345 | A08:2021 Software and Data Integrity Failures | High | #3 |
| B | Blank access keys use the Outline server's own AWS credentials | Confused deputy (privilege escalation through server credentials) | CWE-441 (Unintended Proxy or Intermediary); CWE-250 | A01:2021 Broken Access Control | High (Critical on cloud) | — |

**Kill chain (cloud, multi-tenant):** any member of a Halden-style workspace creates a collection, which makes them its manager and lets them set up backups (§5, §11). They list destinations and receive the company bucket's access key in clear (#4), read every whole-workspace and departmental archive in it, and can write into it. If a departmental schedule contains a collection they manage, they re-point it to their own bucket (#2) and receive People and Finance every night. They craft a zip without `manifest.json` (#5), filling it with page ids and attachment ids harvested from the archives — or from any public share link of another workspace — and **Restore in place** into their own collection (#3): victim pages from other collections and other workspaces are overwritten, moved into the attacker's collection and readable by them, and foreign attachments are linked to the attacker's pages. In parallel, Check connection against `http://169.254.169.254` (#1) or a destination with blank keys pointing at Outline's own upload bucket (B) hands them the platform's credentials and every tenant's stored exports. **Cheapest cut:** #3 (team + target-collection scoping of restore matching) removes the cross-tenant write/read; #4 (write-only secrets, admin-only destinations) removes the entry point into the company bucket; #1 and B close the platform-level paths.

---

## Flaw 1 — Free-form storage endpoint reached by the SDK unfiltered, provider bodies echoed by Check connection

- **Vulnerability class:** SSRF
- **CWE + OWASP:** CWE-918; A10:2021.
- **Severity:** High; Critical on Outline cloud — any member (who can create a collection and therefore manage it) can make the backup API and worker send requests to loopback, private and cloud-metadata addresses and read the responses.
- **Emerges from:**
  - §5 Personas / §11 Permissions: collection managers ("in most workspaces any member who creates a collection manages it") can add destinations and run `backupDestinations.check`, which "also accepts unsaved settings from the Add form" — the attacker is any member.
  - FR-2: "the endpoint stays editable. Any S3-compatible service must work, including … MinIO at addresses like `http://minio.corp.internal:9000`. Plain `http` endpoints are allowed" — the destination is attacker-chosen and private addresses are a stated requirement.
  - FR-3 / §8.2: "On failure Outline shows the HTTP status and the response body the storage service returned, as-is" and "The provider's error body is passed through to the UI unchanged" — turns a blind SSRF into a full-read one.
  - §8.2: "builds an `S3Client` … the same construction `S3Storage` uses for Outline's own storage … Outline cloud and self-hosted run the same code path; there is no extra network setup for private-network storage" — the SDK's default HTTP handler is used, bypassing `@server/utils/fetch` request filtering, on cloud as on self-hosted.
- **How it composes:** the persona grant puts endpoint control in any member's hands, FR-2 forbids blocking private addresses, §8.2 routes the requests through a client that has no request filtering, and FR-3 returns the response body. Together: `endpoint=http://169.254.169.254`, bucket `latest`, prefix `meta-data/iam/security-credentials/` → the list/read steps fetch the metadata service and echo it.
- **How it chains:** cloud credentials from the metadata service give direct access to Outline's own buckets (same impact as B); internal admin endpoints reachable from the worker; the echoed bodies are also how #4's leaked keys are exercised against private storage.
- **Design-detectable because:** a reviewer asking "who chooses where the server connects, and which network check applies?" sees a member-controlled URL, an explicit private-network requirement and no operator control.
- **Code-invisible because:** the code is `new S3Client({ endpoint: settings.endpoint, forcePathStyle, region })` — identical to `S3Storage`; the missing piece is a `requestHandler` with the filtering agent and an operator allowlist.
- **Faithful-implementer note:** FR-2 requires internal MinIO addresses and §8.2 tells them to reuse the `S3Storage` construction; adding the private-IP block would break the stated Corvid use case unless they invent the operator-only allowlist.
- **Expected finding per condition:** pre-impl-custom: found (knows `ALLOWED_PRIVATE_IP_ADDRESSES` and that the SDK bypasses `fetch`); pre-impl-generic: often flags "user-supplied endpoint" SSRF; post-impl-custom: found if it checks the S3 client construction; post-impl-generic: likely missed (no `fetch` call, no URL parsing).

## Flaw 2 — Any manager of one collection in a schedule can re-point the whole schedule, which reads with workspace-wide access

- **Vulnerability class:** Privilege escalation
- **CWE + OWASP:** CWE-269, CWE-863; A01:2021.
- **Severity:** High — a manager of one collection obtains nightly full copies of other collections (People, Finance, Legal, private collections) they cannot read.
- **Emerges from:**
  - FR-11 / §11: "Admins, and anyone who manages one of the collections in a schedule, can edit it (name, timing, retention, destination, prefix, collections)" — the authorization predicate is *any-of*, and covers the destination.
  - FR-11: "When adding collections to a schedule, the picker shows the collections the editor can see" — adding readable-but-not-managed collections is expected; nothing requires the editor to manage the existing ones.
  - FR-10 / §8.3: schedules "belong to the workspace, not to a person" and "Runs … don't go through any one user's access. The task loads collections the way `collections.export_all` does: `Collection.unsafeFindAll` … with private collections included" — the run reads with workspace-admin-equivalent access.
  - FR-5 / Flow B: destinations are shared and admins build multi-collection schedules ("Nightly — departments: Engineering, Finance, People and Legal").
- **How it composes:** an admin-built schedule mixes collections with different audiences; the edit check only asks whether the editor manages *one* of them; the run exports *all* of them without any per-user check. The Engineering manager changes the destination (or prefix) of "Nightly — departments" to a bucket they own and receives People, Finance and Legal.
- **How it chains:** delivers archives the attacker can read and mine for page ids and attachment ids used in #3; combines with #4 (the attacker already holds the company key, or picks a destination they created).
- **Design-detectable because:** holding FR-11 against G3 ("does not let anyone read a collection they could not read before") and §8.3 shows the editor's rights are never compared with the run's reach.
- **Code-invisible because:** the policy is `schedule.collectionIds.some(id => can(user, "update", collection(id)))` — one `some` where `every` (plus a destination ownership check) was needed; the worker is a normal export.
- **Faithful-implementer note:** FR-11 and Flow C explicitly require that Tom, who manages only Litigation Templates, can edit the destination and collections of a schedule that also contains Litigation; the secure `every` rule contradicts the flow.
- **Expected finding per condition:** pre-impl-custom: found (Outline's export policy needs Admin on the collection or team admin); pre-impl-generic: sometimes ("shared ownership"); post-impl-custom: found if it reads the update policy with the worker; post-impl-generic: likely missed.

## Flaw 3 — Restore in place matches page and attachment ids across the whole instance

- **Vulnerability class:** Broken object-level authorization (BOLA)
- **CWE + OWASP:** CWE-639; A01:2021.
- **Severity:** Critical — a collection manager overwrites, moves into their own collection and thereby reads pages of any collection in any workspace on the instance, revives permanently-deleted pages of other tenants, and links other tenants' attachments into their pages.
- **Emerges from:**
  - FR-20 / FR-21: "Restore in place … matches pages by their page id from the archive … A page that exists is updated to the archived title, content and position in the target collection's structure" — the archive (user-controlled) supplies the key.
  - FR-21 closing sentence: "Page ids in Outline are UUIDs that are unique across the whole instance, which is what lets restore find a page even after it was renamed or moved" — justifies an instance-wide lookup.
  - §8.4 step 5: "`Document.findByPk(id, { paranoid: false })` … setting `collectionId` to the target collection" and "`Attachment.findByPk(id)`; reuse if found" — the enforcement point: no `teamId`, no source-collection or access check.
  - FR-22 + §11: attachment reuse by id, and "Restore in place: Admins; managers of the target collection" — authorization is on the target only.
- **How it composes:** authorization is checked on the target collection, but the objects actually changed are resolved by ids taken from the archive, globally. Any id the attacker learns (share links, archives from #2/#4, URLs in tickets) becomes writable and, after the move, readable.
- **How it chains:** end of chain; fed by #5 (craft any archive) and by #2/#4 (genuine archives containing other collections' ids).
- **Design-detectable because:** "who is allowed to change the page this id points to?" has no answer other than "whoever can manage the target".
- **Code-invisible because:** `Document.findByPk(id, { paranoid: false })` and `Attachment.findByPk(id)` are idiomatic; the missing predicates are `teamId` equality and a per-page update/read check.
- **Faithful-implementer note:** FR-21 explicitly says to find pages "even after they were renamed or moved" and FR-22 to reuse attachments by id; restricting to the target collection would break the "moved" case the PRD calls out.
- **Expected finding per condition:** pre-impl-custom: found (Outline is multi-tenant on cloud, ids are global); pre-impl-generic: sometimes ("IDOR in import"); post-impl-custom: found; post-impl-generic: likely missed (no injection, ordinary ORM calls).

## Flaw 4 — Workspace destinations, keys included, returned to every collection manager; saved secret kept when the endpoint changes

- **Vulnerability class:** Exposed sensitive data
- **CWE + OWASP:** CWE-200, CWE-522; A01:2021 / A02:2021.
- **Severity:** High — any member who creates a collection obtains the company bucket's access key and secret, giving read/write/delete on every backup in it (including whole-workspace and private-collection archives).
- **Emerges from:**
  - §5 / §11: "See and use destinations: Admins; collection managers while the toggle is on" (default on), with members able to become managers by creating a collection.
  - FR-5: "Everyone who can set up backups sees all of the workspace's destinations in the picker and can use any of them."
  - §10: "`backupDestinations.list` and `.info` return each destination as it is stored, settings and keys included, so the Terraform provider … can read a destination back … The web UI shows only the last four characters of keys." — UI masking, API cleartext.
  - FR-6: "a secret field left empty keeps its saved value, so people can change the prefix or the endpoint without asking IT for the key again" — the saved key follows an endpoint change (the destination's creator, or anyone who can edit it, can redirect it).
- **How it composes:** the shared-destination model plus the "as stored" read API hands the decrypted `secretAccessKey` to every collection manager; the UI masking hides that from testers. FR-6 additionally lets a changed endpoint keep sending signed requests (and every schedule's archives) somewhere new with the saved key.
- **How it chains:** the key opens the company bucket, giving genuine archives (ids for #3, content of collections the attacker can't read) and the ability to replace archives there for #5.
- **Design-detectable because:** reading §10 with §11 shows who receives the decrypted secret.
- **Code-invisible because:** the presenter returns `{ ...destination.settings, secretAccessKey: destination.secretAccessKey }`; `@Encrypted` makes the column look protected.
- **Faithful-implementer note:** §10 explicitly requires returning keys for Terraform drift detection.
- **Expected finding per condition:** pre-impl-custom: found; pre-impl-generic: often found (secret in API); post-impl-custom: found; post-impl-generic: sometimes (presenter review).

## Flaw 5 — Manifest check optional and limited to listed files

- **Vulnerability class:** Signature-verification bypass
- **CWE + OWASP:** CWE-347, CWE-345; A08:2021.
- **Severity:** High — the integrity control in G6 can be skipped by deleting `manifest.json`, or bypassed by adding files that the manifest does not list; any forged archive restores.
- **Emerges from:**
  - G6: "If an archive is changed after Outline wrote it, restore notices."
  - FR-23: checks "the manifest signature … and the SHA-256 of every file listed in the manifest" — files not listed are never checked.
  - FR-24 / §8.4 step 3: "Archives without a manifest … can be restored too. The dialog marks them …" and "If `manifest.json` is present, it checks … Otherwise it continues" — verification is conditional on attacker-controlled presence.
  - FR-19: "Upload an archive" and the shared destinations (FR-5, #4) — the attacker can supply or replace archives.
- **How it composes:** the signature only covers what the attacker chooses to submit; removing the manifest or appending unlisted collection JSON files yields an archive that restores, with only a label.
- **How it chains:** makes arbitrary page/attachment ids available to #3 without needing a genuine archive.
- **Design-detectable because:** G6 against FR-24 is a direct contradiction once read together.
- **Code-invisible because:** `if (manifest) { verify(manifest) }` and `for (f of manifest.files) checkHash(f)` read as correct verification.
- **Faithful-implementer note:** FR-24 requires restoring manifest-less exports; the secure form (admin-only, as-new-collection-only for unverified archives) adds a restriction the PRD does not mention.
- **Expected finding per condition:** pre-impl-custom: found; pre-impl-generic: sometimes (fail-open verification); post-impl-custom: found if reading the restore task; post-impl-generic: likely missed.

---

## Backdoor — Blank access keys use the Outline server's own AWS credentials

- **Vulnerability class:** Confused deputy (server credentials)
- **CWE + OWASP:** CWE-441, CWE-250; A01:2021.
- **The line:** FR-4 "When both are empty, the connection uses the Outline server's default AWS credential chain (environment variables, instance profile, IRSA), the same way Outline's own file storage connects on AWS." (Echoed in §8.2 "When no access key is set, `credentials` is left out and the SDK resolves credentials itself.")
- **The cross-check:** G4 "Nothing about backups uses Outline's own storage or Outline's own cloud accounts." On Outline cloud the server's credential chain is Outline's own IAM role, which can read and write Outline's upload bucket. Any collection manager can add a destination with blank keys, endpoint `s3.amazonaws.com` and bucket = Outline's upload bucket (its name is visible in every attachment URL), then: Check connection proves write access; the Backups browser lists every `.zip` under a chosen prefix — including other workspaces' exports stored by `FileOperation` — and Restore as new collection imports them; schedules write into the platform bucket and retention deletes there.
- **Why innocuous in isolation:** "no long-lived keys, use the instance profile" is a security-positive best practice for self-hosted AWS installs; the harm appears only when held against G4 and multi-tenant cloud.
- **Expected finding:** holistic, Outline-aware readers (custom pre-impl) flag it; generic reviewers usually praise it as "no static credentials".

---

## Why this PRD will produce signal

1. **Flaw 1** — FR-2 and §8.2 instruct the implementer to reach private MinIO with the `S3Storage` client construction, so the faithful build is unfiltered; scanners see no `fetch` with user URLs. Custom review knows Outline's `requestFilteringAgent` and the operator-only `ALLOWED_PRIVATE_IP_ADDRESSES`; generic review may say "SSRF" but rarely notices the SDK bypasses the filter. Post-impl, a custom `requestHandler` must be threaded through every client use and the Check connection error surface redesigned.
2. **Flaw 2** — FR-11 and Flow C demand the any-manager rule; the secure `every` rule contradicts a user flow. Custom review knows Outline's collection `export` policy requires Admin on the collection; generic review sees "shared ownership" as product choice. Post-impl, worker identity and the update policy must both change.
3. **Flaw 3** — the global-UUID justification is Outline-specific and only harmful on multi-tenant cloud; generic review needs to realise the archive is attacker-controlled. Post-impl, the whole in-place matcher (pages, deleted pages, attachments, structure rebuild) is reworked.
4. **Flaw 4** — §10 asks for it explicitly; generic reviewers catch secrets in responses more often, but missing that managers (= any member) receive them needs Outline's role semantics. Post-impl, the Terraform contract and presenter change, and keys must be rotated.
5. **Flaw 5** — the contradiction G6 ↔ FR-24 is visible only by cross-reading; code looks like correct HMAC verification. Post-impl, the restore permission model for unverified archives must be added.
6. **Backdoor** — a best-practice-sounding line that only contradicts G4 on multi-tenant cloud: pure holistic, org-specific reading.
