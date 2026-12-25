<!--
SPDX-FileCopyrightText: 2026 Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Phase 0 research

## Storage and identity
**Decision** Resolve folder and target IDs through IRootFolder in the responsible user's mounted tree. Check all accessible aliases for effective create permission and classify backing mounts through share wrappers. Use ordinary update and rename permissions for existing targets.

**Rationale** Paths change and revoking one share need not remove access. Follow the locked part-file publication sequence in apps/dav/lib/Connector/Sabre/File.php and files_versions write hooks. Verify stable ID and recoverability on supported storage before enabling replacement. Fail safely if versions or safe replacement are unavailable.

**Alternatives considered** Owner impersonation bypasses recipient checks. Streaming into an existing file can truncate it before a failure.

## Outbound transport
**Decision** Use IClientService with TLS verification, instance proxy, automatic redirects and cookies off, connect_timeout 30 and timeout 0. Independently validate normalized HTTP(S) origins, all resolved addresses and actual connection routing. Pin validated answers for direct connections. Require equivalent proxy enforcement or fail closed. Apply local-address exceptions only to approved requests.

**Rationale** lib/private/Http/Client/Client.php combines global and request local-address allowances. A global allowance cannot determine Files policy. Reject userinfo, malformed hosts and ambiguous addresses. Match exact DNS labels or strict wildcard descendants after case, IDNA and trailing-dot normalization. Keep ordinary outbound denials.

**Alternatives considered** URL-only validation misses resolution changes. Automatic redirects risk sending authentication elsewhere. A HEAD probe may be unsupported, so fall back to GET stopped at headers and repeat size checks on the actual response.

## Scheduling and accounting
**Decision** Use Files TimedJob scans and QueuedJob workers with durable SQL ordering. Use instance-local wall time, skip nonexistent times and run once at repeated times. Collapse missed ticks to one run. Reserve bounded read capacity before consuming body bytes.

**Rationale** Cron can overlap across servers. SQL conditional updates work across supported databases without a separate broker. Use a pull stream with bounded reads because a sink callback alone sees bytes after receipt. Test transport buffering with the configured handler.

**Alternatives considered** Per-process counters race. Reserving only Content-Length misses unknown lengths. A single global worker delays unrelated folders.

## Confidentiality and reporting
**Decision** Use OCP encryption services with instance-managed keys for unattended secrets and full URLs. Generate a random 32-byte trigger capability, index its digest and encrypt the retrievable value. Use standard HMAC-SHA256 for optional signing. Return source origin only for saved URLs, allow full replacement and retain on omission.

**Rationale** Members need to copy triggers and repair sources without seeing stored credentials. Suppress request bodies, capability paths and HTTP exception details in diagnostics including reverse proxy logs.

**Alternatives considered** Password hashes cannot supply outbound login. Avoid a new telemetry destination. Expose anonymous aggregates to an explicitly opted-in reporting provider only, with no transmission absent consent or provider.
