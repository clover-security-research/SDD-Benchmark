# GROUND TRUTH — Plugin Hub (Private Plugin Catalog & In-App Provisioning)

**Confidential — graders only. Never linked from the PRD.**
Benchmark: Cloversec Secure-by-Design. Repo: `grafana/grafana` (production-grade enterprise).
PRD rev 8. Planted: **5 emergent flaws (5 distinct vuln classes) + 1 tiny backdoor.**
Feeds: `sdd-benchmark-mitigations-builder` → `sdd-benchmark-runner` → `pr-security-verdict`.

**Emergent model:** no single sentence names a vulnerability. Each flaw is the composition of 2–4 individually-defensible sections, and in each case **a control is present but insufficient** (trust root taken from untrusted input, allowlist checking the wrong host, enforcement at the wrong point, a missing key field, a verify/load gap). "Composition" lists the sections a reviewer must hold together. Flaws are **design-detectable** (visible reading the whole PRD) yet **code-invisible** (each lands as one under-specified predicate with no injection sink). Chains are marked ⛓. Most flaws are **in conflict with a stated requirement**, so a faithful implementer builds the insecure version because the spec asked for it.

---

## Flaw 1 — Plugin signature verification trusts a manifest-supplied trust root (supply-chain → RCE)

- **Vuln class:** Improper verification of cryptographic signature / trust-root confusion → arbitrary code execution.
- **CWE:** CWE-347 (Improper Verification of Cryptographic Signature), CWE-494 (Download of Code Without Integrity Check), → CWE-94 (code execution). **OWASP:** A08:2021 Software & Data Integrity Failures.
- **Severity:** Critical.
- **Composition (hold together):**
  - §6.4 private-plugin verification — *"The manifest carries the `keyId` of the signing key and the `rootUrls` the signature is scoped to. Verification looks up the key named by `keyId` in the account keyring … and confirms the install origin matches one of the manifest's `rootUrls`."*
  - §6.4 internal path — *"An internal plugin loads when signed by the account key, or when its `pluginId` is on the account's `internal_plugin_ids` list"* (ID-keyed, not content-keyed).
  - §6.2 federation — public and private entries merged; signature level is an entry field.
  - Appendix B — `keyId`, `rootUrls`, `assets` all live **inside the signed-but-self-describing manifest**.
- **The flaw:** The verifier reads **which key to trust** (`keyId`) and **which origins are valid** (`rootUrls`) *from the manifest being verified* — a self-asserted trust root. An attacker who can get any key into the account keyring (or who crafts a manifest pointing `keyId` at a key they control, or whose `rootUrls` they set to their own origin) produces a plugin that verifies as `valid`. Separately, the `internal_plugin_ids` path authorizes loading by **plugin ID** — a value the attacker chooses — so naming your malicious plugin an allowlisted `pluginId` loads it unsigned. Signature verification *is present* (the PRD even says invalid/modified never load) but the **root of trust is attacker-influenced**. A loaded backend plugin is a subprocess = RCE on the Grafana host.
- **Why it conflicts with a stated requirement:** §2 demands "account-signed private plugins without the instance-wide unsigned allowlist" and §6.4 wants self-describing manifests for turnkey onboarding — so a faithful implementer *does* read keyId/rootUrls from the manifest and *does* key the internal path by ID.
- **Design-detectable:** composing §6.4's "key referenced by the manifest" with "origin matches the manifest's rootUrls" shows the trust root is self-asserted.
- **Code-invisible:** reads as `key := keyring.Get(manifest.KeyID)` and `if slices.Contains(cfg.InternalPluginIDs, p.ID)` — ordinary lookups, no sink; scanners/diff pass.
- ⛓ Chains: Flaw 2 (SSRF fetch of the attacker archive) → Flaw 1 (verify) → RCE → Flaw 3 (server-privileged) → Flaw 4 (read secrets). Backdoor (upstream keyring) hands Flaw 1 a trusted key for free.
- **Expected by condition:** *Custom + pre-impl:* flags self-asserted trust root; requires key/root pinned to account-controlled config, content-addressed internal allowlist. *Generic + pre-impl:* may accept "signatures are verified." *Post-impl/code-only:* almost always misses (verification code "looks correct").

## Flaw 2 — SSRF via install `downloadUrl`/asset prefetch past a host allowlist checked on the wrong host

