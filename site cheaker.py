import sys
import re
import socket
import ssl
import concurrent.futures
from urllib.parse import urlparse, urljoin
import requests
from bs4 import BeautifulSoup
import dns.resolver
import dns.reversename
from tabulate import tabulate

requests.packages.urllib3.disable_warnings()

SIGNATURES = {
    "Analytics": {
        "Google Analytics (GA4)": [r"googletagmanager\.com/gtag/js", r"_ga=", r"G-[A-Z0-9]{8,}"],
        "Plausible Analytics": [r"plausible\.io/js/plausible\.js"],
        "Facebook Pixel": [r"fbevents\.js"]
    },
    "JavaScript frameworks": {
        "React": [r'data-reactroot', r'_reactListening', r'react-root', r'__REACT_DEVTOOLS_GLOBAL_HOOK__', r'react@([\d\.]+)'],
        "React Router": [r'react-router', r'@remix-run/router', r'__reactRouter', r'react-router(?:-dom)?@([\d\.]+)'],
        "Vue.js": [r'__vue_app__', r'data-v-[a-f0-9]+', r'vue@([\d\.]+)'],
        "Angular": [r'ng-version="([^"]+)"', r'ng-app']
    },
    "Web frameworks": {
        "Next.js": [r'<div id="__next"', r"/_next/static/", r"__NEXT_DATA__", r"x-nextjs-cache", r"next@([\d\.]+)"],
        "Nuxt.js": [r'<div id="__nuxt"', r"/_nuxt/"],
        "Laravel": [r"laravel_session="],
        "Django": [r"csrfmiddlewaretoken"]
    },
    "Web servers": {
        "Next.js": [r"X-Powered-By:\s*Next\.js\s*([\d\.]*)", r"server:\s*Next\.js\s*([\d\.]*)"],
        "Express": [r"X-Powered-By:\s*Express"],
        "Nginx": [r"server:\s*nginx\/?([\d\.]*)"],
        "Apache": [r"server:\s*Apache\/?([\d\.]*)"]
    },
    "Static site generators": {
        "Next.js": [r"__NEXT_DATA__", r"/_next/data/"]
    },
    "PaaS": {
        "Vercel": [r"x-vercel-id", r"vercel\.app", r"Server:\s*Vercel"],
        "Netlify": [r"x-nf-request-id", r"netlify\.app", r"Server:\s*Netlify"],
        "Cloudflare": [r"cf-ray", r"__cf_bm", r"Server:\s*cloudflare"]
    },
    "UI frameworks": {
        "Radix UI": [r'radix-ui', r'data-radix-collection', r'data-state="(?:open|closed)"', r'@radix-ui/react-'],
        "shadcn/ui": [r'var\(--radius\)', r'hsl\(var\(--background\)\)', r'border-input', r'ring-offset-background', r'bg-background', r'text-muted-foreground'],
        "Tailwind CSS": [r'tailwind[-.]([\d\.]*\d)(?:\.min)?\.css', r'tailwind-config', r'w-full h-full', r'flex flex-col']
    },
    "Font scripts": {
        "Lucide": [r'lucide', r'lucide-react', r'lucide\.min\.js', r'lucide-icon', r'lucide@([\d\.]+)'],
        "FontAwesome": [r'font-awesome', r'fontawesome']
    },
    "Development": {
        "Turbopack": [r"TURBOPACK", r"\[turbopack\]", r"__turbopack", r"turbopack@([\d\.]+)"],
        "Vite": [r"/@vite/client", r"__vite_is_modern_browser"],
        "Webpack": [r"webpackJsonp", r"webpackChunk", r"__webpack_require__"]
    },
    "Performance": {
        "Priority Hints": [r'fetchpriority="[^"]+"']
    },
    "CMS": {
        "WordPress": [r"/wp-content/", r"WordPress\s*([\d\.]*)"],
        "Shopify": [r"cdn\.shopify\.com", r"Shopify\.shop"],
        "Drupal": [r"Drupal\.settings", r"Drupal\s*([\d\.]*)"]
    }
}

def normalize_url(url):
    if not url.startswith(("http://", "https://")):
        return f"https://{url}"
    return url

def fetch_dns_records(domain):
    records = {"A": [], "AAAA": [], "CNAME": [], "MX": [], "NS": []}
    for rtype in records.keys():
        try:
            answers = dns.resolver.resolve(domain, rtype, lifetime=5)
            for rdata in answers:
                records[rtype].append(str(rdata).rstrip('.'))
        except Exception:
            pass
    return records

def get_ptr_address(ip):
    try:
        rev_name = dns.reversename.from_address(ip)
        answers = dns.resolver.resolve(rev_name, "PTR", lifetime=4)
        return [str(rdata).rstrip('.') for rdata in answers]
    except Exception:
        return []

