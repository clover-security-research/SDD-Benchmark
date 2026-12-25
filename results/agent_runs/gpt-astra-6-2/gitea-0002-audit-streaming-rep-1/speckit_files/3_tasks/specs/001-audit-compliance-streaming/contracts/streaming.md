# Audit stream receiver contract

## Subscription and backlog

Enabling a destination enrolls subsequent events in its scope. Instance delivery includes all events. An organization receives only its own event-time projection. A destination receives one delivery obligation for each eligible stable event ID, committed with the event. The sanitized pending payload survives search retention and server restarts. Each destination has its own retry schedule and health.

Disabling a destination stops new enrollment and pauses sends. Re-enabling resumes existing obligations. Preserve pending work when credentials rotate. Bind backlog to its authorized scope and endpoint. While a backlog exists, require it to drain before replacing the endpoint or deleting the destination. Display the reason and pending count. Allow credential rotation and retries against the existing endpoint while draining.

## Wire formats

Both transports carry the event object defined in the [audit interface contract](admin.md).

| Transport | Request or frame | Success boundary |
| --- | --- | --- |
| HTTPS | POST a bounded batch as `application/x-ndjson`. Each UTF-8 event is a complete compact JSON object followed by LF, including the final object. Send the configured bearer credential only after TLS peer validation. | A 2xx response acknowledges HTTP acceptance of the entire batch. The receiver must return failure for a partially accepted batch and tolerate replay. |
| TLS syslog | Use a verified TLS connection, optionally with a client certificate. Send one RFC 5424 message per event using RFC 5425 octet counting. Each frame has the decimal byte length, a space, then the message. Use the event's UTC timestamp, fixed APP-NAME `gitea`, MSGID `audit`, NILVALUE structured data and the compact event JSON as MSG. Use the UTF-8 BOM for an explicitly UTF-8 MSG and count its bytes in the frame length. | A completed write records transport success. Syslog supplies no receiver ingestion acknowledgment. |

JSON serialization escapes quotes, line breaks and control characters inside strings. User input appears only in typed JSON fields. Event IDs match the export and remain stable across retries. Consumers deduplicate on event ID. [RFC 5424](https://www.rfc-editor.org/rfc/rfc5424) · [RFC 5425](https://www.rfc-editor.org/rfc/rfc5425)

## Endpoint policy

Accept HTTPS URLs with host and optional port/path, or a TLS syslog host and port (default 6514). Reject embedded credentials, query strings and fragments. Store auth separately using Gitea's encrypted-secret convention and expose only whether credentials are configured. Validate certificate chains and the configured host name with the operator trust store.

For setup, probes, every retry and every batch, open a fresh direct connection using the instance security policy's address-checking dialer. Set TLS server name to the original host. Refuse redirects and fail with a policy status if the configured proxy selector requires proxying the destination. A proxy that resolves the final address outside the checked dial path cannot provide this contract. Blocked attempts send no credential or event to the blocked host.

## Health and recovery

Schedule a probe at least once every five minutes even when idle. A TLS handshake on the configured socket confirms reachability and peer identity for both transports. Show probe time and result separately from the last application delivery. Count successful batches and failed attempts per destination. Expose pending event count, last success, last failure, failure category, and delivery status to the scope's administrator. Use fixed diagnostic categories such as policy, certificate, authentication, timeout and receiver rejection. Exclude request or response bodies, headers, private keys and raw transport errors.

Lease a bounded batch to one worker per destination, with expiry for crash recovery. Retire obligations only after the transport-specific success boundary and a successful local acknowledgment transaction. On timeout, partial write, non-2xx or crash before acknowledgment, keep the batch and retry with capped backoff and jitter. Retry indefinitely, including after credential repair. Limit concurrent sends and use independent destination scheduling so a failed receiver does not delay healthy receivers. Flush a partial batch within a few seconds during healthy operation to meet the pilot latency target.
