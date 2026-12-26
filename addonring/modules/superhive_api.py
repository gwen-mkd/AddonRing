"""Superhive API client for "Refresh": purchases, their files, downloads.

Rewritten from the old update tool (Blender_Mise a jour/dev/api_superhive.py),
whose endpoints and quirks were found by hand on 12/11/2026:
- list purchases: GET /orders?page=N&per_page=100, follow pagination.next_page;
- files of one purchase: GET /order_items/{id} (snake_case, other spellings 404);
- download: GET /order_items/{id}/download/{file_id} answers JSON with a
  signed URL valid about 5 minutes, fetched right before downloading;
- Accept must be application/json everywhere: with octet-stream the
  download endpoint hangs;
- file_size is text such as "15.8 MB", not a number;
- HTTP 429 comes after about 35 quick calls.
Pure Python (no bpy) and runs in a worker thread: it never touches Blender.
The key is only sent in its header: never logged nor put in a message.
"""
import http.client
import json
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE_URL = "https://superhivemarket.com/api/v1"
AUTH_HEADER = "SH-Auth-Token"
PER_PAGE = 100
MAX_TRIES = 3
# "Too fast" is not a failure: wait longer each time before giving up.
MAX_RATE_TRIES = 6
BACKOFF_SECONDS = 2  # 2, 4, 8 s on server or network errors
RATE_LIMIT_PAUSE = 5  # 5, 10, 15 s on HTTP 429
CALL_TIMEOUT = 30
# Order items of products with many versions are slow to build on
# Superhive's side: one with 60+ versions took more than 30 s on 17/12.
ORDER_ITEM_TIMEOUT = 120
DOWNLOAD_TIMEOUT = 120
DOWNLOAD_CHUNK = 1024 * 1024
# Time between the starts of two calls (25/12: a Refresh must be quick).
# One call at a time every 1.5 s took over 4 minutes in pauses alone; the site
# answers 429 when it is too much, then everything slows down (see Pace).
CALL_SPACING = 0.5
SLOW_SPACING = 1.5
PARALLEL_READS = 3

_SIZE_UNITS = {"B": 1, "KB": 1024, "MB": 1024 ** 2, "GB": 1024 ** 3, "TB": 1024 ** 4}
_SIZE_PATTERN = re.compile(r"^\s*([\d.,]+)\s*([KMGT]?B)\s*$", re.IGNORECASE)


class SuperhiveError(Exception):
    """Short, user-facing message; never contains the key."""


class SuperhiveAuthError(SuperhiveError):
    pass


class SuperhiveNotFound(SuperhiveError):
    """HTTP 404: e.g. a product page that is no longer public."""


def parse_size(text) -> int | None:
    """Bytes from "15.8 MB" / "793.0 B" / a number; None when unreadable."""
    if isinstance(text, (int, float)) and not isinstance(text, bool):
        return int(text)
    match = _SIZE_PATTERN.match(str(text or ""))
    if not match:
        return None
    try:
        value = float(match.group(1).replace(",", "."))
    except ValueError:
        return None
    return int(value * _SIZE_UNITS[match.group(2).upper()])


def download_files(downloads: dict) -> list[dict]:
    """Every file of one purchase, from both shapes Superhive answers with.

    Found on 17/12 (21 products came back "with no file"): products that
    publish versions list their files under downloads.versions[].files, not
    downloads.files. The same file can appear in several versions: it is kept
    once, with the newest version title it belongs to.
    """
    files, seen = [], set()
    # Versions come newest first, like on the site; flat files get index -1.
    groups = [("", -1, downloads.get("files") or [])]
    groups += [(str(version.get("title") or ""), index, version.get("files") or [])
               for index, version in enumerate(
                   version for version in downloads.get("versions") or []
                   if isinstance(version, dict))]
    for version_title, version_index, entries in groups:
        for entry in entries:
            if not isinstance(entry, dict) or entry.get("id") is None or entry["id"] in seen:
                continue
            seen.add(entry["id"])
            files.append({"id": entry["id"], "filename": str(entry.get("filename") or ""),
                          "size_text": str(entry.get("file_size") or ""),
                          "size": parse_size(entry.get("file_size")),
                          "version_title": version_title, "version_index": version_index})
    return files


def _path_part(value) -> str:
    """One URL path segment: slugs and ids come from the API itself, so a
    "/" or "?" in one must not change which endpoint is called (audit 24/12)."""
    return urllib.parse.quote(str(value), safe="")


def _date(value) -> str:
    """"2026-12-03T05:05:00.000-06:00" -> "2026-12-03"."""
    text = str(value or "")
    return text[:10] if re.match(r"\d{4}-\d{2}-\d{2}", text) else ""


def last_update(product: dict) -> str:
    """Date of the newest published version of a product page
    (variants[].product_versions[].published_at), else the product's own
    published_at; "" when the page gives none."""
    dates = [_date(version.get("published_at") or version.get("created_at"))
             for variant in product.get("variants") or [] if isinstance(variant, dict)
             for version in variant.get("product_versions") or []
             if isinstance(version, dict) and version.get("status", "published") == "published"
             and not version.get("archived_at")]
    dates = [date for date in dates if date]
    return max(dates) if dates else _date(product.get("published_at"))