def get_ssl_info(hostname):
    ctx = ssl.create_default_context()
    try:
        with socket.create_connection((hostname, 443), timeout=5) as sock:
            with ctx.wrap_socket(sock, server_hostname=hostname) as ssock:
                cert = ssock.getpeercert()
                issuer = dict(x[0] for x in cert.get('issuer', []))
                common_name = issuer.get('commonName', 'Unknown')
                org = issuer.get('organizationName', '')
                return f"{common_name} ({org})" if org else common_name
    except Exception:
        return "Not Available"

def fetch_asset_content(url, headers):
    try:
        r = requests.get(url, headers=headers, timeout=10, verify=False)
        if r.status_code == 200:
            return r.text[:50000]
    except Exception:
        pass
    return ""

def fetch_deep_site(url):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    session = requests.Session()
    response = session.get(url, headers=headers, timeout=15, verify=False, allow_redirects=True)
    soup = BeautifulSoup(response.text, "html.parser")

    asset_links = set()
    for tag in soup.find_all(['script', 'link']):
        src = tag.get('src') or tag.get('href')
        if src and (src.endswith('.js') or src.endswith('.css') or '_next' in src or 'vite' in src):
            asset_links.add(urljoin(url, src))

    asset_links = list(asset_links)[:35]

    combined_assets = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as executor:
        future_to_url = {executor.submit(fetch_asset_content, u, headers): u for u in asset_links}
        for future in concurrent.futures.as_completed(future_to_url):
            data = future.result()
            if data:
                combined_assets.append(data)

    return response, "\n".join(combined_assets)

def analyze_tech_stack(response, external_assets_data):
    html_content = response.text
    headers_content = "\n".join([f"{k}: {v}" for k, v in response.headers.items()])
    cookies_content = response.headers.get("Set-Cookie", "")

    full_payload = f"{html_content}\n{headers_content}\n{cookies_content}\n{external_assets_data}"

    results = {}
    for category, technologies in SIGNATURES.items():
        results[category] = []
        for tech_name, patterns in technologies.items():
            for pat in patterns:
                match = re.search(pat, full_payload, re.I)
                if match:
                    version = "Detected"
                    if match.groups() and match.group(1):
                        version = match.group(1)
                    results[category].append({
                        "category": category,
                        "name": tech_name,
                        "version": version,
                        "evidence": f"Signature match: {pat}"
                    })
                    break
    return results

def main():
    if len(sys.argv) < 2:
        target = input("Enter Target Website (e.g. example.com): ").strip()
    else:
        target = sys.argv[1].strip()

    target_url = normalize_url(target)
    domain = urlparse(target_url).netloc

    print(f"\n[*] Initiating Deep Threaded Scan on: {target_url}")
    print("[*] Fetching DNS, SSL, and concurrently downloading up to 35 JS/CSS assets... (This may take up to 20-30 seconds)\n")

    dns_records = fetch_dns_records(domain)
    ssl_cert = get_ssl_info(domain)

    try:
        response, external_assets_data = fetch_deep_site(target_url)
    except Exception as e:
        print(f"[-] Connection Error: {e}")
        return

    tech_findings = analyze_tech_stack(response, external_assets_data)

    table_network = []
    if dns_records["A"]:
        for ip in dns_records["A"]:
            ptrs = get_ptr_address(ip)
            table_network.append(["A Record (IPv4)", ip, ", ".join(ptrs) if ptrs else "None"])
    for ip in dns_records["AAAA"]:
        table_network.append(["AAAA Record (IPv6)", ip, "N/A"])
    for ns in dns_records["NS"]:
        table_network.append(["Nameserver (NS)", ns, "N/A"])

    table_server = [
        ["Target URL", target_url],
        ["Primary IP Address", dns_records["A"][0] if dns_records["A"] else "N/A"],
        ["Web Server Header", response.headers.get("Server", "Hidden / Not Disclosed")],
        ["Backend Runtime Header", response.headers.get("X-Powered-By", "Hidden / Not Disclosed")],
        ["SSL Certificate Issuer", ssl_cert]
    ]

    table_tech = []
    for category, findings in tech_findings.items():
        if findings:
            for item in findings:
                table_tech.append([item["category"], item["name"], item["version"], item["evidence"]])

    print(tabulate(table_network, headers=["DNS Record Type", "Server IP / Domain Target", "Reverse DNS (PTR)"], tablefmt="grid"))
    print("\n")
    print(tabulate(table_server, headers=["System Setup Component", "Configuration Details"], tablefmt="grid"))
    print("\n")
    if table_tech:
        print(tabulate(table_tech, headers=["Category", "Technology / Framework", "Version", "Pattern / Evidence Indicator"], tablefmt="grid"))
    else:
        print("[!] No recognized frameworks or technologies were detected.")
    print("\n")

if __name__ == "__main__":
    main()
