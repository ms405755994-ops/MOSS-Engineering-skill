"""Collect bounded public GitHub metadata without fetching upstream code or prose."""

from datetime import datetime, timedelta
import json
import re
import urllib.error
import urllib.parse
import urllib.request

from health import MONITOR, tool_pins


API = "https://api.github.com"
REPO = r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9_.-]{1,100}"
LABEL = r"[A-Za-z0-9][A-Za-z0-9._+:/-]{0,95}"
SEARCH = {
    "engineering": "topic:agent-skills archived:false",
    "quality": "topic:static-analysis archived:false",
    "memory": "topic:agent-memory archived:false",
}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class PublicGitHub:
    def __init__(self, token=None):
        self.opener = urllib.request.build_opener(NoRedirect)
        self.token = token
        self.limited = set()

    def get(self, path):
        if not re.fullmatch(r"/repos/" + REPO + r"(?:/releases/latest)?|/search/repositories\?[^\r\n]+", path):
            raise ValueError("Unsupported public metadata endpoint.")
        bucket = "search" if path.startswith("/search/") else "core"
        return self._get(path, bucket, self.token)

    def _get(self, path, bucket, token):
        limit = (bucket, bool(token))
        if limit in self.limited:
            return None, "rate-limit"
        request = urllib.request.Request(API + path, headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "moss-skill-intelligence-monitor",
            "X-GitHub-Api-Version": "2022-11-28",
        })
        if token:
            request.add_unredirected_header("Authorization", "Bearer " + token)
        try:
            with self.opener.open(request, timeout=8) as response:
                payload = response.read(2_000_001)
                if response.headers.get("X-RateLimit-Remaining") == "0":
                    self.limited.add(limit)
            if len(payload) > 2_000_000:
                return None, "response-too-large"
            parsed = json.loads(payload)
            return (parsed, "observed") if isinstance(parsed, dict) else (None, "invalid-response")
        except urllib.error.HTTPError as error:
            with error:
                code = error.code
                limited = code == 429 or (code == 403 and (
                    error.headers.get("X-RateLimit-Remaining") == "0" or error.headers.get("Retry-After")))
            if limited:
                self.limited.add(limit)
            elif token and (code in (401, 403) or (code == 404 and "/releases/" not in path)):
                return self._get(path, bucket, None)
            return None, f"http-{code}"
        except (OSError, ValueError):
            return None, "request-failed"


def safe_value(value, pattern):
    return value if isinstance(value, str) and re.fullmatch(pattern, value) else None


def integer(value):
    return value if type(value) is int and value >= 0 else None


def iso_time(value):
    return safe_value(value, r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ")


def repository(value):
    name = safe_value(value, REPO)
    return name if name and name.split("/")[1] not in {".", ".."} else None


def metadata(client, name):
    source = f"/repos/{name}"
    info, response = client.get(source)
    result = {"metadata_status": response, "metadata_source": API + source,
              "release_source": API + source + "/releases/latest",
              "license": None, "pushed_at": None, "archived": None,
              "forks": None, "open_issues_and_pull_requests": None, "stars": None,
              "release_status": "unavailable", "release": None, "published_at": None}
    if info is None:
        return result
    identity = repository(info.get("full_name"))
    if not identity or identity.lower() != name.lower() or info.get("private") is not False:
        result["metadata_status"] = "unconfirmed-identity"
        return result
    license_info = info.get("license")
    license_id = (safe_value(license_info.get("spdx_id"), LABEL)
                  if isinstance(license_info, dict) else None)
    result.update(license=license_id if license_id != "NOASSERTION" else None,
                  pushed_at=iso_time(info.get("pushed_at")), archived=info.get("archived") is True,
                  forks=integer(info.get("forks_count")), stars=integer(info.get("stargazers_count")),
                  open_issues_and_pull_requests=integer(info.get("open_issues_count")))
    release, response = client.get(source + "/releases/latest")
    result["release_status"] = "no-stable-github-release" if response == "http-404" else response
    if release is not None:
        tag = safe_value(release.get("tag_name"), LABEL)
        date = iso_time(release.get("published_at"))
        if release.get("draft") is False and release.get("prerelease") is False and tag and date:
            result.update(release=tag, published_at=date)
        else:
            result["release_status"] = "invalid-response"
    return result


def discover(client, known, now):
    additions = []
    queries = []
    for category, query in SEARCH.items():
        path = "/search/repositories?" + urllib.parse.urlencode({
            "q": f"{query} is:public pushed:>={(now.date() - timedelta(days=30)).isoformat()}",
            "sort": "updated", "per_page": 5,
        })
        response, status = client.get(path)
        items = response.get("items") if response else None
        queries.append({"category": category, "source": API + path,
                        "status": status if response is None or isinstance(items, list) else "invalid-response"})
        if not isinstance(items, list):
            continue
        for item in items[:5]:
            name = repository(item.get("full_name")) if isinstance(item, dict) else None
            if (name and name.lower() not in known and item.get("fork") is False
                    and item.get("private") is False):
                known.add(name.lower())
                additions.append({
                    "repo": name, "scope": category, "review": "DISCOVERED",
                    "adoption": "UNVERIFIED", "maturity": "UNVERIFIED", "overlap": "UNVERIFIED",
                    "benefit": "UNVERIFIED", "cost_risk": "UNVERIFIED",
                })
                break
    return additions, queries


def collect(now: datetime, client=None):
    client = client or PublicGitHub()
    candidates = json.loads((MONITOR / "watchlist.json").read_text(encoding="utf-8"))
    names = [repository(candidate["repo"]) for candidate in candidates]
    if None in names or len({name.lower() for name in names}) != len(names):
        raise ValueError("Invalid or duplicate candidate repository.")
    pins = tool_pins()
    known = {name.lower() for name in names}
    for candidate in candidates:
        candidate.update(metadata(client, candidate["repo"]))
        pin = pins.get(candidate.get("lock"))
        candidate["pinned_version"] = pin
        if pin:
            tag = candidate["release"]
            candidate["pin_status"] = ("UNVERIFIED" if tag is None else
                                       "MATCH" if tag.removeprefix("v") == pin else "REVIEW")
    additions, queries = discover(client, known, now)
    for candidate in additions:
        candidate.update(metadata(client, candidate["repo"]))
    return {"tracked": candidates, "discovered": additions, "discovery_queries": queries}
