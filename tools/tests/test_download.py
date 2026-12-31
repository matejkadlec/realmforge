"""The shared download helper (RLM-780), without the network and without its pauses."""

from __future__ import annotations

import http.client
import io
import urllib.error
import urllib.request

import pytest

from realmforge_tools import download
from realmforge_tools.download import RETRY_PAUSES_S, DownloadError, fetch_bytes

URL = "https://host.example/file.jar"


def http_error(code: int) -> urllib.error.HTTPError:
    return urllib.error.HTTPError(URL, code, "refused", http.client.HTTPMessage(), io.BytesIO())


class CutOff(io.BytesIO):
    """An answer whose connection drops while it is read."""

    def read(self, *_: object) -> bytes:
        raise http.client.IncompleteRead(b"half a", 10)


class Host:
    """``urlopen`` and ``time.sleep`` for the tests: gives the answers in order, the last one again and again."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch, *answers: Exception | bytes | io.BytesIO) -> None:
        self.answers = list(answers)
        self.timeouts: list[float | None] = []
        self.pauses: list[float] = []
        monkeypatch.setattr(urllib.request, "urlopen", self.urlopen)
        monkeypatch.setattr(download.time, "sleep", self.pauses.append)

    def urlopen(self, url: str, timeout: float | None = None) -> io.BytesIO:
        assert url == URL
        self.timeouts.append(timeout)
        answer = self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]
        if isinstance(answer, Exception):
            raise answer
        return io.BytesIO(answer) if isinstance(answer, bytes) else answer


@pytest.mark.parametrize(
    "failure",
    [
        http_error(503),
        TimeoutError("timed out"),
        urllib.error.URLError(ConnectionRefusedError("refused")),
        http.client.RemoteDisconnected("closed"),
        CutOff(),
    ],
    ids=["503", "timeout", "refused connection", "closed connection", "cut off while reading"],
)
def test_a_short_outage_is_tried_again(
    failure: Exception | io.BytesIO, monkeypatch: pytest.MonkeyPatch
) -> None:
    host = Host(monkeypatch, failure, b"a jar")
    assert fetch_bytes(URL) == b"a jar"
    assert host.timeouts == [download.TIMEOUT_S] * 2
    assert host.pauses == [RETRY_PAUSES_S[0]]


def test_a_host_that_stays_down_fails_with_its_last_error_and_the_url_in_bounded_time(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    host = Host(monkeypatch, TimeoutError("timed out"), http_error(503))
    with pytest.raises(DownloadError, match=r"https://host\.example/file\.jar: HTTP Error 503: refused"):
        fetch_bytes(URL)
    assert host.pauses == list(RETRY_PAUSES_S) == sorted(RETRY_PAUSES_S)
    assert len(host.timeouts) == len(RETRY_PAUSES_S) + 1
    # Far inside a CI job's 15 minutes, even when every attempt stalls until its timeout.
    assert len(host.timeouts) * download.TIMEOUT_S + sum(host.pauses) < 5 * 60


def test_a_4xx_answer_fails_at_once(monkeypatch: pytest.MonkeyPatch) -> None:
    host = Host(monkeypatch, http_error(404), b"never asked for")
    with pytest.raises(DownloadError, match=r"https://host\.example/file\.jar: HTTP Error 404"):
        fetch_bytes(URL)
    assert len(host.timeouts) == 1
    assert host.pauses == []
