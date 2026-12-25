# Callback payload

`POST <callback-url>`, `Content-Type: application/json`, sent once when all builds of a delivery finish:

```json
{"hook":"<name>","delivery":"<id>","builds":[{"job":"folder/job","number":12,"result":"SUCCESS","url":"https://jenkins/job/folder/job/job/12/"}],"result":"SUCCESS"}
```
`result` is the worst of the builds (`ABORTED` < `FAILURE` ordering per `Result.isWorseThan`). Policy: http/https only, destination rules from admin settings checked at every redirect, proxy settings honored, timeout from settings, 3 retries with back-off on 5xx or connection error. Stored: status, latency, first 4 KB of response.
