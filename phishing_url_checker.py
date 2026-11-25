#!/usr/bin/env python3
"""
PHISHING URL CHECKER
Created by "The Cyber Bite"

Educational / defensive URL analysis tool.
Use only for URLs you are authorized to analyze.

This script intentionally uses Python's standard library only,
so no external package installation is required.
"""

import re
import sys
from urllib.parse import urlparse, unquote


BANNER = r"""
============================================================
              </> PHISHING URL CHECKER >
                 Created by "The Cyber Bite"
============================================================
"""


def normalize_url(url: str) -> str:
    """Add a scheme when the user enters a bare domain."""
    url = url.strip()
    if not url.startswith(("http://", "https://")):
        url = "http://" + url
    return url


def is_ipv4(hostname: str) -> bool:
    """Basic IPv4 address check."""
    pattern = r"^(?:\d{1,3}\.){3}\d{1,3}$"
    if not re.fullmatch(pattern, hostname):
        return False

    try:
        return all(0 <= int(part) <= 255 for part in hostname.split("."))
    except ValueError:
        return False


def analyze_url(url: str):
    """
    Analyze common phishing indicators.

    This is a heuristic checker, NOT a malware/phishing verdict engine.
    """
    url = normalize_url(url)

    try:
        parsed = urlparse(url)
    except ValueError:
        return None, ["Invalid URL format"]

    hostname = parsed.hostname or ""
    decoded_url = unquote(url).lower()

    score = 0
    indicators = []

    # 1. HTTPS
    if parsed.scheme != "https":
        score += 1
        indicators.append("No HTTPS")

    # 2. IP address used instead of a normal domain
    if is_ipv4(hostname):
        score += 2
        indicators.append("Uses an IP address instead of a domain")

    # 3. @ symbol can hide the real destination
    if "@" in url:
        score += 2
        indicators.append("Contains @ symbol")

    # 4. Punycode / internationalized-domain indicator
    if "xn--" in hostname.lower():
        score += 2
        indicators.append("Punycode domain detected")

    # 5. Excessive subdomains
    dot_count = hostname.count(".")
    if dot_count >= 3:
        score += 1
        indicators.append("Many subdomains")

    # 6. Suspicious URL keywords
    keywords = (
        "login", "signin", "verify", "verification",
        "secure", "account", "update", "password",
        "confirm", "billing", "payment", "wallet"
    )

    found_keywords = sorted(set(
        word for word in keywords if word in decoded_url
    ))

    if found_keywords:
        score += 1
        indicators.append(
            "Sensitive keywords: " + ", ".join(found_keywords)
        )

    # 7. Suspicious separators / encoded characters
    if re.search(r"%[0-9a-fA-F]{2}", url):
        score += 1
        indicators.append("URL contains encoded characters")

    # 8. Very long URL
    if len(url) > 150:
        score += 1
        indicators.append("Unusually long URL")

    # 9. Hyphen-heavy hostname
    if hostname.count("-") >= 3:
        score += 1
        indicators.append("Many hyphens in hostname")

    # Risk classification
    if score >= 6:
        risk = "HIGH RISK"
    elif score >= 3:
        risk = "SUSPICIOUS"
    else:
        risk = "LOW RISK"

    return {
        "url": url,
        "hostname": hostname,
        "scheme": parsed.scheme,
        "score": score,
        "risk": risk,
        "indicators": indicators,
    }, None


def print_result(result):
    print("\n" + "-" * 60)
    print("                    ANALYSIS RESULT")
    print("-" * 60)
    print(f"URL        : {result['url']}")
    print(f"Hostname   : {result['hostname']}")
    print(f"Protocol   : {result['scheme'].upper()}")
    print(f"Risk       : {result['risk']}")
    print(f"Score      : {result['score']}")

    if result["indicators"]:
        print("\nIndicators:")
        for item in result["indicators"]:
            print(f"  [!] {item}")
    else:
        print("\nIndicators:")
        print("  [+] No obvious heuristic indicators detected.")

    print("\nNote: This tool uses URL heuristics only.")
    print("A LOW RISK result does NOT prove that a URL is safe.")
    print("-" * 60)


def main():
    print(BANNER)

    if len(sys.argv) > 1:
        url = " ".join(sys.argv[1:])
    else:
        url = input("Enter URL to analyze: ").strip()

    if not url:
        print("[!] No URL provided.")
        sys.exit(1)

    result, error = analyze_url(url)

    if error:
        print(f"[!] Error: {error[0]}")
        sys.exit(1)

    print_result(result)


if __name__ == "__main__":
    main()
