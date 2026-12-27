from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup
from urllib3.exceptions import InsecureRequestWarning


@dataclass(slots=True)
class ScrapeReport:
    pages: int
    output_dir: Path
    files: list[Path]


class CollibraDocsMirror:
    """Official-doc mirror for Collibra Workflow Designer & Java API v2 docs."""

    def __init__(self, output_dir: Path, max_pages: int = 40, verify_ssl: bool = True) -> None:
        self.output_dir = output_dir
        self.max_pages = max_pages
        self.verify_ssl = verify_ssl
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def scrape(self, seed_urls: list[str]) -> ScrapeReport:
        visited: set[str] = set()
        queue = list(seed_urls)
        files: list[Path] = []
        allowed_hosts = {urlparse(url).netloc for url in seed_urls}
        if not self.verify_ssl:
            requests.packages.urllib3.disable_warnings(category=InsecureRequestWarning)  # type: ignore[attr-defined]
        while queue and len(visited) < self.max_pages:
            url = queue.pop(0)
            clean_url = url.split("#", 1)[0]
            if clean_url in visited or urlparse(clean_url).netloc not in allowed_hosts:
                continue
            try:
                response = requests.get(clean_url, timeout=20, verify=self.verify_ssl)
                response.raise_for_status()
            except Exception:
                continue
            visited.add(clean_url)
            soup = BeautifulSoup(response.text, "html.parser")
            title_el = soup.find(["h1", "title"])
            title_text = title_el.get_text(" ", strip=True) if title_el else clean_url
            links = _extract_crawlable_links(soup, clean_url, allowed_hosts, visited)
            queue.extend(links)

            # Strip navigation chrome / sidebars / footers before text extraction
            body_root = (
                soup.find("main")
                or soup.find(attrs={"role": "main"})
                or soup.find(class_=re.compile(r"body-container|mc-main-content|content-container", re.IGNORECASE))
                or soup.body
                or soup
            )
            for tag in body_root.find_all(["nav", "aside", "header", "footer", "script", "style"]):
                tag.decompose()
            text = body_root.get_text("\n")
            text = re.sub(r"[ \t]+\n", "\n", text)
            text = re.sub(r"\n{3,}", "\n\n", text).strip()

            filename = _safe_filename(title_text)
            output_path = self.output_dir / f"{filename}.md"
            suffix = 1
            while output_path.exists():
                output_path = self.output_dir / f"{filename}_{suffix}.md"
                suffix += 1
            output_path.write_text(f"# {title_text}\n\nSource: {clean_url}\n\n{text}\n", encoding="utf-8")
            files.append(output_path)
        return ScrapeReport(pages=len(visited), output_dir=self.output_dir, files=files)


def _extract_crawlable_links(
    soup: BeautifulSoup, base_url: str, allowed_hosts: set[str], visited: set[str]
) -> list[str]:
    result: list[str] = []
    for anchor in soup.find_all("a", href=True):
        href = urljoin(base_url, anchor["href"]).split("#", 1)[0]
        parsed = urlparse(href)
        if parsed.netloc not in allowed_hosts or href in visited:
            continue
        if "/workflows/" in parsed.path or "/apis/java/javav2/" in parsed.path:
            if href not in result:
                result.append(href)
    return result


def _safe_filename(value: str) -> str:
    value = re.sub(r"[^A-Za-z0-9._-]+", "_", value.strip())[:90].strip("_")
    return value or "collibra_doc"
