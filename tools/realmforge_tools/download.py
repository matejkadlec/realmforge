"""Downloads that try again: a host's short outage (a 5xx answer, a stall, a lost connection) must not turn a required
CI job red (RLM-780)."""

from __future__ import annotations

import http.client
import time
import urllib.error
import urllib.request

# Seconds one attempt may stall before it counts as failed (RLM-584).
TIMEOUT_S = 60
# Seconds to wait before each further attempt. A host that stays down fails a download after four attempts: in 14 s when
# it answers with errors, in about 4 minutes when it stalls every time, well inside a CI job's 15 minutes.
RETRY_PAUSES_S = (2, 4, 8)


class DownloadError(RuntimeError):
    """A download that failed for good; the message names the last error and the URL."""


def fetch_bytes(url: str) -> bytes:
    """What ``url`` serves. A 4xx answer fails at once: the same request would get it again."""
    for pause in (*RETRY_PAUSES_S, None):
        try:
            with urllib.request.urlopen(url, timeout=TIMEOUT_S) as response:
                return response.read()
        except (OSError, http.client.HTTPException) as e:  # URLError, HTTPError and TimeoutError are OSErrors
            refused = isinstance(e, urllib.error.HTTPError) and e.code < 500
            if refused or pause is None:
                raise DownloadError(f"download failed: {url}: {e or type(e).__name__}") from e
            print(f"download failed, trying again in {pause} s: {url}: {e or type(e).__name__}", flush=True)
        time.sleep(pause)
    raise AssertionError("unreachable: the last attempt returns or raises")
