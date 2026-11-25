import sys
import subprocess
import importlib.util

# ============================================================
# IP LOCATION FINDER
# Created by "The Cyber Bite"
# ============================================================

PACKAGE = "requests"

# Automatically install the required library if missing
if importlib.util.find_spec(PACKAGE) is None:
    print("[*] 'requests' is not installed.")
    print("[*] Installing required library automatically...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", PACKAGE])

import requests


def find_location(ip):
    """Find approximate geolocation information for an IP address."""
    url = f"https://ipapi.co/{ip}/json/"

    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()

        if data.get("error"):
            print(f"[!] API error: {data.get('reason', 'Invalid IP address')}")
            return

        print("\n" + "=" * 50)
        print("              IP LOCATION FINDER")
        print('              Created by "The Cyber Bite"')
        print("=" * 50)

        print(f"IP        : {data.get('ip', 'N/A')}")
        print(f"Country   : {data.get('country_name', 'N/A')}")
        print(f"Region    : {data.get('region', 'N/A')}")
        print(f"City      : {data.get('city', 'N/A')}")
        print(f"Postal    : {data.get('postal', 'N/A')}")
        print(f"Latitude  : {data.get('latitude', 'N/A')}")
        print(f"Longitude : {data.get('longitude', 'N/A')}")
        print(f"Timezone  : {data.get('timezone', 'N/A')}")
        print(f"ISP / Org : {data.get('org', 'N/A')}")

        print("=" * 50)
        print('Created by "The Cyber Bite"')
        print("=" * 50)

        print("\n[!] Note: IP geolocation is approximate.")
        print("[!] It does not reveal a person's exact physical address.")

    except requests.RequestException as exc:
        print(f"[!] Network/API error: {exc}")
    except ValueError:
        print("[!] The API returned invalid data.")


def main():
    print("\n" + "=" * 50)
    print("                 THE CYBER BITE")
    print("                 IP LOCATION FINDER")
    print("=" * 50)
    print('                 Created by "The Cyber Bite"')
    print("=" * 50)

    ip = input("\nEnter an IP address: ").strip()

    if not ip:
        print("[!] Please enter an IP address.")
        return

    find_location(ip)


if __name__ == "__main__":
    main()
