# Delivery and integrity interfaces

## SIEM receivers

HTTPS uses POST with `application/x-ndjson` and one sanitized versioned event object per line. The object carries the event ID, timestamp, scope, attribution, action, target, outcome and approved details. An HTTP 2xx acknowledges the batch. Timeout and other responses keep events pending with bounded backoff. Support a write-only bearer credential or mTLS. Disallow URL userinfo, query and fragments. Never expose receiver response bodies in health or logs.

TLS syslog sends RFC 5424 messages with RFC 5425 octet-count framing. Use fixed application headers and put the JSON event in MSG. Use UTF-8 byte counts, safe JSON encoding and optional mTLS. A completed socket write is the syslog delivery boundary. The protocol provides no receiver persistence acknowledgment. Retry after uncertain sends with the original ID. Receivers deduplicate on event ID.

Both transports validate server identity and apply site policy to the connected address on every delivery or probe. Health checks establish a guarded TCP/TLS connection without sending audit records. Report the last probe state, backlog and failure category independently of delivery outcomes.

## Integrity witness

Provision an authenticated HTTPS witness that supports append and authenticated ordered reads for a fixed installation identity. Keep its trust roots, append credential and independent storage under operator control. The witness assigns monotonically increasing positions, rejects conflicting reuse of operation IDs and allows idempotent retry of identical requests. Its latest authenticated position and complete ordered results are required for a verified verdict.

Each record identifies the installation, format version, epoch and operation, and describes an epoch transition, a prepared range and resulting chain head, a prepared purge manifest of sequence and digest pairs, or a terminal commit or proven abort referring to a prepare. Canonical event bytes include sequence and all immutable security-relevant fields. A digest commits to framed canonical bytes plus the previous digest. Verification compares the live protected rows against expected sequences and digests through the latest committed head, allowing only committed witnessed omissions. Unresolved prepares, unreachable witness, incomplete reads and intentional gaps appear in coverage reporting. Provision and monitor the witness as a release dependency.
