# ============================================================
#              EMAIL HEADER ANALYZER
#                    THE CYBER BITE
# ============================================================
# Analyze a raw email header using Python.
# No third-party library is required for this version.
# An auto-install helper is included for future optional packages.
# ============================================================

import sys
import subprocess
import importlib
from pathlib import Path
from email import policy
from email.parser import Parser

CREATED_BY = "The Cyber Bite"


def ensure_package(package_name, import_name=None):
    """Install a missing third-party package automatically."""
    module_name = import_name or package_name
    try:
        importlib.import_module(module_name)
        return True
    except ImportError:
        print(f"[!] Missing library: {package_name}")
        print(f"[+] Installing {package_name} automatically...")
        try:
            subprocess.check_call([
                sys.executable, "-m", "pip", "install", package_name
            ])
            importlib.import_module(module_name)
            print(f"[+] {package_name} installed successfully.")
            return True
        except Exception as error:
            print(f"[-] Automatic installation failed: {error}")
            return False


def load_header(file_path):
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"File not found: {file_path}")
    return path.read_text(encoding="utf-8", errors="replace")


def analyze_header(header_text):
    message = Parser(policy=policy.default).parsestr(header_text)

    print("\n" + "=" * 65)
    print("                 EMAIL HEADER ANALYSIS")
    print("                      THE CYBER BITE")
    print("=" * 65)

    fields = [
        ("From", message.get("From")),
        ("To", message.get("To")),
        ("Subject", message.get("Subject")),
        ("Date", message.get("Date")),
        ("Return-Path", message.get("Return-Path")),
        ("Message-ID", message.get("Message-ID")),
    ]

    print("\n[+] BASIC INFORMATION")
    print("-" * 65)
    for name, value in fields:
        print(f"{name:15}: {value or 'Not present'}")

    received_headers = message.get_all("Received", [])
    print("\n[+] RECEIVED HOPS")
    print("-" * 65)
    if received_headers:
        for number, received in enumerate(reversed(received_headers), start=1):
            clean_value = " ".join(str(received).split())
            print(f"{number}. {clean_value}")
    else:
        print("No Received headers found.")

    auth_headers = message.get_all("Authentication-Results", [])
    print("\n[+] AUTHENTICATION RESULTS")
    print("-" * 65)
    if auth_headers:
        for number, auth in enumerate(auth_headers, start=1):
            print(f"{number}. {' '.join(str(auth).split())}")
    else:
        print("No Authentication-Results header found.")

    combined = "\n".join(str(v) for v in auth_headers).lower()
    results = {
        "SPF": "PASS" if "spf=pass" in combined else "FAIL" if "spf=fail" in combined else "NOT REPORTED",
        "DKIM": "PASS" if "dkim=pass" in combined else "FAIL" if "dkim=fail" in combined else "NOT REPORTED",
        "DMARC": "PASS" if "dmarc=pass" in combined else "FAIL" if "dmarc=fail" in combined else "NOT REPORTED",
    }

    print("\n[+] SPF / DKIM / DMARC")
    print("-" * 65)
    for name, result in results.items():
        print(f"{name:8}: {result}")

    print("\n" + "-" * 65)
    print("[+] Header analysis completed.")
    print("[+] SPF/DKIM/DMARC values are read from the supplied headers;")
    print("    this script does not independently verify them.")
    print(f"\n                    {CREATED_BY}")
    print("=" * 65)


def main():
    print(r"""
============================================================
              < EMAIL HEADER ANALYZER >

                    THE CYBER BITE
============================================================
       Analyze • Trace • Understand Email Headers
============================================================
""")

    print("[1] Analyze header from a file")
    print("[2] Paste raw header manually")
    print("[3] Exit")

    choice = input("\nSelect an option: ").strip()

    if choice == "1":
        file_path = input("\nEnter header file path (.txt / .eml): ").strip()
        try:
            analyze_header(load_header(file_path))
        except FileNotFoundError as error:
            print(f"\n[-] {error}")
        except Exception as error:
            print(f"\n[-] Error reading header: {error}")

    elif choice == "2":
        print("\nPaste the complete raw email header.")
        print("Press Enter twice when finished:\n")
        lines = []
        while True:
            line = input()
            if line == "":
                break
            lines.append(line)
        if lines:
            analyze_header("\n".join(lines))
        else:
            print("[-] No header data entered.")

    elif choice == "3":
        print("\n[+] Exiting...")
        print("[+] Created by The Cyber Bite")
    else:
        print("\n[-] Invalid option.")


if __name__ == "__main__":
    main()
