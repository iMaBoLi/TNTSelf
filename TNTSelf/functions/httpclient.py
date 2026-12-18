"""One shared HTTP client for every plugin.

* a single connection pool (keep-alive reuse instead of a new TCP/TLS handshake per command);
* the same default timeout everywhere (callers can still pass their own);
* automatic retry of connection errors and 502/503/504 for GET and HEAD;
* no cookies kept between requests, so one site can never affect another.
All calls are blocking: use them inside asyncio.to_thread, or call the ``a*`` variants from async code.
"""
import asyncio
from http.cookiejar import DefaultCookiePolicy

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

DEFAULT_TIMEOUT = (8, 20)
USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"

RequestException = requests.RequestException
Timeout = requests.Timeout


class _Session(requests.Session):
    def request(self, method, url, **kwargs):
        if kwargs.get("timeout") is None:
            kwargs["timeout"] = DEFAULT_TIMEOUT
        return super().request(method, url, **kwargs)


def new_session(cookies=False, headers=None, pool=32):
    """Build a pooled session. Use cookies=True only when a service needs them."""
    session = _Session()
    retry = Retry(total=2, connect=2, read=1, backoff_factor=0.4, status_forcelist=(502, 503, 504),
                  allowed_methods=frozenset({"GET", "HEAD"}), raise_on_status=False, respect_retry_after_header=True)
    adapter = HTTPAdapter(pool_connections=pool, pool_maxsize=pool * 2, max_retries=retry)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    session.headers["User-Agent"] = USER_AGENT
    if headers:
        session.headers.update(headers)
    if not cookies:
        session.cookies.set_policy(DefaultCookiePolicy(allowed_domains=[]))
    return session


SESSION = new_session()


def get(url, **kwargs):
    return SESSION.get(url, **kwargs)


def head(url, **kwargs):
    return SESSION.head(url, **kwargs)


def post(url, **kwargs):
    return SESSION.post(url, **kwargs)


async def aget(url, **kwargs):
    return await asyncio.to_thread(SESSION.get, url, **kwargs)


async def apost(url, **kwargs):
    return await asyncio.to_thread(SESSION.post, url, **kwargs)


def close():
    SESSION.close()
