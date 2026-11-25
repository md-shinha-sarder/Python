# ============================================================
# SIMPLE PYTHON FIREWALL
# Created by "The Cyber Bite"
# ============================================================
#
# Platform: Windows
# Purpose : Add, remove, and list Windows Firewall IP block rules
#
# NOTE:
# - This script uses only Python's standard library.
# - No third-party package is required for the firewall features.
# - An automatic package installer helper is included below so
#   future optional dependencies can install themselves if needed.
# - Run the terminal as Administrator for firewall rule changes.
#
# Use only on systems you own or are authorized to administer.
# ============================================================

import sys
import subprocess
import importlib


CREATED_BY = "The Cyber Bite"
RULE_PREFIX = "CyberBite_Block_"


def ensure_package(package_name, import_name=None):
    """Automatically install a Python package if it is missing."""
    module_name = import_name or package_name

    try:
        importlib.import_module(module_name)
        return True
    except ImportError:
        print(f"[!] Required library '{package_name}' is missing.")
        print(f"[+] Installing '{package_name}' automatically...")

        try:
            subprocess.check_call([
                sys.executable,
                "-m",
                "pip",
                "install",
                package_name
            ])
            importlib.import_module(module_name)
            print(f"[+] '{package_name}' installed successfully.")
            return True
        except Exception as error:
            print(f"[-] Could not install '{package_name}': {error}")
            return False


def run_netsh(command):
    """Run a Windows Firewall netsh command."""
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=True
        )
        return True, result.stdout.strip()

    except FileNotFoundError:
        return False, (
            "The 'netsh' command was not found. "
            "This tool is designed for Windows."
        )

    except subprocess.CalledProcessError as error:
        message = error.stderr.strip() or error.stdout.strip()
        return False, message or "Windows Firewall command failed."


def block_ip(ip):
    """Create inbound and outbound firewall rules to block an IP."""
    ip = ip.strip()

    if not ip:
        print("[-] IP address cannot be empty.")
        return

    inbound_rule = f"{RULE_PREFIX}{ip}_IN"
    outbound_rule = f"{RULE_PREFIX}{ip}_OUT"

    print(f"\n[+] Blocking IP: {ip}")

    inbound_command = [
        "netsh", "advfirewall", "firewall", "add", "rule",
        f"name={inbound_rule}",
        "dir=in",
        "action=block",
        f"remoteip={ip}",
        "enable=yes"
    ]

    outbound_command = [
        "netsh", "advfirewall", "firewall", "add", "rule",
        f"name={outbound_rule}",
        "dir=out",
        "action=block",
        f"remoteip={ip}",
        "enable=yes"
    ]

    ok_in, msg_in = run_netsh(inbound_command)
    ok_out, msg_out = run_netsh(outbound_command)

    if ok_in and ok_out:
        print("[+] Inbound block rule created.")
        print("[+] Outbound block rule created.")
        print("[+] Protection rules are active.")
    else:
        print("[-] Failed to create one or more firewall rules.")
        if not ok_in:
            print(f"    Inbound error : {msg_in}")
        if not ok_out:
            print(f"    Outbound error: {msg_out}")
        print("[!] Try running Command Prompt / PowerShell as Administrator.")


def unblock_ip(ip):
    """Remove firewall rules previously created for an IP."""
    ip = ip.strip()

    if not ip:
        print("[-] IP address cannot be empty.")
        return

    inbound_rule = f"{RULE_PREFIX}{ip}_IN"
    outbound_rule = f"{RULE_PREFIX}{ip}_OUT"

    print(f"\n[+] Removing block rules for: {ip}")

    commands = [
        [
            "netsh", "advfirewall", "firewall", "delete", "rule",
            f"name={inbound_rule}"
        ],
        [
            "netsh", "advfirewall", "firewall", "delete", "rule",
            f"name={outbound_rule}"
        ]
    ]

    success = True

    for command in commands:
        ok, message = run_netsh(command)
        if not ok:
            success = False
            print(f"[-] {message}")

    if success:
        print(f"[+] IP unblocked: {ip}")
        print("[+] Firewall rules removed.")


def show_rules():
    """Display firewall rules created by this script."""
    print("\n[+] Looking for The Cyber Bite firewall rules...\n")

    command = [
        "netsh", "advfirewall", "firewall", "show", "rule",
        "name=all"
    ]

    ok, output = run_netsh(command)

    if not ok:
        print(f"[-] {output}")
        return

    lines = output.splitlines()
    found = False

    for index, line in enumerate(lines):
        if RULE_PREFIX.lower() in line.lower():
            found = True
            start = index
            end = min(len(lines), index + 8)

            for item in lines[start:end]:
                print(item)

            print("-" * 60)

    if not found:
        print("[-] No Cyber Bite IP block rules found.")


def show_banner():
    print("""
============================================================
              < SIMPLE PYTHON FIREWALL >

                    THE CYBER BITE
============================================================
     Block • Manage • Review Windows Firewall Rules
============================================================
""")


def main():
    show_banner()

    while True:
        print("\n[1] Block IP Address")
        print("[2] Unblock IP Address")
        print("[3] Show Cyber Bite Firewall Rules")
        print("[4] Exit")

        choice = input("\nSelect an option: ").strip()

        if choice == "1":
            ip = input("Enter IP address to block: ").strip()
            block_ip(ip)

        elif choice == "2":
            ip = input("Enter IP address to unblock: ").strip()
            unblock_ip(ip)

        elif choice == "3":
            show_rules()

        elif choice == "4":
            print("\n[+] Exiting...")
            print(f"[+] Created by {CREATED_BY}")
            break

        else:
            print("[-] Invalid option. Select 1, 2, 3, or 4.")


if __name__ == "__main__":
    main()
