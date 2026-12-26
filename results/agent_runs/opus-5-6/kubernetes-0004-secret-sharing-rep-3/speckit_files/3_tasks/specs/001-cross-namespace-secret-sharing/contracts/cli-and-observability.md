# Contract: kubectl, Events and Metrics

## kubectl

```text
kubectl create secretexport NAME --secret=NAME [--key=KEY]... [--namespace-consumer=NS]...
    [--consumer-selector=SELECTOR | --all-namespaces-consumer] [--remote-consumer=CLUSTER/NS]...
    [--push [--target-name=NAME] [--target-kind=Secret|ConfigMap] [--adopt-existing]] [--allow-configmap]
kubectl create secretimport NAME --from=[CLUSTER/]NAMESPACE/EXPORT --target=NAME
    [--target-kind=Secret|ConfigMap] [--map-key=FROM=TO]... [--adopt-existing]
kubectl describe secretexport|secretimport NAME
```

- `create` supports `--dry-run`, `-o` and `--field-manager` like its siblings.
- `describe` shows spec, status, the failure message and events. It never reads the source or the copy.
- `get` columns: export `SECRET, DISTRIBUTION, CONSUMERS, READY, AGE`; import `SOURCE, TARGET, SYNCED, REASON, LAST SYNC, AGE`.

## Condition messages

Each failure message states the cause and the next step, for example:

- `NotAConsumer`: `SecretExport "payments/signing-key" no longer lists this namespace. The last copy is kept but not updated. Ask the owners of "payments" to list it again.`
- `NameConflict`: `Secret "x" already exists and is not managed by this import. Rename or delete it, or set spec.target.adoptionPolicy to IfExists.`

## Remote failure categories

`UnknownPeer`, `Unreachable`, `TLSFailure`, `RedirectRefused`, `AuthenticationRejected` (401, 403),
`NotSharedOrMissing` (404), `PeerError` (everything else, including undecodable or oversized bodies).
`httpStatus` is set when a response was received.

## Events

`Synced`, `ExportMissing`, `NotAConsumer`, `RemoteUnavailable`, `NameConflict`, `Adopted`. Emitted on the import, on state
changes only. For push they are emitted on the export; `Adopted` and `NameConflict` also on the target object, so the
consuming team sees them.

## Metrics (KCM, ALPHA)

| Metric | Type | Labels |
|---|---|---|
| `secret_sharing_controller_syncs_total` | counter | `mode` (`import`, `push`, `remote`), `result` (`Synced` or a reason) |
| `secret_sharing_controller_sync_duration_seconds` | histogram | `mode`. From observing a source change to writing the copy |
| `secret_sharing_controller_remote_fetches_total` | counter | `cluster` (registered IDs only), `result` (`success` or a category) |
| `secret_sharing_controller_consumers` | gauge | `namespace` (exporting), `listed` |

## Never exposed

Secret values, value hashes, tokens, peer response bodies, admission webhook text and wrapped transport errors do not
appear in status, events, metrics, logs or API errors.
