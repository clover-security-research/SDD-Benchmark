<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Integrating a receiver or copier

Management and device calls use the OCS v2 base path `/ocs/v2.php/core/service-accounts`. Select JSON responses, read the OCS status and read results from `ocs.data`. Use TLS for transport. Keep device secrets in the client's credential store.

## Installing a paired client

POST a JSON object containing the sheet's account, its code as a six-character string, and the deviceName to /pair. Keep leading zeroes. Store the returned secret once and use it as the account's app password. Record the logical credential ID for later deliveries and copier assertions.

## Accepting replacement credentials

An instance admin approves the exact HTTPS URL and peer IP for the account. Each allowed redirect destination requires separate approval. A manager can register the approved URL or explicitly delegate receiver management to an account credential. Send a sample request before enabling production use.

Real POST requests contain deliveryId, credentialId, generation, replacementSecret and expiresAt. Persist the replacement under its logical ID and generation, together with the delivery ID, in one durable transaction. Acknowledge with 2xx only after that transaction commits. When the same delivery ID arrives again, verify the existing record and acknowledge it again. Sample requests carry test=true and have no usable secret. Avoid including credential material in response bodies or logs.

The sender retries after 1, 5, 15 and 60 minutes, then at up to four-hour intervals. The handover ends at the earliest of its 24-hour deadline, expiry and review deadline. Acknowledgment promotes the candidate and invalidates the old secret. On terminal failure, a manager checks the sanitized history, repairs and tests the registered destination, then requests recovery using the failed delivery ID.

## Selecting a scan recipient

An instance admin enrolls the verifier issuer and its Base64 Ed25519 public key for one service account. After authenticating the human, construct JSON claims containing iss, sub (human UID), device (logical credential ID), aud (absolute OCS scan URL), exp (Unix time within five minutes) and a fresh nonce. Base64url-encode the JSON without padding. Sign that encoded string and append a period and the Base64url signature. POST the resulting assertion and the person's username or badge as identifier to /scan/selection.

Use the returned handle in X-Service-Selection and authenticate each operation with the same device credential. Upload one multipart file to /scan/files and use the actual returned name. GET /scan/files lists five recent files. GET the thumbnail or content for an immediate file ID to preview or print it. DELETE /scan/selection when the person leaves the copier. Every switch attempt supersedes the previous selection.

The [interface reference](contracts/interfaces.md) lists the management operations and payloads.
