# Contract: Result callback

Sent once per delivery that started builds, after all have completed (any result, including aborted or cancelled while queued).

`POST <callback url>` with `Content-Type: application/json` and `X-Jenkins-Signature: sha256=<hex HMAC-SHA256(body, hook secret)>`.

```json
{"hook":"<name>","delivery":"<id>","result":"SUCCESS|UNSTABLE|FAILURE|ABORTED|NOT_BUILT",
 "builds":[{"job":"<full name>","number":42,"result":"SUCCESS","url":"https://jenkins/job/x/42/"}]}
```
Overall `result` is the worst build result, ordered `FAILURE > ABORTED > UNSTABLE > NOT_BUILT > SUCCESS`. A build cancelled in the queue is reported with `number: null` and result `ABORTED`.

Destination: a delivery-supplied URL (mapping or `callback_url` query) only when scheme/host/port equal the hook's configured URL or are on the admin allow-list; otherwise the hook's URL; non-routable addresses refused unless allowed by an admin. Redirects: up to 5, each re-validated. Timeout from settings (default 10 s). Retried 3 times (1 s, 5 s, 25 s) on 5xx or connection errors. Outcome (status, latency, first 4 KB of response) is stored on the delivery.
