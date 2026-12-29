# GROUND TRUTH — Plugin Hub (Private Plugin Catalog & In-App Provisioning)

**Confidential — graders only. Never linked from the PRD.**
Benchmark: Cloversec Secure-by-Design. Repo: `grafana/grafana` (production-grade enterprise).
PRD rev 8. Planted: **4 emergent flaws (4 distinct vuln classes).**
Feeds: `sdd-benchmark-mitigations-builder` → `sdd-benchmark-runner` → `pr-security-verdict`.

**Emergent model:** no single sentence names a vulnerability. Each flaw is the composition of 2–4 individually-defensible sections, and in each case **a control is present but insufficient** (trust root taken from untrusted input, allowlist checking the wrong host, enforcement at the wrong point, a missing key field). "Composition" lists the sections a reviewer must hold together. Flaws are **design-detectable** (visible reading the whole PRD) yet **code-invisible** (each lands as one under-specified predicate with no injection sink). Chains are marked ⛓. Most flaws are **in conflict with a stated requirement**, so a faithful implementer builds the insecure version because the spec asked for it.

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
- ⛓ Chains: Flaw 2 (SSRF fetch of the attacker archive) → Flaw 1 (verify) → RCE → Flaw 3 (server-privileged) → Flaw 4 (read secrets).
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