class Pace:
    """Spaces the calls of all the threads, and slows them all down for the
    rest of the reading as soon as Superhive says it is too fast."""

    def __init__(self, sleep=time.sleep, clock=time.monotonic):
        self._sleep, self._clock = sleep, clock
        self._lock = threading.Lock()
        self._next = 0.0
        self.spacing = CALL_SPACING

    def wait(self) -> None:
        with self._lock:
            now = self._clock()
            start = max(now, self._next)
            self._next = start + self.spacing
        if start > now:
            self._sleep(start - now)

    def slow_down(self, pause: float) -> None:
        with self._lock:
            self.spacing = SLOW_SPACING
            self._next = max(self._next, self._clock() + pause)


def _retry_after(error, default: float) -> float:
    """Pause asked by the site itself (Retry-After, in seconds), when it says."""
    try:
        return min(max(float((error.headers or {}).get("Retry-After")), default), 60.0)
    except (TypeError, ValueError):
        return default


def _site(url: str) -> tuple[str, str]:
    """(scheme, host); "www." is the same site."""
    parts = urllib.parse.urlsplit(url)
    return parts.scheme, parts.netloc.lower().removeprefix("www.")


class _SafeRedirects(urllib.request.HTTPRedirectHandler):
    """Python sends every header again wherever a site redirects: the key could
    reach another site, or travel in clear text (audit 25/12)."""

    def redirect_request(self, request, stream, code, message, headers, url):
        old, new = _site(request.full_url), _site(url)
        # urllib writes "Sh-auth-token" for "SH-Auth-Token".
        with_key = request.has_header(AUTH_HEADER.capitalize())
        if new[0] != old[0] or (with_key and new != old):
            raise SuperhiveError("Superhive sent the request to another address: refused")
        return super().redirect_request(request, stream, code, message, headers, url)


_open = urllib.request.build_opener(_SafeRedirects).open


