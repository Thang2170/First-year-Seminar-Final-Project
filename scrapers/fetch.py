"""Polite HTTP fetching for the scrapers.

* respects robots.txt for every host (urllib.robotparser)
* waits DELAY seconds between requests to the same host
* caches pages on disk (data/cache/) so re-runs are fast and light on NTHU servers
* verifies TLS certificates with the operating system's certificate store
  (truststore). Python 3.13+ rejects several NTHU certificates under its
  stricter default checks; truststore asks Windows/macOS to verify instead,
  which keeps full verification on.
"""
import hashlib
import json
import ssl
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from pathlib import Path

try:
    import truststore
    _CTX = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
except ImportError:  # falls back to Python's own verification
    _CTX = ssl.create_default_context()

ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = ROOT / "data" / "cache"
USER_AGENT = "nthu-info-hub-student-prototype/0.2 (student research project)"
DELAY = 1.0              # seconds between requests to one host
TIMEOUT = 25


class Fetcher:
    def __init__(self, cache_hours=12.0, log=print, max_requests=5000, list_hours=None):
        self.cache_seconds = cache_hours * 3600
        # pages that change often (home pages, news lists) can use a shorter cache
        self.list_seconds = (list_hours if list_hours is not None else cache_hours) * 3600
        self.log = log
        self.max_requests = max_requests
        self.requests = 0
        self.cache_hits = 0
        self.errors = 0
        self._robots = {}
        self._last = {}
        self._host_locks = {}
        self._lock = threading.Lock()
        CACHE_DIR.mkdir(parents=True, exist_ok=True)

    # ---------- internals ----------
    def _host_lock(self, host):
        with self._lock:
            return self._host_locks.setdefault(host, threading.Lock())

    def _raw(self, url, data=None, headers=None):
        h = {"User-Agent": USER_AGENT, "Accept-Language": "zh-TW,zh;q=0.9,en;q=0.8"}
        h.update(headers or {})
        req = urllib.request.Request(url, data=data, headers=h)
        with urllib.request.urlopen(req, timeout=TIMEOUT, context=_CTX) as r:
            raw = r.read()
            charset = r.headers.get_content_charset() or "utf-8"
            return r.geturl(), raw.decode(charset, "replace")

    def allowed(self, url):
        p = urllib.parse.urlsplit(url)
        base = f"{p.scheme}://{p.netloc}"
        rp = self._robots.get(base)
        if rp is None:
            rp = urllib.robotparser.RobotFileParser()
            try:
                with self._host_lock(p.netloc):
                    _, text = self._raw(base + "/robots.txt")
                rp.parse(text.splitlines())
            except urllib.error.HTTPError as e:
                # 404 = no robots.txt = allowed; 401/403 = treat as disallowed
                rp.parse([] if e.code == 404 else ["User-agent: *", "Disallow: /"])
            except Exception:
                rp.parse([])
            self._robots[base] = rp
        return rp.can_fetch(USER_AGENT, url)

    def _cache_path(self, url, data):
        key = hashlib.sha1((url + "|" + (data or b"").decode("latin-1")).encode()).hexdigest()
        return CACHE_DIR / key[:2] / (key + ".json")

    # ---------- public ----------
    def get(self, url, data=None, headers=None, use_cache=True, max_age=None):
        """Return page text, or None if disallowed / failed."""
        cp = self._cache_path(url, data)
        max_age = self.cache_seconds if max_age is None else max_age
        if use_cache and cp.exists() and time.time() - cp.stat().st_mtime < max_age:
            try:
                self.cache_hits += 1
                return json.loads(cp.read_text(encoding="utf-8"))["text"]
            except Exception:
                pass
        if not self.allowed(url):
            self.log(f"  robots.txt disallows {url}")
            return None
        if self.requests >= self.max_requests:
            return None
        host = urllib.parse.urlsplit(url).netloc
        with self._host_lock(host):
            wait = DELAY - (time.time() - self._last.get(host, 0))
            if wait > 0:
                time.sleep(wait)
            try:
                with self._lock:
                    self.requests += 1
                final_url, text = self._raw(url, data, headers)
            except Exception as e:
                self.errors += 1
                self.log(f"  failed {url}: {e}")
                return None
            finally:
                self._last[host] = time.time()
        cp.parent.mkdir(parents=True, exist_ok=True)
        cp.write_text(json.dumps({"url": url, "final": final_url, "t": time.time(), "text": text},
                                 ensure_ascii=False), encoding="utf-8")
        return text

    def get_list(self, url):
        """A page that changes often (home page, news list): short cache."""
        return self.get(url, max_age=self.list_seconds)

    def get_json(self, url, use_cache=True, max_age=None):
        text = self.get(url, use_cache=use_cache, max_age=max_age)
        if text is None:
            return None
        try:
            return json.loads(text)
        except ValueError:
            if use_cache:   # a cut-off download was cached: fetch it again once
                return self.get_json(url, use_cache=False)
            return None

    def stats(self):
        return {"requests": self.requests, "cache_hits": self.cache_hits, "errors": self.errors}
