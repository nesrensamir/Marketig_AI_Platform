import ipaddress
import socket
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup


class UnsafeURLError(ValueError):
    """Raised when a URL fails SSRF or scheme validation."""


def validate_safe_url(url: str) -> str:
    """
    Prevent SSRF by allowing only http/https and blocking localhost,
    loopback, link-local, and private network IP addresses.
    """
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise UnsafeURLError("Only http and https URLs are allowed.")
    if not parsed.hostname:
        raise UnsafeURLError("URL must include a valid hostname.")

    hostname = parsed.hostname.lower()
    if hostname in ("localhost", "127.0.0.1", "::1") or hostname.endswith(".local"):
        raise UnsafeURLError("Localhost and internal hostnames are blocked.")

    try:
        addr_info = socket.getaddrinfo(hostname, None)
    except socket.gaierror as exc:
        raise UnsafeURLError(f"Could not resolve hostname: {hostname}") from exc

    for item in addr_info:
        ip = ipaddress.ip_address(item[4][0])
        if (
            ip.is_private
            or ip.is_loopback
            or ip.is_link_local
            or ip.is_reserved
            or ip.is_multicast
        ):
            raise UnsafeURLError(f"Blocked non-public IP address: {ip}")

    return url


def analyze_website(url: str, timeout: float = 10.0) -> dict:
    """
    Fetches and inspects a website's HTML for core technical SEO signals.
    Returns deterministic findings, metrics, and a 0-100 SEO score.
    """
    safe_url = validate_safe_url(url)

    headers = {"User-Agent": "MarketingSEOBot/1.0"}
    with httpx.Client(timeout=timeout, follow_redirects=True, headers=headers) as client:
        response = client.get(safe_url)
        response.raise_for_status()

    final_url = str(response.url)
    validate_safe_url(final_url)  # Re-check after redirects

    soup = BeautifulSoup(response.text, "html.parser")
    issues = []

    # 1. Title tag
    title_tag = soup.find("title")
    title_text = title_tag.get_text(strip=True) if title_tag else ""
    if not title_text:
        issues.append({
            "code": "missing_title",
            "title": "Missing Page Title",
            "description": "The page has no <title> tag.",
            "recommendation": "Add a unique, descriptive <title> between 50 and 60 characters.",
            "severity": "CRITICAL",
            "page_url": final_url,
        })
    elif len(title_text) < 20 or len(title_text) > 65:
        issues.append({
            "code": "suboptimal_title_length",
            "title": "Suboptimal Title Length",
            "description": f"Page title is {len(title_text)} characters ('{title_text[:60]}').",
            "recommendation": "Keep your <title> between 20 and 65 characters for search results.",
            "severity": "WARNING",
            "page_url": final_url,
        })

    # 2. Meta description
    meta_desc = soup.find("meta", attrs={"name": lambda v: v and v.lower() == "description"})
    desc_text = meta_desc.get("content", "").strip() if meta_desc else ""
    if not desc_text:
        issues.append({
            "code": "missing_meta_description",
            "title": "Missing Meta Description",
            "description": "No meta description tag was found on this page.",
            "recommendation": "Add a compelling meta description (120–160 characters) summarizing the page.",
            "severity": "CRITICAL",
            "page_url": final_url,
        })

    # 3. Headings (H1, H2, H3)
    h1_tags = [h.get_text(strip=True) for h in soup.find_all("h1") if h.get_text(strip=True)]
    h2_tags = [h.get_text(strip=True) for h in soup.find_all("h2") if h.get_text(strip=True)]
    h3_tags = [h.get_text(strip=True) for h in soup.find_all("h3") if h.get_text(strip=True)]

    if len(h1_tags) == 0:
        issues.append({
            "code": "missing_h1",
            "title": "Missing H1 Heading",
            "description": "The page does not contain an <h1> heading.",
            "recommendation": "Add a single clear <h1> heading that includes your primary keyword.",
            "severity": "CRITICAL",
            "page_url": final_url,
        })
    elif len(h1_tags) > 1:
        issues.append({
            "code": "multiple_h1",
            "title": "Multiple H1 Headings",
            "description": f"Found {len(h1_tags)} <h1> headings on the page.",
            "recommendation": "Use a single <h1> for the main page topic and <h2>/<h3> for subsections.",
            "severity": "WARNING",
            "page_url": final_url,
        })

    # 4. Canonical tag
    canonical = soup.find("link", attrs={"rel": lambda v: v and "canonical" in v})
    canonical_href = canonical.get("href", "").strip() if canonical else ""
    if not canonical_href:
        issues.append({
            "code": "missing_canonical",
            "title": "Missing Canonical Tag",
            "description": "No <link rel='canonical'> tag was found.",
            "recommendation": "Add a self-referencing canonical URL to prevent duplicate content issues.",
            "severity": "WARNING",
            "page_url": final_url,
        })

    # 5. Images without alt text
    images = soup.find_all("img")
    missing_alt = [img for img in images if not img.get("alt", "").strip()]
    if missing_alt:
        issues.append({
            "code": "missing_image_alt",
            "title": "Images Missing Alt Attributes",
            "description": f"{len(missing_alt)} of {len(images)} images are missing descriptive alt text.",
            "recommendation": "Add concise, descriptive alt attributes to all meaningful images.",
            "severity": "WARNING",
            "page_url": final_url,
        })

    # 6. Internal links count
    base_domain = urlparse(final_url).netloc.lower()
    internal_links = set()
    for a in soup.find_all("a", href=True):
        full_href = urljoin(final_url, a["href"])
        if urlparse(full_href).netloc.lower() == base_domain:
            internal_links.add(full_href)

    if len(internal_links) == 0:
        issues.append({
            "code": "no_internal_links",
            "title": "No Internal Links Found",
            "description": "This page does not link to any other pages on the same domain.",
            "recommendation": "Add internal links to key service pages and landing pages.",
            "severity": "INFO",
            "page_url": final_url,
        })

    # 7. Deterministic SEO Score (start at 100, deduct by severity)
    deductions = {"CRITICAL": 20, "WARNING": 10, "INFO": 3}
    score = max(0, 100 - sum(deductions[i["severity"]] for i in issues))
    critical_count = sum(1 for i in issues if i["severity"] == "CRITICAL")

    return {
        "url": final_url,
        "score": score,
        "pages_crawled": 1,
        "total_issues": len(issues),
        "critical_issues": critical_count,
        "summary": {
            "title": title_text,
            "meta_description": desc_text,
            "h1_count": len(h1_tags),
            "h2_count": len(h2_tags),
            "h3_count": len(h3_tags),
            "canonical": canonical_href,
            "image_count": len(images),
            "images_missing_alt": len(missing_alt),
            "internal_links_count": len(internal_links),
        },
        "issues": issues,
    }