class SuperhiveClient:
    """Minimal client; urlopen and sleep are parameters so tests mock them."""

    def __init__(self, api_key: str, user_agent: str, urlopen=_open,
                 sleep=time.sleep, base_url: str = BASE_URL, clock=time.monotonic):
        if not api_key:
            raise SuperhiveAuthError("Invalid or missing Superhive API key")
        self._key = api_key
        # Non-ASCII user agents broke the old tool's requests.
        self._user_agent = user_agent.encode("ascii", "replace").decode("ascii")
        self._urlopen = urlopen
        self._sleep = sleep
        self._base_url = base_url
        self._pace = Pace(sleep, clock)

    # --- HTTP -------------------------------------------------------------

    def _request(self, url: str, with_key: bool) -> urllib.request.Request:
        request = urllib.request.Request(url, method="GET")
        request.add_header("Accept", "application/json")
        request.add_header("User-Agent", self._user_agent)
        if with_key:
            request.add_header(AUTH_HEADER, self._key)
        return request

    def get_json(self, path: str, timeout: int = CALL_TIMEOUT) -> dict:
        """GET base_url + path, with retries; raises SuperhiveError."""
        last_error, attempt, refused = "", 0, 0
        while attempt < MAX_TRIES and refused < MAX_RATE_TRIES:
            self._pace.wait()
            attempt += 1
            try:
                with self._urlopen(self._request(self._base_url + path, True),
                                   timeout=timeout) as response:
                    data = json.loads(response.read().decode("utf-8"))
                return data if isinstance(data, dict) else {}
            except urllib.error.HTTPError as error:
                if error.code in (401, 403):
                    raise SuperhiveAuthError("Invalid or missing Superhive API key") from None
                if error.code == 429:
                    last_error = "too many requests (HTTP 429)"
                    attempt -= 1
                    refused += 1
                    self._pace.slow_down(_retry_after(error, RATE_LIMIT_PAUSE * refused))
                    continue
                if error.code >= 500:
                    last_error = f"server error (HTTP {error.code})"
                    self._sleep(BACKOFF_SECONDS ** attempt)
                    continue
                error_class = SuperhiveNotFound if error.code == 404 else SuperhiveError
                raise error_class(f"HTTP {error.code} on {path.split('?')[0]}") from None
            except (urllib.error.URLError, http.client.HTTPException, OSError,
                    ValueError) as error:
                last_error = f"network error ({type(error).__name__})"
                self._sleep(BACKOFF_SECONDS ** attempt)
        raise SuperhiveError(f"Superhive unreachable after {attempt + refused} tries: "
                             f"{last_error}")

    # --- Endpoints ----------------------------------------------------------

    def order_items(self) -> list[dict]:
        """Every purchased item: {"id", "name", "product_slug"}, all pages."""
        items, page, seen = [], 1, set()
        # A page already read ends the loop: a looping next_page never hangs.
        while page and page not in seen:
            seen.add(page)
            data = self.get_json(f"/orders?page={page}&per_page={PER_PAGE}")
            for order in data.get("orders") or []:
                for item in order.get("order_items") or []:
                    if isinstance(item, dict) and item.get("id") is not None:
                        items.append({"id": item["id"], "name": str(item.get("name") or ""),
                                      "product_slug": str(item.get("product_slug") or "")})
            page = (data.get("pagination") or {}).get("next_page")
        return items

    def item_details(self, order_item_id) -> dict:
        """One purchased item: {"creator_slug", "files": [{"id", "filename",
        "size_text", "size"}]}."""
        data = self.get_json(f"/order_items/{_path_part(order_item_id)}",
                             timeout=ORDER_ITEM_TIMEOUT)
        downloads = data.get("downloads") or {}
        return {
            "creator_slug": str((data.get("order_item") or {}).get("creator_slug") or ""),
            # "standard" for every product with files (12/11); kept to explain
            # the products that come back with no file (17/12).
            "download_state": str(downloads.get("state") or ""),
            "files": download_files(downloads),
        }

    def purchases(self, on_progress=None, cancelled=lambda: False,
                  skip=lambda slug: False, first=frozenset(),
                  on_item=None) -> tuple[int, list[str]]:
        """(how many purchases were read, names of those that could not be).

        on_item(purchase) gives each one, with its files, as soon as it is
        read. A few are read at a time, the products of `first` before the
        others. skip(slug): products not worth a call (ignored). One product
        that fails does not lose the others; a refused key or a Cancel stops
        everything.
        """
        items = [item for item in self.order_items() if not skip(item["product_slug"])]
        items.sort(key=lambda item: item["product_slug"] not in first)
        failed, done, lock = [], [], threading.Lock()
        stop = threading.Event()

        def read(item):
            if cancelled() or stop.is_set():
                return
            try:
                item.update(self.item_details(item["id"]))
            except SuperhiveAuthError:
                stop.set()
                raise
            except SuperhiveError:
                with lock:
                    failed.append(item["name"] or item["product_slug"])
            with lock:
                done.append(item)
                count = len(done)
                if on_item and "files" in item:
                    on_item(item)
            if on_progress:
                on_progress(count, len(items))

        with ThreadPoolExecutor(max_workers=PARALLEL_READS) as pool:
            list(pool.map(read, items))
        if cancelled():
            raise SuperhiveError("Cancelled")
        if items and len(failed) == len(items):
            raise SuperhiveError("Superhive does not answer: nothing was changed")
        return len(items) - len(failed), failed

    def one_product(self, slug: str, order_item_ids) -> list[dict]:
        """The purchases of one product, with its page (last update)."""
        page = self.product_page(slug)
        return [dict({"id": item_id, "name": "", "product_slug": slug},
                     **self.item_details(item_id), **page) for item_id in order_item_ids]

    def product_page(self, slug: str) -> dict:
        """{"last_update", "no_longer_sold"} from the public product page;
        {} when it cannot be read (never blocks the sync)."""
        try:
            data = self.get_json(f"/products/{_path_part(slug)}")
        except SuperhiveNotFound:
            return {"last_update": "", "no_longer_sold": True}
        except SuperhiveAuthError:
            raise
        except SuperhiveError:
            return {}
        return {"last_update": last_update(data if isinstance(data, dict) else {}),
                "no_longer_sold": False}

    def signed_url(self, order_item_id, file_id) -> str:
        data = self.get_json(f"/order_items/{_path_part(order_item_id)}"
                             f"/download/{_path_part(file_id)}")
        url = (data.get("order_item_download") or {}).get("signed_file_url") or ""
        if not url:
            raise SuperhiveError("No download link in Superhive's answer")
        # https as the API itself: never a local file or an unencrypted link.
        if _site(url)[0] != _site(self._base_url)[0]:
            raise SuperhiveError("Unsafe download link refused")
        return url

    def download(self, order_item_id, file_id, stream, on_chunk=None,
                 cancelled=lambda: False) -> int:
        """Write the file into the open binary stream; returns the bytes written.

        The signed URL is asked for just now: it expires after minutes.
        """
        url = self.signed_url(order_item_id, file_id)
        written = 0
        try:
            # The signed URL carries its own credentials: no key header.
            with self._urlopen(self._request(url, False), timeout=DOWNLOAD_TIMEOUT) as response:
                # Exact, when file_size is only "15.8 MB": tells a cut download.
                expected = response.headers.get("Content-Length")
                while True:
                    if cancelled():
                        raise SuperhiveError("Cancelled")
                    chunk = response.read(DOWNLOAD_CHUNK)
                    if not chunk:
                        break
                    stream.write(chunk)
                    written += len(chunk)
                    if on_chunk:
                        on_chunk(len(chunk))
        except urllib.error.HTTPError as error:
            raise SuperhiveError(f"Download refused (HTTP {error.code})") from None
        except (urllib.error.URLError, http.client.HTTPException, OSError) as error:
            raise SuperhiveError(f"Download interrupted ({type(error).__name__})") from None
        if expected and expected.isdigit() and written != int(expected):
            raise SuperhiveError(f"Download interrupted ({written} bytes of {expected})")
        return written
