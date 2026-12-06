"""Optional live-source adapter with cache and explicit failure reporting."""
import hashlib
import json
import time
from pathlib import Path
from urllib.request import Request, urlopen


class RetrievalError(RuntimeError):
    pass


class LiveSourceAdapter:
    def __init__(self, cache_dir: str | Path, timeout: int = 20):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.timeout = timeout

    def _path(self, url: str) -> Path:
        return self.cache_dir / (hashlib.sha256(url.encode()).hexdigest() + ".json")

    def fetch(self, url: str, refresh: bool = False) -> dict:
        path = self._path(url)
        if path.exists() and not refresh:
            return json.loads(path.read_text(encoding="utf-8"))
        request = Request(url, headers={"User-Agent": "Solvendo-ProblemB-Test/1.0"})
        try:
            with urlopen(request, timeout=self.timeout) as response:
                body = response.read().decode("utf-8", errors="replace")
                record = {"url": url, "retrieved_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "status": response.status, "body": body}
        except Exception as exc:
            raise RetrievalError(f"retrieval failed for {url}: {exc}") from exc
        path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
        return record
