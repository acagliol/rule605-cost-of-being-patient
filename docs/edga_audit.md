# EDGA Rule 605 download audit

Audit date: 27 November 2026. The page checked is `https://www.cboe.com/markets/us/equities/regulation/605/edga`.

## Page

The page states: "Cboe has identified an issue affecting the accuracy of the Rule 605 reports for August, September, and October 2026, and has removed these reports from this page. Users who previously downloaded these reports should not rely on them. Cboe is working to correct the issue and will update this notice when the corrected reports are posted."

The embedded `zipManifest` for this venue lists `EDGJ201807.zip` through `EDGJ202607.zip`. It contains no `EDGJ202608.zip` and no `EDGJ202609.zip`. The visible 2026 table stops at July. Every listed file uses the same CDN path:

`https://cdn.cboe.com/resources/us/equities/regulation/605/edga/EDGJYYYYMM.zip`

The July file at that path, `EDGJ202607.zip`, returns HTTP 200, `Content-Type: application/zip`, `Content-Length: 1265914`. August and September were requested at the same path. Nothing was saved under `data/raw/rule605/edga/`.

## Download errors

`GET https://cdn.cboe.com/resources/us/equities/regulation/605/edga/EDGJ202608.zip` on 27 November 2026 at 22:00:54 GMT:

```
HTTP/1.1 403 Forbidden
Content-Type: application/xml
```

```xml
<?xml version="1.0" encoding="UTF-8"?>
<Error><Code>AccessDenied</Code><Message>Access Denied</Message><RequestId>8YQD31X6DM32P6TD</RequestId><HostId>h2Vqq4I3Hr+yejL20uDmerM8wzDqKNIn6unwjnUdYfVNaeHtsbmMrebBEq1mwy003oP8TckFXF0GYovwQexKJtHMUjYLgP/6</HostId></Error>
```

`GET https://cdn.cboe.com/resources/us/equities/regulation/605/edga/EDGJ202609.zip` on 27 November 2026 at 22:00:55 GMT:

```
HTTP/1.1 403 Forbidden
Content-Type: application/xml
```

```xml
<?xml version="1.0" encoding="UTF-8"?>
<Error><Code>AccessDenied</Code><Message>Access Denied</Message><RequestId>5D6VD7MWEFYQJAYM</RequestId><HostId>oQxye3KTMt8287TZ1035y0J7qL2K8T/xwaJ8HM8rHUvPHZoFX3qiRP3eMz7QYjMG+tDZcM+/deS4UbJ27CrSbM+Uk6xGopyI</HostId></Error>
```

There is no file header. The response is an S3/CloudFront access-denied document, not a zip and not a pipe-delimited report.

## Verdict

File format: download failed. August and September 2026 are not available as revised 55-field pipe-delimited EDGA detailed reports.

The four round-lot rates, both months pooled, are unobserved for `LYNYN` and `LNNNN`: executed share, cancelled share, residual share, and the LNNNN executed-over-covered rate that would be compared with 0.10. The still-open residual cannot be classified as near zero or near one. No comparison table was written.
