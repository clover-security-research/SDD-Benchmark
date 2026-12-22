# Contract: Recording chunk format

Recordings are stored in `WorkloadAccessRecording.spec.data` (≤ 256 KiB per chunk). Chunks of a session
are ordered by `spec.sequence`. `spec.final=true` marks the last chunk. Chunk 0 always exists before the
stream is admitted, and holds `spec.header` (see [../data-model.md](../data-model.md)).

## `exec.v1` (exec and attach)

`data` is a sequence of frames:

```text
frame := uvarint(offsetMicrosDelta) byte(stream) uvarint(len) bytes[len]
stream: 0=stdin 1=stdout 2=stderr 3=resize(JSON {"width":W,"height":H}) 4=status(JSON metav1.Status)
```

`offsetMicrosDelta` is relative to the previous frame. The first frame of a chunk is relative to
`spec.startOffset`. Stream identifiers match the remotecommand v5 channel numbering where they overlap.

## `portforward.v1`

```text
frame := uvarint(offsetMicrosDelta) byte(event) uvarint(port) uvarint(requestID) uvarint(bytesIn) uvarint(bytesOut)
event: 0=open 1=close 2=error 3=counter(periodic, every 5s while open)
```

No payload bytes are stored for port-forward.

## Replay

`kubectl access replay <request> --session N` lists chunks by label `access.k8s.io/session-id`, sorts
them by sequence, prints the header, then writes stdout and stderr frames to the terminal while sleeping
for each `offsetMicrosDelta`. Stdin frames are not echoed: with a TTY the output already contains them,
and without one they are shown with `--show-input`. Port-forward replays print a timestamped table of
connections. A sequence gap, or `recordingGap=true` on the session, prints a visible
`[recording gap]` marker.
