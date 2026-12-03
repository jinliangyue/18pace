#!/usr/bin/env python3
"""Pull Search Console + GA4 aggregates into data/metrics.json.

Why this runs in GitHub Actions and not on the maintainer's laptop:
googleapis.com is unreachable from that machine, so the pull has to happen
somewhere with an unrestricted route to Google. The runner is that somewhere.

Env:
  GSC_SA_JSON      service-account key, whole JSON on one line
  GA4_PROPERTY_ID  numeric GA4 property id (Admin > Property settings)

Usage:
  python3 scripts/pull_metrics.py            # real pull, writes data/metrics.json
  python3 scripts/pull_metrics.py --sample   # no network, shape check only
"""

import json
import os
import sys
from datetime import date, timedelta

OUT = "data/metrics.json"

# The property can be registered either way; try both before giving up.
GSC_SITES = ["sc-domain:18pace.com", "https://18pace.com/"]
SCOPES = [
    "https://www.googleapis.com/auth/webmasters.readonly",
    "https://www.googleapis.com/auth/analytics.readonly",
]


def access_token():
    import google.auth.transport.requests as gt
    from google.oauth2 import service_account

    info = json.loads(os.environ["GSC_SA_JSON"])
    creds = service_account.Credentials.from_service_account_info(info, scopes=SCOPES)
    creds.refresh(gt.Request())
    return creds.token


def post(url, token, payload):
    import requests

    r = requests.post(
        url, headers={"Authorization": f"Bearer {token}"}, json=payload, timeout=90
    )
    r.raise_for_status()
    return r.json()


def gsc_report(token, site, payload):
    from urllib.parse import quote

    url = (
        "https://searchconsole.googleapis.com/webmasters/v3/sites/"
        f"{quote(site, safe='')}/searchAnalytics/query"
    )
    return post(url, token, payload)


def pull_gsc(token):
    end = date.today() - timedelta(days=3)  # GSC data lags ~3 days
    start = end - timedelta(days=27)
    window = {"start": start.isoformat(), "end": end.isoformat()}

    base = {"startDate": window["start"], "endDate": window["end"], "dataState": "all"}
    last = None
    for site in GSC_SITES:
        try:
            daily = gsc_report(token, site, dict(base, dimensions=["date"], rowLimit=40))
            break
        except Exception as e:  # 404 = that property form is not registered
            last = e
    else:
        raise RuntimeError(f"no Search Console property matched {GSC_SITES}: {last}")

    def rows(payload):
        data = gsc_report(token, site, dict(base, **payload))
        return [
            {
                "key": r["keys"][0],
                "clicks": r.get("clicks", 0),
                "impressions": r.get("impressions", 0),
                "ctr": round(r.get("ctr", 0), 4),
                "position": round(r.get("position", 0), 1),
            }
            for r in data.get("rows", [])
        ]

    return {
        "site": site,
        "window": window,
        "daily": rows({"dimensions": ["date"], "rowLimit": 40}),
        "queries": rows({"dimensions": ["query"], "rowLimit": 50}),
        "pages": rows({"dimensions": ["page"], "rowLimit": 50}),
    }


def pull_ga4(token):
    prop = os.environ.get("GA4_PROPERTY_ID", "").strip()
    if not prop:
        return {"skipped": "GA4_PROPERTY_ID not set"}

    url = f"https://analyticsdata.googleapis.com/v1beta/properties/{prop}:runReport"
    rng = [{"startDate": "28daysAgo", "endDate": "today"}]

    pages = post(
        url,
        token,
        {
            "dateRanges": rng,
            "dimensions": [{"name": "pagePath"}, {"name": "sessionDefaultChannelGroup"}],
            "metrics": [{"name": "screenPageViews"}, {"name": "sessions"}],
            "limit": 50,
            "orderBys": [{"metric": {"metricName": "screenPageViews"}, "desc": True}],
        },
    )
    events = post(
        url,
        token,
        {
            "dateRanges": rng,
            "dimensions": [{"name": "eventName"}],
            "metrics": [{"name": "eventCount"}],
            "limit": 40,
            "orderBys": [{"metric": {"metricName": "eventCount"}, "desc": True}],
        },
    )

    return {
        "pages": [
            {
                "path": r["dimensionValues"][0]["value"],
                "channel": r["dimensionValues"][1]["value"],
                "views": int(r["metricValues"][0]["value"]),
                "sessions": int(r["metricValues"][1]["value"]),
            }
            for r in pages.get("rows", [])
        ],
        "events": [
            {"event": r["dimensionValues"][0]["value"], "count": int(r["metricValues"][0]["value"])}
            for r in events.get("rows", [])
        ],
    }


def summarise(out):
    lines = [f"window {out['gsc']['window']['start']} -> {out['gsc']['window']['end']}",
             f"property {out['gsc']['site']}"]
    clicks = sum(d["clicks"] for d in out["gsc"]["daily"])
    impr = sum(d["impressions"] for d in out["gsc"]["daily"])
    lines.append(f"clicks {clicks:.0f} | impressions {impr:.0f}")
    for q in out["gsc"]["queries"][:5]:
        lines.append(f"  query {q['key']!r:40} impr {q['impressions']:.0f} pos {q['position']}")
    ga = out.get("ga4", {})
    if "pages" in ga:
        lines.append(f"ga4 views {sum(p['views'] for p in ga['pages'])}")
    return "\n".join(lines)


def sample():
    return {
        "generated_at": "2026-12-07T01:00:00Z",
        "gsc": {
            "site": "sc-domain:18pace.com",
            "window": {"start": "2026-12-06", "end": "2027-01-02"},
            "daily": [{"key": "2026-12-06", "clicks": 0, "impressions": 4, "ctr": 0.0, "position": 62.5}],
            "queries": [{"key": "sub 1:50 half marathon plan", "clicks": 0, "impressions": 3,
                         "ctr": 0.0, "position": 58.0}],
            "pages": [{"key": "https://18pace.com/sub-1-50-half-marathon-training-plan",
                       "clicks": 0, "impressions": 2, "ctr": 0.0, "position": 61.0}],
        },
        "ga4": {"pages": [{"path": "/", "channel": "Referral", "views": 0, "sessions": 0}],
                "events": [{"event": "page_view", "count": 0}]},
    }


def main():
    if "--sample" in sys.argv:
        out = sample()
    else:
        token = access_token()
        out = {
            "generated_at": date.today().isoformat(),
            "gsc": pull_gsc(token),
            "ga4": pull_ga4(token),
        }

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    print(summarise(out))
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()