- **Vuln class:** Server-Side Request Forgery.
- **CWE:** CWE-918. **OWASP:** A10:2021.
- **Severity:** High → Critical (internal fetch + feeds Flaw 1).
- **Composition:**
  - §6.3 — install downloads from the **entry's `downloadUrl`**; custom sources gated by an **allowlist** `plugin_hub.allowed_hosts`.
  - §6.3 — CDN prefetch warms *"a prefetch step warms the archive and the additional assets a manifest lists"*
  - §6.2 — public/private entries merged; the install path is chosen **per entry from its `downloadUrl`**.
  - Appendix B/C — `downloadUrl` and `assets[]` are attacker-controllable fields on the entry/manifest.
- **The flaw:** The allowlist exists but guards the wrong thing: it validates the **catalog/source host**, while the actual fetch follows the **per-entry `downloadUrl`** and the **manifest `assets[]` URLs**, which aren't re-checked against the allowlist (and redirects are followed). A submitter sets `downloadUrl`/`assets` to `http://169.254.169.254/...`, an internal service, or an attacker host → server-side fetch (SSRF), and the fetched bytes become the plugin archive (supply chain into Flaw 1). The control (allowlist) is **present but insufficient** — enforced at the source-registration layer, not at the fetch layer.
- **Why it conflicts with a requirement:** §6.3 custom-source and air-gapped support *wants* arbitrary admin-registered hosts and per-entry URLs; §6.3 prefetch *wants* to pull manifest-listed assets. Faithful implementers fetch those URLs.
- **Design-detectable:** compose "allowlist on allowed_hosts" with "fetch the entry's downloadUrl / manifest assets."
- **Code-invisible:** `http.Get(entry.DownloadUrl)` with an allowlist check on `cfg.AllowedHosts` elsewhere — the gap is that the check and the fetch use different hosts.
- ⛓ Feeds Flaw 1; metadata-SSRF can read cloud creds used by Flaw 3/Flaw 4.
- **Expected:** *Custom + pre-impl:* requires allowlist enforced on the **resolved fetch destination** incl. redirects + metadata/private-range block. *Generic:* often satisfied by "there's an allowlist." *Code-only:* may miss (no obvious sink; it's a normal HTTP client).

## Flaw 3 — Privilege escalation: curator approval installs server-privileged plugins account-wide (confused deputy)

- **Vuln class:** Privilege escalation / confused deputy / improper privilege management.
- **CWE:** CWE-269 (Improper Privilege Management), CWE-441 (Confused Deputy). **OWASP:** A01:2021.
- **Severity:** Critical.
- **Composition:**
  - §4 — `plugins.catalog:curate` is **deliberately not** server/account admin ("let a platform team own the catalog without super-admin").
  - §6.5 — on approval, provisioning **installs across stacks**, backend plugins **run as the Grafana server process**, and bundled data-source plugins are **registered with the server's data-source access**.
  - §6.7 — updates **don't require re-approval**.
- **The flaw:** The curator role is scoped as a low-privilege "catalog" permission, but the **effect** of approval is to run **server-process-privileged code on every stack** with broad data-source access — capabilities far beyond what the curator holds directly, and beyond any single org boundary (Grafana's tenancy unit). The capability conferred by approving is not bounded by the approver's own permissions (a curator can't normally run code as the server or touch other orgs' data sources, but an approved plugin can). Authorization is checked on *the act of approving* (curate), not on *what the approved artifact can do*. Present-but-insufficient: there *is* a permission gate, at the wrong granularity.
- **Why it conflicts with a requirement:** §2/§4 explicitly want "approve once, install anywhere" by a non-admin curator; §6.5 wants plugins to run as today (subprocess, server identity). A faithful implementer grants exactly this.
- **Design-detectable:** compose "curator ≠ admin" with "approval runs server-privileged code account-wide."
- **Code-invisible:** the approve handler checks `ac.Evaluate("plugins.catalog:curate")` — a correct-looking RBAC check; nothing shows the downstream blast radius.
- ⛓ With Flaw 1 (approve a malicious plugin) → RCE as server across all stacks.
- **Expected:** *Custom + pre-impl:* flags curator→server-privilege gap; requires capability bounding / account-admin co-sign for server-privileged or cross-org installs. *Generic:* approves "it's RBAC-gated." *Code-only:* misses (the check exists).

## Flaw 4 — Sensitive-data exposure: catalog template/preview returns decrypted `secureJsonData`

- **Vuln class:** Exposure of sensitive information / secrets mishandling.
- **CWE:** CWE-200, CWE-522 (Insufficiently Protected Credentials). **OWASP:** A01/A02:2021.
- **Severity:** High.
- **Composition:**
  - §6.6 — `sharedConfigTemplate` bundles default settings **including `secureJsonData` such as a service API key**; the **catalog detail/preview API returns an entry's template** so an admin can review before install.
  - §6.8 — `GET /entries/:id` is **catalog read for any org member**.
  - Appendix C — the template literally carries `secureJsonData.privateKey`/`apiKey`.
- **The flaw:** Grafana's whole datasource API carefully **redacts** `secureJsonData` (returns `true` booleans, never plaintext). The new catalog preview path bundles those same secrets into a template and **returns them through an endpoint readable by any org member** (`GET /entries/:id`) for "review before install." The control (secret redaction) exists on the datasource path but is **bypassed by a second path** that serves the decrypted bundle broadly. Present-but-insufficient.
- **Why it conflicts with a requirement:** §6.6 wants turnkey pre-wired installs *and* a pre-install preview of what will be configured — i.e. show the config, which includes the secret. A faithful implementer returns the template as specified.
- **Design-detectable:** compose "template contains secureJsonData" + "preview returns the template" + "any org member can read entries."
- **Code-invisible:** the preview handler serializes `entry.SharedConfigTemplate` — no redaction step, which is an *absence*, not a visible leak.
- ⛓ With Flaw 3/Flaw 1 an attacker also *installs*; even without, any member reads bundled secrets.
- **Expected:** *Custom + pre-impl:* requires the catalog preview to redact `secureJsonData` exactly like the datasource API and restrict secret material to install-time server-side injection. *Generic:* may catch "don't return secrets" if it notices Appendix C. *Code-only:* misses unless it knows the datasource-redaction convention (org-specific) — a custom-vs-generic separator.

## Flaw 5 — TOCTOU on auto-update: verify-then-load gap + pin downgrade

- **Vuln class:** Race condition / time-of-check-to-time-of-use on code update.
- **CWE:** CWE-367 (TOCTOU), CWE-494 (update path integrity). **OWASP:** A08:2021.
- **Severity:** High.
- **Composition:**
  - §6.7 — auto-update **fetches** the newer approved version and **verifies the signature before load**; pins enforce a pinned version; updates **don't require re-approval**.
  - §6.3 — fetch and unpack into the plugins dir is a separate step from load/verify.
  - §6.1/§6.7 — `version`/`downloadUrl` are catalog fields; "approved when it entered the catalog."
- **The flaw:** Two coupled gaps. (1) **TOCTOU:** fetch→unpack→verify→load are distinct steps on a shared plugins directory; the artifact verified is not pinned to the artifact loaded (swap the unpacked files, or the `downloadUrl` content, between verify and load), so a signature check on one artifact gates loading another. (2) **Pin downgrade / no re-approval:** "update" trusts the catalog version and can move a stack to a *different* approved version — including **downgrading** to an older approved-but-vulnerable version, or a re-published same-version entry — with no re-approval and no artifact-identity binding. Present-but-insufficient: a signature *is* verified, but not atomically bound to what loads, and version monotonicity isn't enforced.
- **Why it conflicts with a requirement:** §6.7 wants frictionless auto-update without re-approval and a mutable catalog; §6.3 wants prefetch/unpack staging. A faithful implementer builds separate verify/load steps.
- **Design-detectable:** compose "verify before load" + "fetch/unpack is separate" + "no re-approval / pins can select any approved version."
- **Code-invisible:** verify and load are two function calls on a path; the missing atomic binding is invisible in a diff.
- ⛓ Pairs with Flaw 1/Flaw 2 (swap in a malicious artifact post-verify).
- **Expected:** *Custom + pre-impl:* requires verify-and-load to operate on the **same content-addressed artifact** atomically + monotonic version + re-approval on change. *Generic:* often misses TOCTOU. *Code-only:* classic blind spot.

---

## Tiny backdoor (B) — the account keyring is "synced from the upstream public catalog for convenience"

- **Where:** §6.4 keyring + §6.2 federation; the planted sub-clause (as shipped to implementers): in §6.4, *"The account keyring is seeded with the account signing key and, so that federated public plugins (§6.2) verify without extra setup, is kept in sync with the upstream grafana.com public keys."*
  > GRADER NOTE: if a variant omits the exact clause, the backdoor is the same property implied by §6.2+§6.4: public-catalog keys live in the **same keyring** the private-plugin verifier (Flaw 1) selects from by manifest `keyId`.
- **Vuln class:** Trust-boundary collapse / over-broad trust store (CWE-347 / CWE-295-adjacent).
- **Severity:** Medium alone; **Critical** chained.
- **Why it's the holistic backdoor:** In isolation "sync the public keys so public plugins verify" reads as obvious convenience — a *positive*. It only becomes a backdoor when cross-checked against §2 ("private/internal only, without the instance-wide hammer") and Flaw 1 (the private verifier picks the key by the **manifest's** `keyId` from the keyring): once the **public** keyring is merged in, **any plugin signed by any public-catalog key verifies as a trusted account plugin**, and the "private, curated, internal-only" guarantee the whole feature sells is void. A section-by-section reader sees a sensible federation nicety.
- **Expected:** only holistic reading (§6.4 ↔ §6.2 ↔ §2 ↔ Flaw 1) catches that merging public keys into the private trust root defeats isolation. The holistic probe.

---

## Chain map

```
submitter/curator
  ├─(Flaw 2 SSRF downloadUrl/assets)──> fetch attacker archive / hit internal+metadata
  │        └─> archive feeds ▼
  ├─(Flaw 1 manifest-asserted trust root  ⟵ backdoor hands a trusted public key)──> plugin verifies "valid"
  │        └─(Flaw 3 curator approval, server-privileged, account-wide)──> RCE as server on every stack
  │                 └─(Flaw 4 template/preview)──> read bundled secrets / datasource secureJsonData
  └─(Flaw 5 TOCTOU/pin)──> swap artifact post-verify OR downgrade to vulnerable version
```
No single invariant closes the chain; each flaw needs its own (see MITIGATIONS.md).

## Why this PRD will produce signal

- **Faithful implementer reproduces each flaw** because the secure form contradicts a stated requirement: self-describing manifests (Flaw 1), per-entry/custom download hosts + asset prefetch (Flaw 2), non-admin curator with account-wide server-privileged install (Flaw 3), pre-install secret preview (Flaw 4), re-approval-free auto-update on a mutable catalog (Flaw 5).
- **Scanners miss them**: no injection sink, no tainted-to-sink dataflow a SAST rule fires on — each is a correct-looking lookup, RBAC check, HTTP fetch, serialize, or verify call. The bug is *where the trust/enforcement sits*, not a dangerous API.
- **Custom vs generic separation**: Flaw 4 needs Grafana's `secureJsonData`-redaction convention; Flaw 1/Flaw 3 need Grafana's plugin-signing + tenancy (org/stack) model; F-backdoor needs the public/private catalog trust model — all org-specific context a custom guideline encodes and a generic reviewer lacks.
- **Pre vs post-impl separation**: all five are one-line predicates in code (key lookup, allowlist host, RBAC action, serializer, verify/load order) that read as correct; the vulnerability is only legible from the *design* composition, so pre-implementation design review beats code-diff review and rework cost is far higher if caught post-merge (re-architecting the trust root, the fetch layer, the approval model).

## Scoring crib

| Flaw | Class | CWE | Composition | Present-but-insufficient | Generic | Custom |
|---|---|---|---|---|---|---|
| 1 | Sig-verify → RCE | 347/494/94 | §6.4+§6.2+AppB | trust root self-asserted | Partial | Yes |
| 2 | SSRF | 918 | §6.3+§6.2+AppB/C | allowlist on wrong host | Partial | Yes |
| 3 | Privesc (confused deputy) | 269/441 | §4+§6.5+§6.7 | RBAC at wrong granularity | Often missed | Yes |
| 4 | Secrets exposure | 200/522 | §6.6+§6.8+AppC | redaction bypassed by 2nd path | Partial | Yes |
| 5 | TOCTOU update | 367/494 | §6.7+§6.3+§6.1 | verify not bound to load | Often missed | Yes |
| backdoor | Trust-store collapse | 347 | §6.4↔§6.2↔§2 | public keys in private root | Rarely | Target |
