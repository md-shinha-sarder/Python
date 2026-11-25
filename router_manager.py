import copy
import csv
import getpass
import ipaddress
import json
import os
import platform
import random
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
import uuid
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

try:
    import psutil
except ImportError:
    psutil = None

try:
    import select
    import termios
    import tty
    HAS_TERMIOS = True
except ImportError:
    HAS_TERMIOS = False

try:
    import msvcrt
except ImportError:
    msvcrt = None

RAW_SUPPORT = HAS_TERMIOS or msvcrt is not None
VERSION = "2.5"
DEVELOPER = "MD. Shinha Sarder"

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

OS = platform.system()
if OS == "Windows":
    os.system("")

USE_COLOR = (
    (sys.stdout.isatty() or bool(os.environ.get("FORCE_COLOR")))
    and not os.environ.get("NO_COLOR")
    and "--no-color" not in sys.argv
)
INTERACTIVE = sys.stdin.isatty() and sys.stdout.isatty()

STYLES = {
    "cyan": "38;5;74", "purple": "38;5;176", "green": "38;5;78", "blue": "38;5;69",
    "gray": "38;5;244", "white": "97", "red": "38;5;203", "yellow": "38;5;221",
    "orange": "38;5;215", "pink": "38;5;211", "teal": "38;5;80", "head": "1;38;5;46",
    "bold": "1", "dim": "2", "panelbg": "48;5;236",
    "neon": "38;5;46", "amber": "38;5;214", "border": "38;5;35",
}
ANSI_RE = re.compile(r"\033\[[0-9;]*[A-Za-z]")

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "router_data.json")
AIRPORT = "/System/Library/PrivateFrameworks/Apple80211.framework/Versions/Current/Resources/airport"
MAC_PATTERN = r"^([0-9a-fA-F]{1,2}[:-]){5}[0-9a-fA-F]{1,2}$"
SCHEDULE_PATTERN = r"^([01]\d|2[0-3]):[0-5]\d-([01]\d|2[0-3]):[0-5]\d$"

PORTS = {
    21: "ftp", 22: "ssh", 23: "telnet", 53: "dns", 80: "http", 135: "msrpc",
    139: "netbios", 443: "https", 445: "smb", 548: "afp", 554: "rtsp", 631: "ipp",
    3389: "rdp", 5555: "adb", 8008: "cast", 8009: "cast", 8080: "http-alt",
    9100: "printer", 62078: "iphone-sync",
}

VENDORS = {
    "b8:27:eb": "Raspberry Pi", "dc:a6:32": "Raspberry Pi", "e4:5f:01": "Raspberry Pi",
    "00:50:56": "VMware", "00:0c:29": "VMware", "08:00:27": "VirtualBox",
    "f4:f5:d8": "Google", "3c:5a:b4": "Google", "a4:77:33": "Google",
    "f0:18:98": "Apple", "3c:22:fb": "Apple", "a4:83:e7": "Apple", "ac:bc:32": "Apple", "28:cf:e9": "Apple",
    "8c:79:f5": "Samsung", "5c:0a:5b": "Samsung", "f8:04:2e": "Samsung",
    "50:c7:bf": "TP-Link", "14:cc:20": "TP-Link", "a0:f3:c1": "TP-Link", "98:da:c4": "TP-Link",
    "00:e0:fc": "Huawei", "48:46:fb": "Huawei", "70:72:3c": "Huawei",
    "64:09:80": "Xiaomi", "f8:a4:5f": "Xiaomi", "28:6c:07": "Xiaomi",
    "3c:97:0e": "Intel", "a4:c3:f0": "Intel", "8c:8d:28": "Intel",
    "74:c2:46": "Amazon", "fc:65:de": "Amazon",
    "00:17:9a": "D-Link", "1c:7e:e5": "D-Link",
    "a0:40:a0": "Netgear", "9c:3d:cf": "Netgear", "c8:3a:35": "Tenda",
}

VENDOR_CATEGORY = {
    "Apple": "apple", "Samsung": "android", "Xiaomi": "android", "Huawei": "android",
    "Raspberry Pi": "sbc", "VMware": "vm", "VirtualBox": "vm", "Amazon": "iot",
    "TP-Link": "network", "D-Link": "network", "Netgear": "network", "Tenda": "network",
    "Intel": "pc",
}

NAME_RULES = [
    (r"iphone", "Mobile", "iOS"),
    (r"ipad", "Tablet", "iPadOS"),
    (r"macbook|\bmbp|\bmba\b", "Laptop", "macOS"),
    (r"imac|mac-?mini|mac-?pro|mac-?studio", "PC", "macOS"),
    (r"chromebook", "Laptop", "ChromeOS"),
    (r"^desktop-[a-z0-9]{5,}$", "PC", "Windows"),
    (r"^laptop-[a-z0-9]{5,}$", "Laptop", "Windows"),
    (r"^laptop-|laptop|notebook|thinkpad|elitebook|probook|ideapad|latitude|inspiron|vivobook|zenbook", "Laptop", None),
    (r"^desktop-|desktop|workstation|optiplex|^pc-|-pc$|^pc$", "PC", None),
    (r"raspberrypi|raspi|^rpi", "PC", "Linux"),
    (r"android-?tv|mibox|shield", "TV", "Android"),
    (r"apple-?tv", "TV", "tvOS"),
    (r"bravia|smart-?tv|roku|fire-?tv|chromecast|webos|tizen|lg-?tv|samsung-?tv|^tv$|-tv$|^tv-", "TV", "Other"),
    (r"android|galaxy|\bsm-[a-z]\d|redmi|poco|pixel|oneplus|oppo|vivo(?!book)|realme|honor|tecno|infinix|itel|\bmoto|nokia|xiaomi|huawei|\bmi\d", "Mobile", "Android"),
    (r"printer|laserjet|deskjet|officejet|epson|brother|pixma", "Printer", "Other"),
    (r"camera|ipcam|hikvision|dahua|\bcam\b|-cam", "Camera", "Other"),
    (r"playstation|\bps[45]\b|xbox|nintendo", "Game Console", "Other"),
    (r"esp32|esp8266|^esp[-_]|tuya|shelly|sonoff|plug|bulb|alexa|echo|homepod|\bnest|smartthings", "IoT", "Other"),
]

KINDS = ["Mobile", "Tablet", "Laptop", "PC", "TV", "Printer", "Camera", "Game Console", "IoT", "Other"]
ALL_OS = ["Windows", "Linux", "macOS", "Android", "iOS", "iPadOS", "ChromeOS", "tvOS", "Other"]
OS_BY_KIND = {
    "Mobile": ["Android", "iOS", "Other"],
    "Tablet": ["Android", "iPadOS", "Other"],
    "Laptop": ["Windows", "Linux", "macOS", "ChromeOS", "Other"],
    "PC": ["Windows", "Linux", "macOS", "Other"],
}
NON_COMPUTER_KINDS = {"Printer", "Camera", "IoT", "Game Console", "TV"}

ENCRYPTION = {"WPA2-PSK": "psk2", "WPA3-SAE": "sae", "WPA2/WPA3": "sae-mixed", "Open": "none"}
ENCRYPTION_BACK = {
    "psk2": "WPA2-PSK", "psk2+ccmp": "WPA2-PSK", "psk2+aes": "WPA2-PSK",
    "sae": "WPA3-SAE", "sae-mixed": "WPA2/WPA3", "none": "Open",
}

DEFAULT_POLICY = {"blocked": False, "limit_down": 0, "limit_up": 0, "priority": "normal", "schedule": ""}

DEFAULT_DATA = {
    "router_ip": "",
    "driver": {"type": "demo", "user": "root"},
    "router": {
        "wifi": {
            "ssid": "MyWiFi", "security": "WPA2-PSK", "password_set": False, "band": "Dual",
            "channel": "auto", "hidden": False, "tx_power": "high",
        },
        "guest": {"enabled": False, "ssid": "MyWiFi-Guest", "password_set": False, "isolate": True},
        "dhcp": {
            "enabled": True, "start": "192.168.1.100", "end": "192.168.1.199",
            "lease_hours": 24, "gateway": "192.168.1.1", "reservations": {},
        },
        "dns": {"primary": "8.8.8.8", "secondary": "8.8.4.4"},
        "mac_filter": {"mode": "off", "allow": [], "block": []},
        "port_forwards": [],
        "admin": {"user": "admin", "password_set": False, "remote_management": False},
        "system": {"hostname": "router"},
    },
    "policies": {},
    "users": [],
    "logs": [],
}

WIFI_FIELDS = [
    ("ssid", "WiFi name (SSID)", "ssid"),
    ("security", "Security", ("WPA2-PSK", "WPA3-SAE", "WPA2/WPA3", "Open")),
    ("password", "New WiFi password (Enter = keep)", "secret"),
    ("band", "Band", ("2.4GHz", "5GHz", "Dual")),
    ("channel", "Channel (auto or number)", "channel"),
    ("hidden", "Hide SSID", "bool"),
    ("tx_power", "Transmit power", ("low", "medium", "high")),
]
GUEST_FIELDS = [
    ("enabled", "Enable guest network", "bool"),
    ("ssid", "Guest WiFi name", "ssid"),
    ("password", "New guest password (Enter = keep)", "secret"),
    ("isolate", "Isolate guests from each other", "bool"),
]
DHCP_FIELDS = [
    ("enabled", "Enable DHCP server", "bool"),
    ("start", "Pool start IP", "ip"),
    ("end", "Pool end IP", "ip"),
    ("lease_hours", "Lease time (hours)", "hours"),
    ("gateway", "Gateway IP", "ip"),
]
DNS_FIELDS = [
    ("primary", "Primary DNS", "ip"),
    ("secondary", "Secondary DNS", "ip"),
]
ADMIN_FIELDS = [
    ("user", "Admin username", "text"),
    ("password", "New admin password (Enter = keep)", "secret"),
    ("remote_management", "Allow remote management from internet", "bool"),
]

LOGO_FONT = {
    "R": ["### ", "#  #", "### ", "# # ", "#  #"],
    "O": [" ## ", "#  #", "#  #", "#  #", " ## "],
    "U": ["#  #", "#  #", "#  #", "#  #", " ## "],
    "T": ["####", " ## ", " ## ", " ## ", " ## "],
    "E": ["####", "#   ", "### ", "#   ", "####"],
    "M": ["#   #", "## ##", "# # #", "#   #", "#   #"],
    "A": [" ## ", "#  #", "####", "#  #", "#  #"],
    "N": ["#  #", "## #", "# ##", "#  #", "#  #"],
    "G": [" ###", "#   ", "# ##", "#  #", " ## "],
}

TIPS = [
    "Type /setup for a guided first-time setup",
    "Type /kick to disconnect any device from WiFi by its IP",
    "Type /connected to see every real connected IP, then disconnect one",
    "Type /guard to auto-disconnect unknown devices",
    "Type /tools for speed test, DNS test, traceroute and port check",
    "Resize or maximize the window any time, the layout re-centers itself",
    "Type /connect to link your real OpenWrt router",
    "Type /scan to see every device with its type and OS",
    "Type /config to change WiFi name and password on the router",
    "Type /dashboard for a live auto-refreshing view",
    "Type /manage to block, limit or reserve an IP for a device",
    "Every real router change shows a preview and asks first",
]

SERVICES = ["network", "dnsmasq", "firewall", "dropbear", "uhttpd", "odhcpd"]

PLACEHOLDER = 'type a number or /command ...   e.g.  3   or   /scan'


def paint(text, style=None):
    text = str(text)
    if not USE_COLOR or not style:
        return text
    codes = ";".join(STYLES[part] for part in style.split("+") if part in STYLES)
    return f"\033[{codes}m{text}\033[0m" if codes else text


def plain(text):
    return ANSI_RE.sub("", text)


def visible_len(text):
    return len(plain(text))


def say(text="", style=None):
    print(paint(text, style) if style else text)


def good(text):
    print(paint("✔ ", "green") + paint(text, "white"))


def warn(text):
    print(paint("▲ ", "yellow") + paint(text, "yellow"))


def fail(text):
    print(paint("✖ ", "red") + paint(text, "red"))


def heading(text):
    print("\n" + paint("── ", "border") + paint(text, "orange+bold") + paint(" " + "─" * max(4, 50 - len(text)), "border"))


def clear_screen():
    if INTERACTIVE:
        sys.stdout.write("\033[2J\033[H")
        sys.stdout.flush()


def pixel(top, bottom):
    if top is None and bottom is None:
        return " "
    if top is not None and bottom is None:
        glyph, fg, bg = "▀", top, None
    elif top is None:
        glyph, fg, bg = "▄", bottom, None
    elif top == bottom:
        glyph, fg, bg = "█", top, None
    else:
        glyph, fg, bg = "▀", top, bottom
    if not USE_COLOR:
        return glyph
    code = f"38;5;{fg}" + (f";48;5;{bg}" if bg is not None else "")
    return f"\033[{code}m{glyph}\033[0m"


def render_pixels(grid, palette):
    width = max(len(row) for row in grid)
    grid = [row.ljust(width) for row in grid]
    if len(grid) % 2:
        grid.append(" " * width)
    lines = []
    for y in range(0, len(grid), 2):
        lines.append("".join(pixel(palette.get(grid[y][x]), palette.get(grid[y + 1][x])) for x in range(width)))
    return lines


LOGO_COLORS = {"A": 214, "B": 208, "C": 202}


def logo_lines(colors=None):
    rows = ["" for _ in range(6)]
    for index, word in enumerate(("ROUTER", "MANAGER")):
        for letter in word:
            glyph = LOGO_FONT[letter]
            for r in range(5):
                rows[r] += glyph[r].replace("#", "ABC"[r // 2]) + " "
            rows[5] += " " * (len(glyph[0]) + 1)
        if index == 0:
            rows = [row + "   " for row in rows]
    return render_pixels(rows, colors or LOGO_COLORS)


def term_size():
    try:
        size = os.get_terminal_size(sys.__stdout__.fileno())
        return size.columns, size.lines
    except (OSError, ValueError, AttributeError):
        size = shutil.get_terminal_size((100, 30))
        return size.columns, size.lines


def getch(timeout=None):
    if msvcrt:
        if timeout is not None:
            end = time.time() + timeout
            while not msvcrt.kbhit():
                if time.time() >= end:
                    return None
                time.sleep(0.02)
        char = msvcrt.getwch()
        if char in ("\x00", "\xe0"):
            msvcrt.getwch()
            return "special"
        return char
    fd = sys.stdin.fileno()
    if timeout is not None and not select.select([fd], [], [], timeout)[0]:
        return None
    data = os.read(fd, 1)
    if not data:
        raise KeyboardInterrupt
    if data == b"\x1b":
        while select.select([fd], [], [], 0.03)[0] and len(data) < 8:
            data += os.read(fd, 1)
        return "\x1b" if data == b"\x1b" else "special"
    if data[0] >= 0xC0:
        extra = 1 if data[0] < 0xE0 else 2 if data[0] < 0xF0 else 3
        data += os.read(fd, extra)
    return data.decode("utf-8", "replace")


class RawMode:
    def __enter__(self):
        self.old = None
        if HAS_TERMIOS:
            self.fd = sys.stdin.fileno()
            self.old = termios.tcgetattr(self.fd)
            tty.setcbreak(self.fd)
        return self

    def __exit__(self, *exc):
        if self.old is not None:
            termios.tcsetattr(self.fd, termios.TCSADRAIN, self.old)
        return False


def clip(text, width):
    return text if len(text) <= width else text[: max(width - 2, 1)] + ".."


def table(headers, rows, limits=None, colors=None):
    limits = limits or [32] * len(headers)
    colors = colors or [None] * len(headers)
    cells = [[clip(str(c), limits[i]) for i, c in enumerate(row)] for row in rows]
    widths = [max([len(h)] + [len(row[i]) for row in cells]) for i, h in enumerate(headers)]

    def border(left, mid, right):
        return paint(left + mid.join("─" * (w + 2) for w in widths) + right, "border")

    bar = paint("│", "border")

    def line(row, styles):
        parts = [" " + paint(c.ljust(w), s) + " " for c, w, s in zip(row, widths, styles)]
        return bar + bar.join(parts) + bar

    print(border("╭", "┬", "╮"))
    print(line(headers, ["head"] * len(headers)))
    print(border("├", "┼", "┤"))
    for row in cells:
        styles = [color(text) if callable(color) else color for text, color in zip(row, colors)]
        print(line(row, styles))
    print(border("╰", "┴", "╯"))


def value_style(text):
    value = str(text)
    if re.search(r"BLOCKED|UNKNOWN|NO REPLY|DOWN|NOT REGISTERED|not found|unavailable|failed|Not connected", value):
        return "red"
    if re.fullmatch(r"-|none|none found|not set|no|off|OFF|n/a.*|NOT SET", value):
        return "gray"
    if re.fullmatch(r"ONLINE|ON|yes|UP|allowed|set|Registered|Confirmed|High|Online.*|Connected.*|Demo.*", value):
        return "green"
    if re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}(/\d+)?", value):
        return "cyan"
    if re.fullmatch(r"([0-9a-f]{2}:){5}[0-9a-f]{2}", value):
        return "purple"
    if re.search(r"\d+(\.\d+)? ?(ms|%|GB|MB|kbps|KB/s|hours|h)\b", value):
        return "yellow"
    return "white"


def kv_table(title, rows, widths=(24, 64)):
    table([title, "Value"], rows, list(widths), ["purple", value_style])


def state_style(text):
    if "BLOCKED" in text:
        return "red+bold"
    if "UNKNOWN" in text:
        return "orange"
    if text.startswith("Online"):
        return "green"
    return "gray"


def kind_style(text):
    for prefix, style in (
        ("Mobile", "pink"), ("Tablet", "pink"), ("Apple", "pink"), ("Laptop", "purple"),
        ("PC", "cyan"), ("TV", "orange"), ("Printer", "teal"), ("Camera", "yellow"),
        ("Router", "orange"), ("IoT", "teal"), ("Game", "green"), ("Network", "orange"),
    ):
        if text.startswith(prefix):
            return style
    return "gray"


def os_style(text):
    if "?" in text or text in ("Unknown", "Other"):
        return "gray"
    for prefix, style in (
        ("Windows", "blue"), ("Linux", "yellow"), ("macOS", "pink"), ("Android", "green"),
        ("iOS", "white"), ("iPadOS", "white"), ("ChromeOS", "teal"), ("Router", "orange"), ("tvOS", "white"),
    ):
        if text.startswith(prefix):
            return style
    return "white"


def confidence_style(text):
    if text in ("High", "Confirmed", "Registered"):
        return "green"
    if text == "Medium":
        return "yellow"
    return "red"


def ask(prompt, default=""):
    label = paint("? ", "purple") + paint(prompt, "white")
    if default != "":
        label += paint(f" [{default}]", "gray")
    label += paint(": ", "cyan")
    try:
        value = input(label).strip()
    except EOFError:
        print()
        raise SystemExit
    if not sys.stdin.isatty():
        print(value or str(default))
    return value or str(default)


def pause():
    print()
    ask("Press Enter to continue")


def secret(prompt):
    if sys.stdin.isatty():
        return getpass.getpass(paint("? ", "purple") + paint(prompt, "white") + paint(": ", "cyan"))
    return ask(prompt)


def ask_choice(prompt, options, default):
    if default not in options:
        default = options[0]
    lookup = {option.lower(): option for option in options}
    shown = "/".join(options)
    for _ in range(3):
        answer = ask(f"{prompt} ({shown})", default)
        if answer.isdigit() and 1 <= int(answer) <= len(options):
            return options[int(answer) - 1]
        if answer.lower() in lookup:
            return lookup[answer.lower()]
        warn(f"Choose one of: {shown}")
    return default


def ask_yes(prompt, default="n"):
    return ask(f"{prompt} (y/n)", default).lower().startswith("y")


def to_int(text, fallback):
    try:
        return int(text)
    except (ValueError, TypeError):
        return fallback


def valid_ip(text):
    try:
        ipaddress.ip_address(text)
        return True
    except ValueError:
        return False


def run(cmd, timeout=20):
    try:
        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=timeout, shell=isinstance(cmd, str)
        )
        return (result.stdout or "") + (result.stderr or "")
    except Exception as error:
        return f"Error: {error}"


def merge(base, new):
    for key, value in new.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            merge(base[key], value)
        else:
            base[key] = value


def normalize_mac(mac):
    return ":".join(part.zfill(2) for part in re.split(r"[:-]", mac.strip())).lower()


def is_private_mac(mac):
    return bool(mac) and mac != "-" and bool(int(mac[1], 16) & 2)


def vendor_of(mac):
    if not mac or mac == "-":
        return "-"
    if is_private_mac(mac):
        return "Private MAC"
    return VENDORS.get(mac[:8], "Unknown")


def get_gateway():
    if OS == "Windows":
        match = re.search(r"Default Gateway[ .:]+(\d+\.\d+\.\d+\.\d+)", run("ipconfig"))
    elif OS == "Darwin":
        match = re.search(r"gateway:\s*(\S+)", run("route -n get default"))
    else:
        match = re.search(r"default via (\S+)", run("ip route"))
    return match.group(1) if match else ""


def dns_servers():
    if OS == "Windows":
        return re.findall(r"DNS Servers[ .:]+(\d+\.\d+\.\d+\.\d+)", run("ipconfig /all"))
    try:
        with open("/etc/resolv.conf") as file:
            return re.findall(r"nameserver\s+(\S+)", file.read())
    except OSError:
        return []


def public_ip():
    try:
        with urllib.request.urlopen("https://api.ipify.org", timeout=4) as response:
            return response.read().decode().strip()
    except Exception:
        return "unavailable (no internet)"


def local_network():
    ip = "0.0.0.0"
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        ip = sock.getsockname()[0]
    except OSError:
        try:
            ip = socket.gethostbyname(socket.gethostname())
        except OSError:
            pass
    finally:
        sock.close()
    mask, iface = "255.255.255.0", "-"
    if psutil:
        for name, addresses in psutil.net_if_addrs().items():
            for address in addresses:
                if address.family == socket.AF_INET and address.address == ip:
                    mask = address.netmask or mask
                    iface = name
    return ip, mask, iface


def local_mac():
    node = uuid.getnode()
    return ":".join(f"{(node >> shift) & 0xff:02x}" for shift in range(40, -1, -8))


def current_wifi():
    ssid, signal = "Not connected", "-"
    if OS == "Windows":
        out = run("netsh wlan show interfaces")
        name = re.search(r"^\s*SSID\s*:\s*(.+)$", out, re.M)
        level = re.search(r"Signal\s*:\s*(\d+)%", out)
        if name:
            ssid = name.group(1).strip()
        if level:
            signal = level.group(1) + "%"
    elif OS == "Darwin":
        out = run(AIRPORT + " -I")
        name = re.search(r"\sSSID:\s*(.+)", out)
        level = re.search(r"agrCtlRSSI:\s*(-?\d+)", out)
        if name:
            ssid = name.group(1).strip()
        if level:
            signal = level.group(1) + " dBm"
    elif shutil.which("nmcli"):
        for line in run(["nmcli", "-t", "-f", "ACTIVE,SSID,SIGNAL", "dev", "wifi"]).splitlines():
            if line.startswith("yes:"):
                parts = line.split(":")
                ssid, signal = parts[1], parts[2] + "%"
                break
    return ssid, signal


def os_name():
    if OS == "Linux":
        try:
            return platform.freedesktop_os_release().get("PRETTY_NAME", "Linux")
        except (AttributeError, OSError):
            return "Linux"
    if OS == "Darwin":
        return "macOS " + platform.mac_ver()[0]
    return f"Windows {platform.release()}"


def os_family():
    return {"Windows": "Windows", "Darwin": "macOS", "Linux": "Linux"}.get(OS, "Other")


def kernel_name():
    if OS == "Windows":
        return "NT " + platform.version()
    return f"{platform.system()} {platform.release()}"


def local_kind():
    if psutil and hasattr(psutil, "sensors_battery"):
        try:
            return "Laptop" if psutil.sensors_battery() else "PC"
        except Exception:
            pass
    return "PC"


def signal_text(dbm):
    try:
        value = int(dbm)
    except (TypeError, ValueError):
        return "-"
    level = 4 if value >= -50 else 3 if value >= -60 else 2 if value >= -70 else 1
    return "▂▄▆█"[:level].ljust(4) + f" {value} dBm"


def signal_style(text):
    match = re.search(r"(-\d+) dBm", text)
    if not match:
        return "gray"
    value = int(match.group(1))
    return "green" if value >= -60 else "yellow" if value >= -70 else "red"


def speed_bar(value, limit=300):
    filled = min(30, int(30 * min(value, limit) / limit))
    return "█" * filled + "░" * (30 - filled)


def tcp_latency(host="1.1.1.1", port=443, count=4):
    times = []
    for _ in range(count):
        start = time.time()
        sock = socket.socket()
        sock.settimeout(2)
        try:
            sock.connect((host, port))
            times.append((time.time() - start) * 1000)
        except OSError:
            pass
        finally:
            sock.close()
    return times


def http_download_mbps(seconds=8):
    request = urllib.request.Request(
        "https://speed.cloudflare.com/__down?bytes=40000000", headers={"User-Agent": "router-manager"}
    )
    start = time.time()
    total = 0
    with urllib.request.urlopen(request, timeout=10) as response:
        while time.time() - start < seconds:
            chunk = response.read(65536)
            if not chunk:
                break
            total += len(chunk)
    return total * 8 / max(time.time() - start, 0.001) / 1e6


def http_upload_mbps(size=3000000):
    request = urllib.request.Request(
        "https://speed.cloudflare.com/__up", data=os.urandom(size), method="POST",
        headers={"User-Agent": "router-manager", "Content-Type": "application/octet-stream"},
    )
    start = time.time()
    with urllib.request.urlopen(request, timeout=20) as response:
        response.read()
    return size * 8 / max(time.time() - start, 0.001) / 1e6


def ping_once(ip):
    if OS == "Windows":
        cmd = ["ping", "-n", "1", "-w", "800", ip]
    elif OS == "Darwin":
        cmd = ["ping", "-c", "1", "-W", "800", ip]
    else:
        cmd = ["ping", "-c", "1", "-W", "1", ip]
    out = run(cmd, 6)
    ttl = re.search(r"ttl[=:]\s*(\d+)", out, re.I)
    ms = re.search(r"time[=<]\s*([\d.]+)", out, re.I)
    if not ttl:
        return False, None, None
    return True, int(ttl.group(1)), float(ms.group(1)) if ms else 0.0


def ping_stats(host, count=4):
    times, ttl = [], None
    for _ in range(count):
        alive, value, ms = ping_once(host)
        if alive:
            times.append(ms)
            ttl = value
    return {
        "sent": count,
        "got": len(times),
        "loss": (count - len(times)) * 100 // count,
        "min": min(times) if times else None,
        "avg": sum(times) / len(times) if times else None,
        "max": max(times) if times else None,
        "ttl": ttl,
    }


def fmt_ms(value):
    return "-" if value is None else f"{value:.1f} ms"


def human_uptime(seconds):
    seconds = int(seconds or 0)
    days, rest = divmod(seconds, 86400)
    hours, rest = divmod(rest, 3600)
    return f"{days}d {hours}h {rest // 60}m"


def arp_table():
    found = {}
    outputs = [run("arp -a")]
    if OS == "Linux":
        outputs.append(run(["ip", "neigh"]))
    for out in outputs:
        for line in out.splitlines():
            ip = re.search(r"\b(\d{1,3}(?:\.\d{1,3}){3})\b", line)
            mac = re.search(r"\b([0-9a-fA-F]{1,2}(?:[:-][0-9a-fA-F]{1,2}){5})\b", line)
            if not ip or not mac:
                continue
            address, hw = ip.group(1), normalize_mac(mac.group(1))
            if hw == "ff:ff:ff:ff:ff:ff" or hw.startswith("01:00:5e") or address.endswith(".255"):
                continue
            found[address] = hw
    return found


def open_ports(ip):
    found = []
    for port in PORTS:
        sock = socket.socket()
        sock.settimeout(0.25)
        try:
            if sock.connect_ex((ip, port)) == 0:
                found.append(port)
        except OSError:
            pass
        finally:
            sock.close()
    return found


def resolve(ip):
    try:
        return socket.gethostbyaddr(ip)[0]
    except (OSError, UnicodeError):
        return "-"


def os_from_ports(found, ttl):
    if 62078 in found:
        return "iOS"
    if 5555 in found:
        return "Android"
    if 548 in found:
        return "macOS"
    if found & {135, 3389}:
        return "Windows"
    if 445 in found and 22 not in found and (ttl is None or 64 < ttl <= 128):
        return "Windows"
    if 22 in found and ttl is not None and ttl <= 64:
        return "Linux"
    if ttl is not None and 64 < ttl <= 128:
        return "Windows"
    return None


def kind_from_ports(found):
    if found & {9100, 631}:
        return "Printer"
    if 554 in found:
        return "Camera"
    if found & {8008, 8009}:
        return "TV"
    if 62078 in found or 5555 in found:
        return "Mobile"
    if found & {135, 3389, 548}:
        return "PC/Laptop"
    return None


def classify(role, host, vendor, ttl, ports):
    if role == "Router":
        return {"kind": "Router", "os": "Router firmware", "confidence": "High"}
    name = host.lower().split(".")[0] if host and host != "-" else ""
    found = set(ports)
    kind, family, confidence = None, None, "Low"
    for pattern, rule_kind, rule_os in NAME_RULES:
        if re.search(pattern, name):
            kind, family, confidence = rule_kind, rule_os, "High"
            break
    port_family = os_from_ports(found, ttl)
    if family is None and port_family:
        family = port_family
        confidence = "High" if kind else "Medium"
    if kind is None:
        kind = kind_from_ports(found)
        if kind:
            confidence = "Medium"
    category = VENDOR_CATEGORY.get(vendor)
    if kind is None:
        if category == "android":
            kind, family, confidence = "Mobile", "Android", "Medium"
        elif category == "apple":
            if family == "iOS":
                kind = "Mobile"
            elif family == "macOS":
                kind = "PC/Laptop"
            else:
                kind, family, confidence = "Apple device", "iOS / macOS", "Low"
        elif category == "sbc":
            kind, family, confidence = "PC", "Linux", "High"
        elif category == "network":
            kind, family, confidence = "Network Device", "Router firmware", "Medium"
        elif category == "vm":
            kind, confidence = "VM", "Medium"
        elif category == "iot":
            kind, family, confidence = "IoT", "Other", "Medium"
        elif category == "pc":
            kind, confidence = "PC/Laptop", "Medium"
    if kind is None and ttl is not None:
        if 64 < ttl <= 128:
            kind, family, confidence = "PC/Laptop", family or "Windows", "Medium"
        elif ttl <= 64 and vendor == "Private MAC" and not found:
            kind, family, confidence = "Mobile?", "Android / iOS?", "Low"
        elif ttl <= 64 and 22 in found:
            kind, family, confidence = "PC/Server", "Linux", "Medium"
    if kind in NON_COMPUTER_KINDS and family in (None, "Windows", "Linux"):
        family = "Other"
    if kind in ("Mobile", "Tablet") and family in (None, "Windows", "Linux"):
        family = "Android / iOS?"
    if kind in ("Laptop", "PC", "PC/Laptop", "PC/Server") and family is None:
        family = "Linux / macOS?" if ttl is not None and ttl <= 64 else "Unknown"
    return {"kind": kind or "Unknown", "os": family or "Unknown", "confidence": confidence}


def classify_device(device):
    if device["role"] == "This PC":
        return device
    device.update(classify(device["role"], device["host"], vendor_of(device["mac"]), device["ttl"], device["ports"]))
    return device


def new_device(ip, mac, host="-", role="Device", ttl=None, ms=None, alive=True, source="scan"):
    device = {
        "ip": ip, "mac": mac or "-", "host": host or "-", "kernel": "n/a (remote)",
        "ttl": ttl, "ms": ms, "ports": [], "role": role, "source": source,
        "state": "Online" if alive else "Seen (no ping)", "os_detail": "",
        "wifi": None, "signal": None,
        "kind": "Unknown", "os": "Unknown", "confidence": "Low",
    }
    return classify_device(device)


def local_device(ip):
    return {
        "ip": ip, "mac": local_mac(), "host": socket.gethostname(),
        "kernel": kernel_name(), "ttl": None, "ms": 0.0, "ports": [], "role": "This PC",
        "source": "local", "state": "Online", "os_detail": os_name(),
        "wifi": None, "signal": None,
        "kind": local_kind(), "os": os_family(), "confidence": "Confirmed",
    }


def enrich(device):
    if device["role"] == "This PC":
        return device
    if device["host"] == "-":
        device["host"] = resolve(device["ip"])
    device["ports"] = open_ports(device["ip"])
    return classify_device(device)


def inspect(ip, ping, mac, my_ip, gateway, deep):
    if ip == my_ip:
        return local_device(ip)
    alive, ttl, ms = ping
    device = new_device(ip, mac, "-", "Router" if ip == gateway else "Device", ttl, ms, alive)
    return enrich(device) if deep and alive else device


def deep_scan(ip):
    if not shutil.which("nmap"):
        return "nmap is not installed. Install nmap and run as admin/root for OS and kernel detection."
    out = run(["nmap", "-O", "--osscan-guess", "-Pn", ip], 180)
    keys = ("OS details", "Running", "Aggressive OS guesses", "Device type", "Network Distance", "TCP/IP fingerprinting")
    lines = [line.strip() for line in out.splitlines() if line.strip().startswith(keys)]
    return "\n".join(lines) or out.strip()[-500:]


def guess_kind_choice(kind):
    base = kind.rstrip("?")
    if base.startswith("PC"):
        return "PC"
    if base in KINDS:
        return base
    if base == "Apple device":
        return "Mobile"
    if base == "VM":
        return "PC"
    return "Other"


def guess_os_choice(family, options):
    for option in options:
        if family.lower().startswith(option.lower()):
            return option
    return options[0]


class Driver:
    name = "demo"
    live = False
    user = ""
    board = None

    def test(self):
        return True, "Demo mode: no real router is connected. Settings are saved in this tool only."

    def clients(self):
        return []

    def kick(self, mac, seconds=60):
        return True, f"Demo: disconnect of {mac} simulated for {seconds}s (connect a real router with /connect to really disconnect)."

    def log_lines(self, count=40):
        raise RuntimeError("Connect to a real router first (type /connect).")

    def restart_service(self, name):
        return True, f"Demo: restart of '{name}' simulated."

    def reboot(self):
        return True, "Demo: reboot simulated."

    def apply(self, section, data):
        return True, f"'{section}' saved (demo mode, nothing sent to a real router)."

    def plan(self, section, data):
        return None

    def execute(self, plan):
        return False, "Not supported."

    def status(self):
        raise RuntimeError("Connect to a real router first (type /connect).")

    def pull(self):
        raise RuntimeError("Connect to a real router first (type /connect).")


class OpenWrtDriver(Driver):
    name = "openwrt"
    live = True

    def __init__(self, ip, user, password):
        self.url = f"http://{ip}/ubus"
        self.user = user
        self.password = password
        self.session = "0" * 32
        self.counter = 0
        self.board = None

    def rpc(self, method, params):
        self.counter += 1
        body = json.dumps({"jsonrpc": "2.0", "id": self.counter, "method": method, "params": params}).encode()
        request = urllib.request.Request(self.url, body, {"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=8) as response:
            reply = json.loads(response.read().decode())
        if "error" in reply:
            raise RuntimeError(reply["error"].get("message", "ubus error"))
        return reply["result"]

    def call(self, obj, method, args=None):
        result = self.rpc("call", [self.session, obj, method, args or {}])
        if result[0] != 0:
            raise RuntimeError(f"ubus {obj}.{method} failed (code {result[0]})")
        return result[1] if len(result) > 1 else {}

    def login(self):
        self.session = "0" * 32
        data = self.call("session", "login", {"username": self.user, "password": self.password, "timeout": 3600})
        self.session = data["ubus_rpc_session"]

    def test(self):
        try:
            self.login()
            self.board = self.call("system", "board")
            release = self.board.get("release", {}).get("description", "OpenWrt")
            return True, f"Connected: {self.board.get('hostname', 'router')} ({self.board.get('model', 'unknown model')}), {release}"
        except Exception as error:
            return False, f"Connection failed: {error}"

    def hostapd_objects(self):
        listing = self.rpc("list", [self.session, "hostapd.*"])
        return sorted(listing.keys()) if isinstance(listing, dict) else []

    def clients(self):
        self.login()
        clients = {}
        try:
            leases = self.call("luci-rpc", "getDHCPLeases").get("dhcp_leases", [])
        except RuntimeError:
            leases = []
        for lease in leases:
            mac = normalize_mac(lease.get("macaddr", ""))
            if mac:
                clients[mac] = {
                    "mac": mac, "ip": lease.get("ipaddr", ""), "host": lease.get("hostname") or "-",
                    "online": False, "wifi": None, "signal": None,
                }
        for interface in self.hostapd_objects():
            try:
                associated = self.call(interface, "get_clients").get("clients", {})
            except RuntimeError:
                continue
            for raw_mac, info in associated.items():
                mac = normalize_mac(raw_mac)
                entry = clients.setdefault(
                    mac, {"mac": mac, "ip": "", "host": "-", "online": True, "wifi": None, "signal": None}
                )
                entry["online"] = True
                entry["wifi"] = interface.replace("hostapd.", "")
                entry["signal"] = info.get("signal")
        return list(clients.values())

    def kick(self, mac, seconds=60):
        self.login()
        done = 0
        for interface in self.hostapd_objects():
            try:
                self.call(interface, "del_client", {"addr": mac, "reason": 5, "deauth": True, "ban_time": int(seconds) * 1000})
                done += 1
            except RuntimeError:
                continue
        if done:
            return True, f"Disconnected {mac} from WiFi. It cannot reconnect for {seconds} seconds."
        return False, "Device is not connected to any WiFi interface on the router (wired or already offline)."

    def log_lines(self, count=40):
        self.login()
        data = self.call("log", "read", {"lines": count, "stream": False, "oneshot": True})
        names = ["emerg", "alert", "crit", "err", "warn", "notice", "info", "debug"]
        lines = []
        for entry in data.get("log", []):
            level = to_int(entry.get("priority"), 6)
            lines.append(f"[{names[level] if 0 <= level < 8 else level}] {str(entry.get('msg', '')).strip()}")
        return lines

    def restart_service(self, name):
        if name not in SERVICES:
            raise RuntimeError("Unknown service.")
        self.login()
        self.call("rc", "init", {"name": name, "action": "restart"})
        return True, f"Service '{name}' restarted on the router."

    def plan_system(self, data):
        sections = self.uci_values("system", "system")
        if not sections:
            raise RuntimeError("No system section found in /etc/config/system.")
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9\-]{0,62}", data["hostname"]):
            raise RuntimeError("Invalid hostname.")
        return {
            "ops": [("set", "system", sorted(sections)[0], {"hostname": data["hostname"]})],
            "reload": [("system", "reload")], "notes": [], "warning": "",
        }

    def reboot(self):
        self.login()
        self.call("system", "reboot")
        return True, "Reboot command sent to the router."

    def apply(self, section, data):
        plan = self.plan(section, data)
        if plan is None:
            return False, f"'{section}' saved in this tool only; the router driver cannot push it."
        return self.execute(plan)

    def uci_values(self, config, kind):
        try:
            return self.call("uci", "get", {"config": config, "type": kind}).get("values", {})
        except RuntimeError:
            return {}

    def lan_network(self):
        lan = self.uci_values("network", "interface").get("lan", {})
        address = lan.get("ipaddr", "")
        if isinstance(address, list):
            address = address[0] if address else ""
        address = str(address)
        if not address:
            raise RuntimeError("Cannot read the router LAN address from /etc/config/network.")
        if "/" in address:
            return ipaddress.ip_network(address, strict=False), address.split("/")[0]
        mask = str(lan.get("netmask") or "255.255.255.0")
        return ipaddress.ip_network(f"{address}/{mask}", strict=False), address

    def ap_ifaces(self, guest=False):
        found = []
        for name, values in self.uci_values("wireless", "wifi-iface").items():
            if values.get("mode", "ap") != "ap":
                continue
            is_guest = "guest" in name.lower() or "guest" in str(values.get("network", "")).lower()
            if is_guest == guest:
                found.append((name, values))
        return found

    def plan(self, section, data):
        handler = getattr(self, f"plan_{section}", None)
        if handler is None:
            return None
        self.login()
        return handler(data)

    def plan_wifi(self, data):
        interfaces = self.ap_ifaces()
        if not interfaces:
            raise RuntimeError("No main WiFi access-point interface found in /etc/config/wireless.")
        encryption = ENCRYPTION.get(data["security"], "psk2")
        password = data.get("password")
        if encryption != "none" and not password and not any(v.get("key") for _, v in interfaces):
            raise RuntimeError("This security mode needs a WiFi password. Enter a new password.")
        ops = []
        for name, _ in interfaces:
            values = {"ssid": data["ssid"], "encryption": encryption, "hidden": "1" if data["hidden"] else "0"}
            if password and encryption != "none":
                values["key"] = password
            ops.append(("set", "wireless", name, values))
        channel = str(data["channel"])
        for name, radio in self.uci_values("wireless", "wifi-device").items():
            band = radio.get("band", "")
            if channel == "auto":
                ops.append(("set", "wireless", name, {"channel": "auto"}))
            elif channel.isdigit() and ((band == "2g" and int(channel) <= 14) or (band in ("5g", "6g") and int(channel) > 14)):
                ops.append(("set", "wireless", name, {"channel": channel}))
        return {
            "ops": ops,
            "reload": [("network", "reload")],
            "notes": ["Band selection and transmit power are kept in this tool only."],
            "warning": "WiFi restarts. Devices (maybe including this computer) disconnect for about 20 seconds.",
        }

    def plan_guest(self, data):
        interfaces = self.ap_ifaces(guest=True)
        if not interfaces:
            raise RuntimeError(
                "No guest WiFi interface exists on the router. Create the guest network on the router once; "
                "this tool controls it after that."
            )
        ops = []
        for name, _ in interfaces:
            values = {
                "ssid": data["ssid"],
                "disabled": "0" if data["enabled"] else "1",
                "isolate": "1" if data["isolate"] else "0",
            }
            if data.get("password"):
                values["key"] = data["password"]
            ops.append(("set", "wireless", name, values))
        return {
            "ops": ops, "reload": [("network", "reload")], "notes": [],
            "warning": "WiFi restarts for a few seconds.",
        }

    def plan_dhcp(self, data):
        if "lan" not in self.uci_values("dhcp", "dhcp"):
            raise RuntimeError("DHCP section 'lan' not found in /etc/config/dhcp.")
        network, router_ip = self.lan_network()
        start, end = ipaddress.ip_address(data["start"]), ipaddress.ip_address(data["end"])
        if start not in network or end not in network:
            raise RuntimeError(f"Pool must be inside the router LAN {network}.")
        if end < start:
            raise RuntimeError("Pool end is lower than pool start.")
        offset = int(start) - int(network.network_address)
        limit = int(end) - int(start) + 1
        ops = [("set", "dhcp", "lan", {
            "start": str(offset), "limit": str(limit),
            "leasetime": f"{data['lease_hours']}h", "ignore": "0" if data["enabled"] else "1",
        })]
        for name in self.uci_values("dhcp", "host"):
            if name.startswith("rm_host_"):
                ops.append(("delete", "dhcp", name))
        for mac, ip in data.get("reservations", {}).items():
            if valid_ip(ip) and ipaddress.ip_address(ip) in network:
                label = "device-" + mac.replace(":", "")[-6:]
                ops.append(("add", "dhcp", "host", "rm_host_" + mac.replace(":", ""), {"name": label, "mac": mac, "ip": ip}))
        notes = []
        if data["gateway"] != router_ip:
            notes.append(f"Gateway ({data['gateway']}) differs from router LAN IP ({router_ip}); not pushed for safety.")
        return {"ops": ops, "reload": [("dnsmasq", "restart")], "notes": notes, "warning": ""}

    def plan_dns(self, data):
        if not (valid_ip(data["primary"]) and valid_ip(data["secondary"])):
            raise RuntimeError("DNS addresses are not valid.")
        ops = [("set", "dhcp", "lan", {"dhcp_option": [f"6,{data['primary']},{data['secondary']}"]})]
        if "wan" in self.uci_values("network", "interface"):
            ops.append(("set", "network", "wan", {"peerdns": "0", "dns": [data["primary"], data["secondary"]]}))
        return {"ops": ops, "reload": [("network", "reload"), ("dnsmasq", "restart")], "notes": [], "warning": ""}

    def plan_mac_filter(self, data):
        interfaces = self.ap_ifaces()
        if not interfaces:
            raise RuntimeError("No main WiFi access-point interface found.")
        mode = data["mode"]
        if mode == "allow" and not data["allow"]:
            raise RuntimeError("Allow mode with an empty list would lock everyone out.")
        mapping = {"off": ("disable", []), "allow": ("allow", data["allow"]), "block": ("deny", data["block"])}
        filter_mode, entries = mapping[mode]
        ops = []
        for name, _ in interfaces:
            values = {"macfilter": filter_mode}
            if entries:
                values["maclist"] = [mac.upper() for mac in entries]
            ops.append(("set", "wireless", name, values))
        return {
            "ops": ops, "reload": [("network", "reload")], "notes": [],
            "warning": "WiFi restarts for a few seconds." if mode != "off" else "",
        }

    def plan_port_forwards(self, rules):
        ops = []
        for name in self.uci_values("firewall", "redirect"):
            if name.startswith("rm_fwd_"):
                ops.append(("delete", "firewall", name))
        for number, rule in enumerate(rules, 1):
            proto = "tcp udp" if rule["proto"] == "both" else rule["proto"]
            ops.append(("add", "firewall", "redirect", f"rm_fwd_{number}", {
                "name": rule["name"], "target": "DNAT", "src": "wan", "dest": "lan", "proto": proto,
                "src_dport": str(rule["ext_port"]), "dest_ip": rule["int_ip"], "dest_port": str(rule["int_port"]),
            }))
        return {"ops": ops, "reload": [("firewall", "reload")], "notes": [], "warning": ""}

    def execute(self, plan):
        self.login()
        touched = []
        try:
            for op in plan["ops"]:
                if op[0] == "set":
                    self.call("uci", "set", {"config": op[1], "section": op[2], "values": op[3]})
                elif op[0] == "add":
                    self.call("uci", "add", {"config": op[1], "type": op[2], "name": op[3], "values": op[4]})
                else:
                    self.call("uci", "delete", {"config": op[1], "section": op[2]})
                if op[1] not in touched:
                    touched.append(op[1])
            for config in touched:
                self.call("uci", "commit", {"config": config})
        except Exception as error:
            for config in touched:
                try:
                    self.call("uci", "revert", {"config": config})
                except Exception:
                    pass
            return False, f"Router rejected the change; pending edits were reverted ({error})."
        reloaded = []
        for service, action in plan["reload"]:
            try:
                self.call("rc", "init", {"name": service, "action": action})
                reloaded.append(service)
            except RuntimeError:
                pass
        return True, f"Applied {len(plan['ops'])} change(s) on the router; services reloaded: {', '.join(reloaded) or 'none'}."

    def status(self):
        self.login()
        board = self.call("system", "board")
        info = self.call("system", "info")
        try:
            interfaces = self.call("network.interface", "dump").get("interface", [])
        except RuntimeError:
            interfaces = []
        try:
            wireless = self.call("network.wireless", "status")
        except RuntimeError:
            wireless = {}
        return {"board": board, "info": info, "interfaces": interfaces, "wireless": wireless, "clients": self.clients()}

    def pull(self):
        self.login()
        result = {}
        interfaces = self.ap_ifaces()
        radios = self.uci_values("wireless", "wifi-device")
        if interfaces:
            values = interfaces[0][1]
            channels = [str(r.get("channel", "auto")) for r in radios.values()]
            bands = [r.get("band", "") for r in radios.values()]
            band = "Dual" if len(radios) > 1 else {"2g": "2.4GHz", "5g": "5GHz"}.get(bands[0] if bands else "", "Dual")
            result["wifi"] = {
                "ssid": values.get("ssid", ""),
                "security": ENCRYPTION_BACK.get(str(values.get("encryption", "none")), "WPA2-PSK"),
                "password_set": bool(values.get("key")),
                "hidden": values.get("hidden") == "1",
                "channel": channels[0] if channels else "auto",
                "band": band,
            }
            macfilter = values.get("macfilter", "disable")
            maclist = [normalize_mac(m) for m in (values.get("maclist") or [])]
            mac_filter = {"mode": {"allow": "allow", "deny": "block"}.get(macfilter, "off")}
            if macfilter == "allow":
                mac_filter["allow"] = maclist
            if macfilter == "deny":
                mac_filter["block"] = maclist
            result["mac_filter"] = mac_filter
        guests = self.ap_ifaces(guest=True)
        if guests:
            values = guests[0][1]
            result["guest"] = {
                "enabled": values.get("disabled") != "1",
                "ssid": values.get("ssid", ""),
                "isolate": values.get("isolate") == "1",
                "password_set": bool(values.get("key")),
            }
        lan = self.uci_values("dhcp", "dhcp").get("lan")
        if lan:
            network, router_ip = self.lan_network()
            start = to_int(lan.get("start"), 100)
            limit = to_int(lan.get("limit"), 150)
            base = int(network.network_address)
            lease = str(lan.get("leasetime", "12h"))
            match = re.match(r"^(\d+)([smhdw]?)$", lease)
            hours = 12
            if match:
                factor = {"s": 1 / 3600, "m": 1 / 60, "h": 1, "d": 24, "w": 168, "": 1 / 3600}[match.group(2)]
                hours = max(1, int(int(match.group(1)) * factor))
            reservations = {}
            for host in self.uci_values("dhcp", "host").values():
                if host.get("mac") and host.get("ip"):
                    reservations[normalize_mac(str(host["mac"]))] = host["ip"]
            result["dhcp"] = {
                "enabled": lan.get("ignore") != "1",
                "start": str(ipaddress.ip_address(base + start)),
                "end": str(ipaddress.ip_address(base + start + limit - 1)),
                "lease_hours": hours,
                "gateway": router_ip,
                "reservations": reservations,
            }
            options = lan.get("dhcp_option", [])
            options = [options] if isinstance(options, str) else options
            for option in options:
                if str(option).startswith("6,"):
                    servers = str(option).split(",")[1:]
                    if servers:
                        result["dns"] = {"primary": servers[0], "secondary": servers[1] if len(servers) > 1 else servers[0]}
        rules = []
        for name, values in self.uci_values("firewall", "redirect").items():
            port = str(values.get("src_dport", ""))
            if values.get("target", "DNAT") != "DNAT" or not port.isdigit():
                continue
            proto = str(values.get("proto", "tcp udp"))
            proto = "both" if "tcp" in proto and "udp" in proto else ("udp" if "udp" in proto else "tcp")
            rules.append({
                "name": values.get("name", name), "proto": proto, "ext_port": int(port),
                "int_ip": values.get("dest_ip", ""), "int_port": to_int(values.get("dest_port", port), int(port)),
            })
        result["port_forwards"] = rules
        system = self.uci_values("system", "system")
        if system:
            hostname = system[sorted(system)[0]].get("hostname")
            if hostname:
                result["system"] = {"hostname": hostname}
        return result


class Store:
    def __init__(self):
        self.data = copy.deepcopy(DEFAULT_DATA)
        if os.path.exists(DATA_FILE):
            try:
                with open(DATA_FILE) as file:
                    merge(self.data, json.load(file))
            except (OSError, ValueError):
                pass
        for user in self.data["users"]:
            user.setdefault("os", "Other")
            if user.pop("blocked", False):
                self.data["policies"].setdefault(user["mac"], dict(DEFAULT_POLICY))["blocked"] = True

    def save(self):
        with open(DATA_FILE, "w") as file:
            json.dump(self.data, file, indent=2)

    def log(self, text):
        self.data["logs"].append(f"{datetime.now():%Y-%m-%d %H:%M:%S}  {text}")
        self.data["logs"] = self.data["logs"][-500:]
        self.save()


class Manager:
    def __init__(self):
        first_run = not os.path.exists(DATA_FILE)
        self.store = Store()
        self.devices = []
        self.driver = Driver()
        self.message = ("First run? Type /setup", "yellow") if first_run else ("", "red")
        if not self.store.data["router_ip"]:
            self.store.data["router_ip"] = get_gateway()
            self.store.save()

    def config(self):
        return self.store.data["router"]

    def router_ip(self):
        return self.store.data["router_ip"] or get_gateway()

    def user_map(self):
        return {u["mac"]: u for u in self.store.data["users"]}

    def policy(self, mac):
        return self.store.data["policies"].setdefault(mac, dict(DEFAULT_POLICY))

    def profile(self, device):
        user = self.user_map().get(device["mac"])
        if user:
            return user["type"], user["os"], "Registered"
        return device["kind"], device["os"], device["confidence"]

    def device_name(self, device):
        user = self.user_map().get(device["mac"])
        return user["name"] if user else device["host"]

    def device_state(self, device):
        known = "Known" if device["mac"] in self.user_map() else "UNKNOWN"
        blocked = self.store.data["policies"].get(device["mac"], {}).get("blocked")
        return f"{device['state']} / {known}" + (" / BLOCKED" if blocked else "")

    def show_banner(self):
        cols, _ = term_size()
        print()
        for line in logo_lines():
            print(" " * max(0, (cols - visible_len(line)) // 2) + line)
        credit = paint("Developer: ", "gray") + paint(DEVELOPER, "white")
        print()
        print(" " * max(0, (cols - visible_len(credit)) // 2) + credit)
        print()
    def show_status(self):
        if self.driver.live and self.driver.board:
            name = f"{self.driver.board.get('hostname', 'router')} ({self.driver.board.get('model', 'unknown model')})"
            print(paint("● ", "blue") + paint("Connected to real router: ", "white") + paint(name, "green"))
        else:
            print(paint("● ", "yellow") + paint("Demo mode: no real router connected (type /connect).", "yellow"))
        user = self.driver.user if self.driver.live else getpass.getuser()
        print(paint("● ", "blue") + paint("Logged in as user: ", "white") + paint(user, "cyan"))
        ssid, signal = current_wifi()
        print(paint("● ", "blue") + paint("WiFi: ", "white") + paint(ssid, "purple") + paint(f" ({signal})", "gray")
              + paint("   Router IP: ", "white") + paint(self.router_ip() or "unknown", "cyan"))

    def show_prompt_path(self):
        tag = f"{self.driver.name}@{self.router_ip() or 'unknown'}"
        print()
        print(paint("~/router-manager ", "white+bold") + paint("[", "gray") + paint(tag, "green") + paint("]", "gray"))

    def read_command(self):
        return ask("Select option")

    def menu_blocks(self):
        blocks = []
        number = 1
        for title, items in MENU_GROUPS:
            block = [paint(title, "orange+bold")]
            for label, _, _ in items:
                block.append(paint(f"{number:>2}", "neon+bold") + paint(" · ", "border") + paint(label, "white"))
                number += 1
            blocks.append(block)
        return blocks

    def menu_lines(self):
        blocks = self.menu_blocks()
        left = blocks[0] + [""] + blocks[1]
        right = blocks[2] + [""] + blocks[3] + ["", paint(" 0", "neon+bold") + paint(" · ", "border") + paint("Exit", "white")]
        rows = max(len(left), len(right))
        left += [""] * (rows - len(left))
        right += [""] * (rows - len(right))
        return [l + " " * (38 - visible_len(l)) + r for l, r in zip(left, right)]

    def show_menu(self):
        cols, _ = term_size()
        if cols >= 76:
            for line in self.menu_lines():
                print(" " + line)
            return
        for block in self.menu_blocks():
            for line in block:
                print(" " + line)
        print(" " + paint(" 0", "neon+bold") + paint(" · ", "border") + paint("Exit", "white"))

    def status_text(self):
        if self.driver.live and self.driver.board:
            return paint("● ", "green") + paint(f"{self.driver.board.get('hostname', 'router')} connected", "gray")
        return paint("● ", "yellow") + paint("demo mode", "gray")

    def home_layout(self, rows):
        height = len(self.menu_lines())
        for box, gap in ((5, 1), (3, 1), (3, 0), (2, 0)):
            needed = 3 + 1 + height + box + 2 + 4 * gap
            if rows >= needed:
                return box, gap, needed
        return 2, 0, 3 + 1 + height + 2 + 2

    def footer_text(self, cols):
        parts = [
            self.status_text(),
            paint(datetime.now().strftime("%H:%M:%S"), "neon"),
            paint(self.router_ip() or "no gateway", "cyan"),
            paint(f"{len(self.devices)} devices", "gray"),
            paint(f"{len(self.store.data['users'])} users", "gray"),
            paint(f"v{VERSION}", "gray"),
        ]
        separator = paint(" │ ", "border")
        while len(parts) > 3 and visible_len(separator.join(parts)) > cols - 2:
            parts.pop(3)
        return separator.join(parts)

    def draw_footer(self):
        cols, rows = term_size()
        text = self.footer_text(cols)
        col = max(1, (cols - visible_len(text)) // 2 + 1)
        sys.stdout.write(f"\033[{rows};1H\033[2K\033[{rows};{col}H{text}")
        sys.stdout.flush()

    def draw_home(self, tip, message):
        cols, rows = term_size()
        out = ["\033[2J"]

        def put(row, col, text):
            out.append(f"\033[{row};{col}H{text}")

        def center(row, text):
            put(row, max(1, (cols - visible_len(text)) // 2 + 1), text)

        if cols < 76 or rows < 24:
            notice = [
                paint("TERMINAL TOO SMALL", "orange+bold"),
                paint(f"now {cols}x{rows}   needs 76x24", "gray"),
                paint("enlarge the window, the layout restores itself", "gray"),
            ]
            top = max(1, (rows - len(notice)) // 2 + 1)
            for index, line in enumerate(notice):
                center(top + index, line)
            sys.stdout.write("".join(out))
            sys.stdout.flush()
            return None
        box, gap, needed = self.home_layout(rows)
        row = max(1, (rows - needed) // 2 + 1 + gap)
        logo = logo_lines()
        for index, line in enumerate(logo):
            center(row + index, line)
        row += len(logo) + gap
        center(row, paint("Developer: ", "gray") + paint(DEVELOPER, "white"))
        row += 1 + gap
        lines = self.menu_lines()
        list_width = max(visible_len(line) for line in lines)
        list_col = max(1, (cols - list_width) // 2 + 1)
        for index, line in enumerate(lines):
            put(row + index, list_col, line)
        row += len(lines) + gap
        box_top = row
        box_w = max(40, min(cols - 4, max(list_width + 2, 60)))
        box_left = (cols - box_w) // 2 + 1
        bar = paint("┃", "neon+panelbg")
        fill = paint(" " * (box_w - 1), "panelbg")
        for index in range(box):
            put(box_top + index, box_left, bar + fill)
        meta = (paint("root@router-manager", "neon+panelbg") + paint(f"  {self.driver.name}  {self.router_ip() or 'unknown'}", "gray+panelbg"))
        pad = paint(" " * max(0, box_w - 3 - visible_len(meta)), "panelbg")
        put(box_top + (3 if box == 5 else 2 if box == 3 else 1), box_left, bar + paint("  ", "panelbg") + meta + pad)
        hint = (paint("enter", "white+bold") + paint(" run   ", "gray") + paint("r", "white+bold")
                + paint(" refresh   ", "gray") + paint("?", "white+bold") + paint(" help   ", "gray")
                + paint("ctrl+c", "white+bold") + paint(" exit", "gray"))
        hint_row = box_top + box
        tight = hint_row + 2 >= rows
        text, style = message
        if text and tight:
            center(hint_row, paint(clip(text, cols - 4), style))
        else:
            center(hint_row, hint)
            if text:
                center(hint_row + 2, paint(clip(text, cols - 4), style))
            elif not tight:
                center(hint_row + 2, paint("● Tip ", "orange") + paint(tip, "gray"))
        sys.stdout.write("".join(out))
        sys.stdout.flush()
        self.draw_footer()
        return {"row": box_top + (1 if box >= 3 else 0), "col": box_left + 5, "width": box_w - 6}

    def draw_input(self, layout, buffer):
        if not layout:
            return
        width = layout["width"]
        shown = buffer[-(width - 1):]
        if buffer:
            body = paint(shown.ljust(width), "white+panelbg")
        else:
            body = paint(PLACEHOLDER[:width].ljust(width), "gray+panelbg")
        row, col = layout["row"], layout["col"]
        prompt = paint("$ ", "neon+bold+panelbg")
        sys.stdout.write(f"\033[{row};{col - 2}H{prompt}\033[{row};{col}H{body}\033[{row};{col + len(shown)}H")
        sys.stdout.flush()

    def home_screen(self):
        buffer = ""
        tip = random.choice(TIPS)
        message = self.message
        self.message = ("", "red")
        size = term_size()
        with RawMode():
            layout = self.draw_home(tip, message)
            while True:
                self.draw_input(layout, buffer)
                key = getch(0.25)
                if key is None:
                    current = term_size()
                    if current != size:
                        size = current
                        layout = self.draw_home(tip, message)
                    else:
                        self.draw_footer()
                    continue
                if key in ("\x03", "\x04"):
                    raise KeyboardInterrupt
                if layout is None:
                    continue
                if message[0]:
                    message = ("", "red")
                    layout = self.draw_home(tip, message)
                if key in ("\r", "\n"):
                    if buffer.strip():
                        return buffer.strip()
                    continue
                if key in ("\x7f", "\x08"):
                    buffer = buffer[:-1]
                elif key in ("\x1b", "\x15"):
                    buffer = ""
                elif key == "\x12":
                    return "r"
                elif key != "special" and key.isprintable() and len(buffer) < 60:
                    buffer += key

    def intro(self):
        cols, rows = term_size()
        if "--fast" in sys.argv or cols < 76 or rows < 24:
            return
        steps = [
            "initializing router manager core",
            "loading network modules",
            "probing gateway and drivers",
            "mounting device intelligence engine",
            "opening secure console",
        ]
        width = max(len(text) for text in steps) + 7
        col = max(1, (cols - width) // 2 + 1)
        top = max(1, (rows - len(steps)) // 2 - 2)
        out = sys.stdout
        out.write("\033[2J\033[?25l")
        for index, text in enumerate(steps):
            row = top + index
            out.write(f"\033[{row};{col}H" + paint("[ .. ] ", "gray") + paint(text, "gray"))
            out.flush()
            time.sleep(0.12)
            out.write(f"\033[{row};{col}H" + paint("[ OK ] ", "neon+bold") + paint(text, "white"))
            out.flush()
            time.sleep(0.05)
        time.sleep(0.2)
        out.write("\033[2J")
        logo_top = max(1, (rows - 6) // 2)
        shades = ({"A": 46, "B": 40, "C": 34}, {"A": 231, "B": 250, "C": 244})
        for frame in range(7):
            glitch = frame < 5
            lines = logo_lines(random.choice(shades) if glitch else None)
            for index, line in enumerate(lines):
                shift = random.randint(-3, 3) if glitch and random.random() < 0.6 else 0
                start = max(1, (cols - visible_len(line)) // 2 + 1 + shift)
                out.write(f"\033[{logo_top + index};1H\033[2K\033[{logo_top + index};{start}H{line}")
            out.flush()
            time.sleep(0.09)
        out.write("\033[?25h")
        out.flush()

    def refresh(self, full=True):
        if full:
            clear_screen()
            self.show_banner()
        if self.driver.live:
            ok, message = self.driver.test()
            say(message, "green" if ok else "red")
        if self.devices:
            self.scan(deep=False, quiet=True)
            good(f"Refreshed {len(self.devices)} device(s) at {datetime.now():%H:%M:%S}")

    def push(self, section, data):
        if not self.driver.live:
            ok, message = self.driver.apply(section, data)
            self.store.log(f"{section}: {message}")
            say(message, "gray")
            return ok
        try:
            plan = self.driver.plan(section, data)
        except Exception as error:
            fail(f"Cannot prepare '{section}' for the router: {error}")
            warn("Saved in this tool only.")
            return False
        if plan is None:
            warn(f"'{section}' cannot be pushed by the {self.driver.name} driver. Saved in this tool only.")
            return False
        self.show_plan(plan)
        if not ask_yes("Apply these changes to the REAL router now?", "n"):
            warn("Not applied. Saved in this tool only.")
            return False
        ok, message = self.driver.execute(plan)
        self.store.log(f"{section}: {message}")
        (good if ok else fail)(message)
        return ok

    def show_plan(self, plan):
        heading("Planned changes on the real router")
        for op in plan["ops"]:
            if op[0] == "delete":
                print("  " + paint("delete", "red") + " " + paint(f"{op[1]}.{op[2]}", "white"))
                continue
            values = op[3] if op[0] == "set" else op[4]
            shown = ", ".join(
                f"{k}=" + ("********" if k == "key" else ",".join(v) if isinstance(v, list) else str(v))
                for k, v in values.items()
            )
            target = f"{op[1]}.{op[2]}" if op[0] == "set" else f"{op[1]}.{op[3]} ({op[2]})"
            style = "cyan" if op[0] == "set" else "green"
            print("  " + paint(op[0].ljust(6), style) + " " + paint(target, "white") + "  " + paint(shown, "gray"))
        reloads = ", ".join(f"{s} {a}" for s, a in plan["reload"])
        print("  " + paint("reload", "yellow") + " " + paint(reloads, "white"))
        for note in plan["notes"]:
            say("  note: " + note, "gray")
        if plan["warning"]:
            warn(plan["warning"])

    def scan(self, deep=True, quiet=False):
        ip, mask, iface = local_network()
        gateway = self.router_ip()
        if ip.startswith("127.") or ip == "0.0.0.0":
            self.devices = [local_device(ip)]
            if not quiet:
                warn("No active network found. Showing this computer only.")
            return
        net = ipaddress.ip_network(f"{ip}/{mask}", strict=False)
        if net.num_addresses > 512:
            net = ipaddress.ip_network(f"{ip}/24", strict=False)
        hosts = [str(h) for h in net.hosts()]
        if not quiet:
            say(f"Scanning {net} ({len(hosts)} addresses) ...", "cyan")
        with ThreadPoolExecutor(64) as pool:
            pings = dict(zip(hosts, pool.map(ping_once, hosts)))
            arp = arp_table()
            targets = [h for h in hosts if pings[h][0] or h in arp or h == ip]
            if ip not in targets:
                targets.append(ip)
            pings.setdefault(ip, (True, None, 0.0))
            self.devices = list(
                pool.map(lambda h: inspect(h, pings[h], arp.get(h), ip, gateway, deep), targets)
            )
        if self.driver.live:
            self.merge_router_clients(quiet)
        self.devices.sort(key=lambda d: ipaddress.ip_address(d["ip"]) if valid_ip(d["ip"]) else ipaddress.ip_address("0.0.0.0"))

    def merge_router_clients(self, quiet=False):
        try:
            clients = self.driver.clients()
        except Exception as error:
            if not quiet:
                fail(f"Router client list unavailable: {error}")
            return
        by_mac = {d["mac"]: d for d in self.devices}
        for client in clients:
            device = by_mac.get(client["mac"])
            if device is None:
                device = new_device(
                    client["ip"] or "0.0.0.0", client["mac"], client["host"], "Device",
                    alive=client["online"], source="router",
                )
                self.devices.append(device)
                by_mac[client["mac"]] = device
            if client["host"] not in ("", "-", "*"):
                device["host"] = client["host"]
            if client["ip"] and device["ip"] != client["ip"] and device["role"] != "This PC":
                device["ip"] = client["ip"]
            device["wifi"] = client["wifi"]
            device["signal"] = client["signal"]
            if client["online"]:
                device["state"] = "Online"
            elif device["state"] != "Online":
                device["state"] = "Lease only"
            device["source"] = "router"
            classify_device(device)

    def ensure_devices(self):
        if not self.devices:
            self.scan()

    def show_devices(self):
        width = shutil.get_terminal_size((120, 24)).columns
        wide = width >= 160
        columns = [
            ("No", 3, "yellow"), ("IP", 15, "cyan"), ("MAC", 17, "purple"), ("Name", 18, "white+bold"),
            ("Type", 14, kind_style), ("OS", 16, os_style),
        ]
        if wide:
            columns += [("Vendor", 13, "gray"), ("Match", 10, confidence_style)]
        columns.append(("Kernel", 22, "blue"))
        if wide:
            columns.append(("Ports", 14, "orange"))
        columns.append(("State", 26, state_style))
        rows = []
        for number, d in enumerate(self.devices, 1):
            kind, family, confidence = self.profile(d)
            values = {
                "No": number,
                "IP": d["ip"] + (" (R)" if d["role"] == "Router" else " (me)" if d["role"] == "This PC" else ""),
                "MAC": d["mac"],
                "Name": self.device_name(d),
                "Type": kind,
                "OS": family,
                "Vendor": vendor_of(d["mac"]),
                "Match": confidence,
                "Kernel": d["kernel"],
                "Ports": ",".join(map(str, d["ports"])) or "-",
                "State": self.device_state(d),
            }
            rows.append([values[name] for name, _, _ in columns])
        table(
            [name for name, _, _ in columns], rows,
            [limit for _, limit, _ in columns], [color for _, _, color in columns],
        )
        say("(R) router, (me) this computer. Type/OS of other devices is a guess unless Match = Registered/Confirmed.", "gray")
        say("A '?' means unsure. Register the device (/manage or /add) to lock in the correct type and OS.", "gray")

    def router_info(self):
        heading("Router information")
        ip, mask, iface = local_network()
        gateway = self.router_ip()
        ssid, signal = current_wifi()
        config = self.config()
        rows = [
            ("WiFi name (SSID)", ssid),
            ("Signal", signal),
            ("This PC IP", ip),
            ("Subnet mask", mask),
            ("Interface", iface),
            ("Router IP (gateway)", gateway or "not found"),
        ]
        if gateway:
            say("Testing router, please wait ...", "cyan")
            stats = ping_stats(gateway, 4)
            mac = arp_table().get(gateway, "-")
            ports = open_ports(gateway)
            rows += [
                ("Router MAC", mac),
                ("Router vendor", vendor_of(mac)),
                ("Router status", "ONLINE" if stats["got"] else "NO REPLY"),
                ("Latency min/avg/max", f"{fmt_ms(stats['min'])} / {fmt_ms(stats['avg'])} / {fmt_ms(stats['max'])}"),
                ("Packet loss", f"{stats['loss']}%"),
                ("Router TTL", stats["ttl"] or "-"),
                ("Router open ports", ", ".join(f"{p}/{PORTS[p]}" for p in ports) or "none found"),
                ("Admin page", f"http://{gateway}"),
            ]
        rows += [
            ("Router driver", self.driver.name),
            ("DNS (this PC)", ", ".join(dns_servers()) or "-"),
            ("Public IP", public_ip()),
            ("Configured SSID", config["wifi"]["ssid"]),
            ("Guest network", "ON" if config["guest"]["enabled"] else "OFF"),
            ("MAC filter mode", config["mac_filter"]["mode"]),
            ("Port forwards", len(config["port_forwards"])),
            ("Registered WiFi users", len(self.store.data["users"])),
            ("Last scan devices", len(self.devices)),
        ]
        kv_table("Router Information", rows)

    def router_status(self):
        heading("Real router live status")
        status = self.driver.status()
        board, info = status["board"], status["info"]
        memory = info.get("memory", {})
        load = info.get("load", [0, 0, 0])
        total_mb = memory.get("total", 0) / 1048576
        free_mb = memory.get("free", 0) / 1048576
        release = board.get("release", {})
        kv_table("Router System", [
            ("Hostname", board.get("hostname", "-")),
            ("Model", board.get("model", "-")),
            ("Board", board.get("board_name", "-")),
            ("Firmware", release.get("description", "-")),
            ("Kernel", board.get("kernel", "-")),
            ("Target", release.get("target", "-")),
            ("Uptime", human_uptime(info.get("uptime"))),
            ("Load (1/5/15 min)", " / ".join(f"{value / 65535:.2f}" for value in load)),
            ("Memory", f"{total_mb:.0f} MB total, {free_mb:.0f} MB free"),
        ])
        rows = []
        for item in status["interfaces"]:
            if item.get("interface") == "loopback":
                continue
            v4 = item.get("ipv4-address") or []
            gateway = next((r.get("nexthop") for r in item.get("route", []) if r.get("target") == "0.0.0.0" and r.get("mask") == 0), "-")
            rows.append([
                item.get("interface", "-"), item.get("proto", "-"), "UP" if item.get("up") else "DOWN",
                f"{v4[0]['address']}/{v4[0]['mask']}" if v4 else "-", gateway, ", ".join(item.get("dns-server", [])) or "-",
            ])
        if rows:
            print()
            table(["Interface", "Proto", "State", "IPv4", "Gateway", "DNS"], rows,
                  [12, 8, 6, 20, 15, 28], ["purple", "gray", value_style, "cyan", "cyan", "cyan"])
        rows = []
        for radio, details in status["wireless"].items():
            radio_config = details.get("config", {})
            for iface in details.get("interfaces") or [{}]:
                c = iface.get("config", {})
                rows.append([
                    radio, iface.get("ifname", "-"), c.get("ssid", "-"), c.get("mode", "-"),
                    c.get("encryption", "-") if isinstance(c.get("encryption"), str) else "-",
                    radio_config.get("channel", "-"), radio_config.get("band") or radio_config.get("hwmode", "-"),
                    "UP" if details.get("up") else "DOWN",
                ])
        if rows:
            print()
            table(["Radio", "Interface", "SSID", "Mode", "Encryption", "Channel", "Band", "State"], rows,
                  [8, 12, 24, 6, 12, 8, 8, 6], ["purple", "gray", "white+bold", "gray", "yellow", "orange", "blue", value_style])
        online = len([c for c in status["clients"] if c["online"]])
        print()
        say(f"WiFi clients online: {online}   |   DHCP leases: {len(status['clients'])}", "cyan")

    def scan_devices(self):
        heading("Connected devices")
        self.scan(deep=True)
        good(f"Found {len(self.devices)} device(s) at {datetime.now():%H:%M:%S}")
        self.show_devices()
        unknown = [d for d in self.devices if d["mac"] not in self.user_map()]
        if unknown:
            warn(f"{len(unknown)} device(s) are not in your WiFi user list.")
        self.store.log(f"Scan: {len(self.devices)} devices, {len(unknown)} unknown")

    def dashboard(self):
        interval = max(1, to_int(ask("Refresh every N seconds", 5), 5))
        rounds = to_int(ask("Rounds (0 = until Ctrl+C)", 0), 0)
        gateway = self.router_ip()
        count = 0
        last = psutil.net_io_counters() if psutil else None
        last_time = time.time()
        try:
            while rounds == 0 or count < rounds:
                count += 1
                clear_screen()
                print(paint(" LIVE DASHBOARD ", "bold+cyan") + paint(f" {datetime.now():%Y-%m-%d %H:%M:%S}", "gray")
                      + paint(f"   refresh {interval}s · Ctrl+C to stop", "gray"))
                if gateway:
                    alive, ttl, ms = ping_once(gateway)
                    state = paint(f"UP {ms:.1f} ms", "green") if alive else paint("DOWN", "red")
                    print(paint(" Router ", "white") + paint(gateway, "cyan") + " " + state)
                if psutil and last:
                    now = psutil.net_io_counters()
                    span = max(time.time() - last_time, 0.001)
                    down = (now.bytes_recv - last.bytes_recv) / 1024 / span
                    up = (now.bytes_sent - last.bytes_sent) / 1024 / span
                    last, last_time = now, time.time()
                    print(paint(" Speed  ", "white") + paint(f"down {down:.1f} KB/s", "green") + "  " + paint(f"up {up:.1f} KB/s", "orange"))
                self.scan(deep=False, quiet=True)
                print()
                self.show_devices()
                if rounds == 0 or count < rounds:
                    time.sleep(interval)
        except KeyboardInterrupt:
            print()
            warn("Dashboard stopped.")

    def pick_device(self):
        self.ensure_devices()
        self.show_devices()
        number = to_int(ask("Device number"), 0)
        if not 1 <= number <= len(self.devices):
            fail("Invalid number.")
            return None
        return self.devices[number - 1]

    def show_device_card(self, d):
        user = self.user_map().get(d["mac"])
        policy = self.store.data["policies"].get(d["mac"], DEFAULT_POLICY)
        kind, family, confidence = self.profile(d)
        reserved = self.config()["dhcp"]["reservations"].get(d["mac"], "-")
        rows = [
            ("IP address", d["ip"]),
            ("MAC address", d["mac"]),
            ("MAC type", "Private/random (phone/PC privacy MAC)" if is_private_mac(d["mac"]) else "Hardware MAC"),
            ("Vendor", vendor_of(d["mac"])),
            ("Hostname", d["host"]),
            ("Role", d["role"]),
            ("Device type", kind),
            ("Operating system", family),
            ("OS detail", d["os_detail"] or "-"),
            ("Detection match", confidence),
            ("Kernel", d["kernel"]),
            ("TTL", d["ttl"] if d["ttl"] else "-"),
            ("Latency", fmt_ms(d["ms"]) if d["ms"] else "-"),
            ("Open ports", ", ".join(f"{p}/{PORTS[p]}" for p in d["ports"]) or "none found"),
            ("WiFi interface", d["wifi"] or "-"),
            ("WiFi signal", f"{d['signal']} dBm" if d["signal"] else "-"),
            ("State", d["state"]),
            ("Registered name", user["name"] if user else "NOT REGISTERED"),
            ("Owner", user["owner"] if user else "-"),
            ("Note", user["note"] if user else "-"),
            ("Access", "BLOCKED" if policy["blocked"] else "allowed"),
            ("Speed limit (down/up)", f"{policy['limit_down'] or 'none'} / {policy['limit_up'] or 'none'} kbps"),
            ("Priority", policy["priority"]),
            ("Schedule (blocked)", policy["schedule"] or "-"),
            ("Reserved IP", reserved),
        ]
        kv_table("Device Details", rows, (24, 56))

    def device_details(self):
        d = self.pick_device()
        if d is None:
            return
        self.show_device_card(d)
        if d["role"] == "This PC":
            self.this_computer()
            return
        if ask_yes("Run nmap deep OS/kernel scan?", "n"):
            result = deep_scan(d["ip"])
            say(result, "gray")
            match = re.search(r"OS details: (.+)", result)
            if match:
                d["kernel"] = match.group(1)[:60]
                d["os_detail"] = match.group(1)[:60]

    def prompt_registration(self, device, existing=None):
        guess_kind = guess_kind_choice(device["kind"]) if device else "Mobile"
        default_kind = existing["type"] if existing else guess_kind
        default_name = existing["name"] if existing else (device["host"] if device and device["host"] != "-" else "New Device")
        name = ask("Device name", default_name)
        owner = ask("Owner name", existing["owner"] if existing else "Unknown")
        kind = ask_choice("Device type", KINDS, default_kind)
        options = OS_BY_KIND.get(kind, ALL_OS)
        raw_os = existing["os"] if existing else (device["os"] if device else options[0])
        os_value = ask_choice(f"Operating system for {kind}", options, guess_os_choice(raw_os, options))
        note = ask("Note", existing["note"] if existing else "-")
        return {"name": name, "owner": owner, "type": kind, "os": os_value, "note": note}

    def register_device(self, d):
        existing = self.user_map().get(d["mac"])
        if d["mac"] == "-":
            fail("This device has no MAC address yet, cannot register.")
            return
        details = self.prompt_registration(d, existing)
        if existing:
            existing.update(details)
        else:
            details.update({"mac": d["mac"], "added": f"{datetime.now():%Y-%m-%d %H:%M}"})
            self.store.data["users"].append(details)
        self.store.log(f"Registered {details['name']} ({d['mac']}) as {details['type']} / {details['os']}")
        good(f"Saved: {details['name']} -> {details['type']} / {details['os']}")

    def user_table(self):
        heading("WiFi user list")
        users = self.store.data["users"]
        if not users:
            warn("No WiFi users yet. Use /add to add one.")
            return
        self.ensure_devices()
        live = {d["mac"]: d for d in self.devices}
        rows = []
        for number, u in enumerate(users, 1):
            d = live.get(u["mac"])
            blocked = self.store.data["policies"].get(u["mac"], {}).get("blocked")
            rows.append([
                number, u["name"], u["owner"], u["type"], u["os"], u["mac"],
                d["ip"] if d else "-",
                d["host"] if d else "-",
                d["kernel"] if d else "-",
                "Online" if d and d["state"] == "Online" else "Offline",
                "BLOCKED" if blocked else "allowed",
            ])
        table(
            ["No", "User", "Owner", "Type", "OS", "MAC", "IP", "Device name", "Kernel", "Status", "Access"],
            rows,
            [3, 16, 12, 12, 10, 17, 15, 18, 20, 8, 8],
            ["yellow", "white+bold", "gray", kind_style, os_style, "purple", "cyan", "white", "blue",
             lambda t: "green" if t == "Online" else "gray", lambda t: "red+bold" if t == "BLOCKED" else "green"],
        )

    def add_user(self):
        heading("Add WiFi user")
        mode = ask("Add from [1] last scan or [2] manual", "2")
        device = None
        if mode == "1":
            device = self.pick_device()
            if device is None:
                return
            mac = device["mac"]
        else:
            mac = ask("MAC address (aa:bb:cc:dd:ee:ff)")
        if not re.match(MAC_PATTERN, mac):
            fail("Invalid MAC address.")
            return
        mac = normalize_mac(mac)
        if mac in self.user_map():
            warn("This MAC address is already in the user list.")
            return
        details = self.prompt_registration(device)
        details.update({"mac": mac, "added": f"{datetime.now():%Y-%m-%d %H:%M}"})
        self.store.data["users"].append(details)
        self.store.log(f"User added: {details['name']} ({mac})")
        good(f"User '{details['name']}' added.")
        self.user_table()

    def pick_user(self):
        users = self.store.data["users"]
        if not users:
            warn("No WiFi users yet.")
            return None
        for number, u in enumerate(users, 1):
            print(paint(f"  {number}. ", "yellow") + paint(u["name"], "white+bold") + paint(f"  ({u['mac']})  ", "purple")
                  + paint(f"{u['type']} / {u['os']}", "gray"))
        number = to_int(ask("User number"), 0)
        if not 1 <= number <= len(users):
            fail("Invalid number.")
            return None
        return number - 1

    def edit_user(self):
        heading("Edit / remove WiFi user")
        index = self.pick_user()
        if index is None:
            return
        user = self.store.data["users"][index]
        action = ask("[e] edit or [r] remove", "e").lower()
        if action.startswith("r"):
            self.store.data["users"].pop(index)
            self.store.log(f"User removed: {user['name']}")
            good("User removed.")
            return
        user.update(self.prompt_registration(None, user))
        self.store.log(f"User edited: {user['name']}")
        good("User updated.")

    def set_block(self, mac, blocked, label):
        policy = self.policy(mac)
        mac_filter = self.config()["mac_filter"]
        if blocked:
            if mac in mac_filter["allow"]:
                mac_filter["allow"].remove(mac)
            if mac not in mac_filter["block"]:
                mac_filter["block"].append(mac)
            if mac_filter["mode"] == "off":
                mac_filter["mode"] = "block"
                warn("MAC filter mode switched from off to block.")
        elif mac in mac_filter["block"]:
            mac_filter["block"].remove(mac)
        policy["blocked"] = blocked
        self.store.log(f"{'Blocked' if blocked else 'Unblocked'} {label} ({mac})")
        self.store.save()
        pushed = self.push("mac_filter", mac_filter)
        if blocked and (pushed or not self.driver.live):
            ok, message = self.driver.kick(mac)
            say(message, "gray")

    def block_user(self):
        heading("Block / unblock WiFi user")
        index = self.pick_user()
        if index is None:
            return
        user = self.store.data["users"][index]
        blocking = not self.policy(user["mac"])["blocked"]
        self.set_block(user["mac"], blocking, user["name"])
        (fail if blocking else good)(f"{user['name']} is now {'BLOCKED' if blocking else 'allowed'}.")

    def manage_device(self):
        heading("Manage a connected device")
        d = self.pick_device()
        if d is None:
            return
        if d["mac"] == "-":
            fail("This device has no MAC address yet. Run a scan again.")
            return
        while True:
            print()
            self.show_device_card(d)
            for number, text in enumerate([
                "Register / edit (name, owner, type, OS)", "Block / unblock", "Disconnect now",
                "Bandwidth limit", "Priority", "Reserve static IP", "Blocked time schedule",
            ], 1):
                print(paint(f"  {number} ", "head") + paint("· ", "gray") + paint(text, "white"))
            print(paint("  0 ", "head") + paint("· ", "gray") + paint("Back", "white"))
            choice = ask("Choose")
            policy = self.policy(d["mac"])
            label = self.device_name(d)
            if choice == "0":
                break
            elif choice == "1":
                self.register_device(d)
            elif choice == "2":
                self.set_block(d["mac"], not policy["blocked"], label)
            elif choice == "3":
                self.disconnect(d)
            elif choice == "4":
                policy["limit_down"] = max(0, to_int(ask("Download limit kbps (0 = none)", policy["limit_down"]), 0))
                policy["limit_up"] = max(0, to_int(ask("Upload limit kbps (0 = none)", policy["limit_up"]), 0))
                self.store.log(f"Limit {label}: {policy['limit_down']}/{policy['limit_up']} kbps")
                self.push("device_limit", {"mac": d["mac"], **policy})
            elif choice == "5":
                policy["priority"] = ask_choice("Priority", ["low", "normal", "high"], policy["priority"])
                self.store.log(f"Priority {label}: {policy['priority']}")
                self.push("device_priority", {"mac": d["mac"], **policy})
            elif choice == "6":
                self.reserve_ip(d)
            elif choice == "7":
                value = ask("Blocked time HH:MM-HH:MM (none = remove)", policy["schedule"] or "none")
                if value.lower() == "none":
                    policy["schedule"] = ""
                elif re.match(SCHEDULE_PATTERN, value):
                    policy["schedule"] = value
                else:
                    fail("Invalid format. Example: 22:00-07:00")
                    continue
                self.store.log(f"Schedule {label}: {policy['schedule'] or 'none'}")
                self.push("device_schedule", {"mac": d["mac"], **policy})
            else:
                warn("Invalid option.")
            self.store.save()

    def reserve_ip(self, d):
        dhcp = self.config()["dhcp"]
        current = dhcp["reservations"].get(d["mac"], d["ip"])
        value = ask("Static IP for this device (none = remove)", current)
        if value.lower() == "none":
            dhcp["reservations"].pop(d["mac"], None)
        elif not valid_ip(value):
            fail("Invalid IP address.")
            return
        elif value in dhcp["reservations"].values() and dhcp["reservations"].get(d["mac"]) != value:
            fail("That IP is already reserved for another device.")
            return
        else:
            dhcp["reservations"][d["mac"]] = value
        self.store.log(f"Reservation {d['mac']} -> {dhcp['reservations'].get(d['mac'], 'removed')}")
        self.push("dhcp", dhcp)

    def edit_section(self, name, fields, title):
        section = self.config()[name]
        backup = copy.deepcopy(section)
        transient = {}
        for key, label, kind in fields:
            current = section.get(key)
            if kind == "bool":
                section[key] = ask_yes(label, "y" if current else "n")
            elif kind == "secret":
                value = secret(label)
                if value:
                    security = section.get("security", "WPA2-PSK")
                    if security != "Open" and not 8 <= len(value) <= 63:
                        fail("Password must be 8 to 63 characters. Keeping the old one.")
                        continue
                    transient[key] = value
                    section["password_set"] = True
            elif kind == "hours":
                section[key] = min(720, max(1, to_int(ask(label, current), current)))
            elif isinstance(kind, tuple):
                section[key] = ask_choice(label, list(kind), current)
            else:
                value = ask(label, current)
                if kind == "ssid" and not 1 <= len(value) <= 32:
                    fail("Name must be 1 to 32 characters. Keeping the old value.")
                elif kind == "ip" and not valid_ip(value):
                    fail("Invalid IP address. Keeping the old value.")
                elif kind == "channel" and not (value == "auto" or (value.isdigit() and 1 <= int(value) <= 165)):
                    fail("Channel must be auto or a number. Keeping the old value.")
                elif kind == "text" and not value:
                    fail("Value cannot be empty.")
                else:
                    section[key] = value
        if name == "dhcp" and valid_ip(section["start"]) and valid_ip(section["end"]):
            if ipaddress.ip_address(section["start"]) > ipaddress.ip_address(section["end"]):
                fail("Pool start is higher than pool end. Changes cancelled.")
                self.config()[name] = backup
                return
        self.store.log(f"{title} changed")
        self.store.save()
        self.push(name, {**section, **transient})

    def show_config(self):
        heading("Router configuration (this tool)")
        c = self.config()
        wifi, guest, dhcp, admin = c["wifi"], c["guest"], c["dhcp"], c["admin"]
        rows = [
            ("WiFi", "SSID", wifi["ssid"]),
            ("WiFi", "Security", wifi["security"]),
            ("WiFi", "Password", "set" if wifi["password_set"] else "not set"),
            ("WiFi", "Band / channel", f"{wifi['band']} / {wifi['channel']}"),
            ("WiFi", "Hidden SSID", "yes" if wifi["hidden"] else "no"),
            ("WiFi", "Transmit power", wifi["tx_power"]),
            ("Guest", "Enabled", "yes" if guest["enabled"] else "no"),
            ("Guest", "SSID", guest["ssid"]),
            ("Guest", "Password", "set" if guest["password_set"] else "not set"),
            ("Guest", "Isolation", "yes" if guest["isolate"] else "no"),
            ("DHCP", "Enabled", "yes" if dhcp["enabled"] else "no"),
            ("DHCP", "Pool", f"{dhcp['start']} - {dhcp['end']}"),
            ("DHCP", "Lease / gateway", f"{dhcp['lease_hours']} h / {dhcp['gateway']}"),
            ("DHCP", "Reservations", len(dhcp["reservations"])),
            ("DNS", "Primary / secondary", f"{c['dns']['primary']} / {c['dns']['secondary']}"),
            ("MAC filter", "Mode", c["mac_filter"]["mode"]),
            ("MAC filter", "Allow / block list", f"{len(c['mac_filter']['allow'])} / {len(c['mac_filter']['block'])}"),
            ("Ports", "Forward rules", len(c["port_forwards"])),
            ("System", "Router hostname", c["system"]["hostname"]),
            ("Admin", "User", admin["user"]),
            ("Admin", "Password", "set" if admin["password_set"] else "not set"),
            ("Admin", "Remote management", "ON" if admin["remote_management"] else "off"),
        ]
        table(["Section", "Setting", "Value"], rows, [12, 22, 40], ["orange", "purple", value_style])
        if dhcp["reservations"]:
            print()
            table(["Reserved MAC", "Static IP"], list(dhcp["reservations"].items()), [17, 15], ["purple", "cyan"])
        if c["port_forwards"]:
            print()
            self.show_rules(c["port_forwards"])
        policies = [(m, p) for m, p in self.store.data["policies"].items() if p != DEFAULT_POLICY]
        if policies:
            print()
            table(
                ["Device MAC", "Name", "Access", "Down/Up kbps", "Priority", "Blocked time"],
                [[m, self.user_map().get(m, {}).get("name", "-"), "BLOCKED" if p["blocked"] else "allowed",
                  f"{p['limit_down']}/{p['limit_up']}", p["priority"], p["schedule"] or "-"] for m, p in policies],
                [17, 16, 8, 12, 8, 12],
                ["purple", "white+bold", lambda t: "red+bold" if t == "BLOCKED" else "green", "yellow", "orange", "gray"],
            )

    def show_rules(self, rules):
        table(
            ["No", "Name", "Proto", "External", "Internal IP", "Internal port"],
            [[i, r["name"], r["proto"], r["ext_port"], r["int_ip"], r["int_port"]] for i, r in enumerate(rules, 1)],
            [3, 16, 5, 8, 15, 8],
            ["yellow", "white+bold", "orange", "green", "cyan", "green"],
        )

    def mac_filter(self):
        heading("MAC filter")
        mac_filter = self.config()["mac_filter"]
        say(f"Mode: {mac_filter['mode']}  | allow list: {len(mac_filter['allow'])}  | block list: {len(mac_filter['block'])}", "gray")
        mode = ask_choice("Filter mode", ["off", "allow", "block"], mac_filter["mode"])
        if mode == "allow" and not mac_filter["allow"]:
            warn("Allow mode with an empty list would disconnect everyone.")
            if ask_yes("Add all registered users to the allow list now?", "y"):
                for user in self.store.data["users"]:
                    blocked = self.policy(user["mac"])["blocked"]
                    if user["mac"] not in mac_filter["allow"] and not blocked:
                        mac_filter["allow"].append(user["mac"])
            if not mac_filter["allow"]:
                fail("No registered users to allow. Mode not changed.")
                return
        mac_filter["mode"] = mode
        action = ask("List action: [a]dd, [r]emove, [n]one", "n").lower()
        if action[:1] in ("a", "r"):
            target = ask_choice("Which list", ["allow", "block"], "block" if mode == "block" else "allow")
            mac = ask("MAC address")
            if not re.match(MAC_PATTERN, mac):
                fail("Invalid MAC address.")
                return
            mac = normalize_mac(mac)
            if action.startswith("a") and mac not in mac_filter[target]:
                mac_filter[target].append(mac)
            elif action.startswith("r") and mac in mac_filter[target]:
                mac_filter[target].remove(mac)
            if target == "block":
                self.policy(mac)["blocked"] = action.startswith("a")
        self.store.log(f"MAC filter mode {mode}")
        self.store.save()
        self.push("mac_filter", mac_filter)

    def port_forwarding(self):
        heading("Port forwarding")
        rules = self.config()["port_forwards"]
        action = ask("[a]dd rule, [r]emove rule, [l]ist", "l").lower()
        if action.startswith("a"):
            name = ask("Rule name", "web-server")
            proto = ask_choice("Protocol", ["tcp", "udp", "both"], "tcp")
            ext = to_int(ask("External port"), 0)
            ip = ask("Internal IP")
            internal = to_int(ask("Internal port", ext), 0)
            if not (1 <= ext <= 65535 and 1 <= internal <= 65535 and valid_ip(ip)):
                fail("Invalid port or IP address.")
                return
            if any(r["ext_port"] == ext and r["proto"] in (proto, "both") for r in rules):
                fail("A rule with this external port already exists.")
                return
            rules.append({"name": name, "proto": proto, "ext_port": ext, "int_ip": ip, "int_port": internal})
            self.store.log(f"Port forward added {ext}->{ip}:{internal}")
            self.store.save()
            self.push("port_forwards", rules)
        elif action.startswith("r"):
            number = to_int(ask("Rule number"), 0)
            if 1 <= number <= len(rules):
                removed = rules.pop(number - 1)
                self.store.log(f"Port forward removed {removed['ext_port']}")
                self.store.save()
                self.push("port_forwards", rules)
            else:
                fail("Invalid number.")
        elif rules:
            self.show_rules(rules)
        else:
            warn("No port forwarding rules.")

    def reboot_router(self):
        heading("Reboot router")
        if ask_yes("Reboot the router now?", "n"):
            try:
                ok, message = self.driver.reboot()
            except Exception as error:
                ok, message = False, f"Reboot failed: {error}"
            self.store.log(f"Reboot: {message}")
            (good if ok else fail)(message)

    def backup_config(self):
        path = ask("Backup file", "router_backup.json")
        payload = {"router": self.config(), "policies": self.store.data["policies"], "users": self.store.data["users"]}
        with open(path, "w") as file:
            json.dump(payload, file, indent=2)
        self.store.log(f"Config backup saved to {path}")
        good(f"Backup saved to {path} (passwords are never stored).")

    def restore_config(self):
        path = ask("Backup file to restore", "router_backup.json")
        try:
            with open(path) as file:
                payload = json.load(file)
            if not isinstance(payload.get("router"), dict):
                raise ValueError("file has no router section")
        except (OSError, ValueError) as error:
            fail(f"Cannot restore: {error}")
            return
        if not ask_yes("This replaces your current configuration. Continue?", "n"):
            return
        merge(self.store.data["router"], payload["router"])
        self.store.data["policies"] = payload.get("policies", {})
        self.store.data["users"] = payload.get("users", self.store.data["users"])
        self.store.log(f"Config restored from {path}")
        self.store.save()
        good("Configuration restored.")

    def pull_settings(self):
        heading("Pull settings from the real router")
        data = self.driver.pull()
        reservations = data.get("dhcp", {}).pop("reservations", None)
        config = self.config()
        merge(config, data)
        if reservations is not None:
            config["dhcp"]["reservations"] = reservations
        self.store.log("Settings pulled from router: " + ", ".join(sorted(data)))
        self.store.save()
        good("Router settings loaded into this tool: " + ", ".join(sorted(data)))
        self.show_config()

    def submenu(self, title, items):
        while True:
            heading(title)
            for number, (label, _) in enumerate(items, 1):
                print(paint(f"  {number:>2} ", "neon+bold") + paint("· ", "border") + paint(label, "white"))
            print(paint("   0 ", "neon+bold") + paint("· ", "border") + paint("Back", "white"))
            choice = ask("Choose")
            if choice == "0":
                return
            if choice.isdigit() and 1 <= int(choice) <= len(items):
                try:
                    items[int(choice) - 1][1]()
                except KeyboardInterrupt:
                    warn("Stopped.")
                except Exception as error:
                    fail(f"Error: {error}")
            else:
                warn("Invalid option.")

    def router_config_menu(self):
        items = [
            ("Show all configuration", self.show_config),
            ("WiFi settings (name, password, security, channel)", lambda: self.edit_section("wifi", WIFI_FIELDS, "WiFi settings")),
            ("Guest network", lambda: self.edit_section("guest", GUEST_FIELDS, "Guest network")),
            ("DHCP server + reservations", lambda: self.edit_section("dhcp", DHCP_FIELDS, "DHCP settings")),
            ("DNS servers", lambda: self.edit_section("dns", DNS_FIELDS, "DNS settings")),
            ("MAC filter (allow / block lists)", self.mac_filter),
            ("Port forwarding", self.port_forwarding),
            ("Admin settings", lambda: self.edit_section("admin", ADMIN_FIELDS, "Admin settings")),
            ("Reboot router", self.reboot_router),
            ("Backup configuration", self.backup_config),
            ("Restore configuration", self.restore_config),
        ]
        self.submenu("ROUTER CONFIGURATION" + ("  (real router connected)" if self.driver.live else "  (demo mode)"), items)

    def router_system_menu(self):
        items = [
            ("Live router status", self.router_status),
            ("Connected WiFi clients (signal)", self.connected_now),
            ("Router system log", self.router_log),
            ("Restart a router service", self.restart_service),
            ("Set router hostname", self.set_hostname),
            ("Reboot router", self.reboot_router),
            ("Open router admin page", self.open_admin),
        ]
        self.submenu("ROUTER SYSTEM MANAGER" + ("  (real router connected)" if self.driver.live else "  (demo mode)"), items)

    def network_tools_menu(self):
        items = [
            ("Internet speed test", self.speed_test),
            ("Bandwidth monitor", self.bandwidth),
            ("Ping test", self.ping_test),
            ("DNS lookup test", self.dns_test),
            ("Traceroute", self.traceroute),
            ("TCP port check (your own network)", self.port_check),
            ("Nearby WiFi networks", self.nearby_wifi),
        ]
        self.submenu("NETWORK TOOLS", items)

    def wifi_users_menu(self):
        items = [
            ("List WiFi users", self.user_table),
            ("Add WiFi user", self.add_user),
            ("Edit / remove WiFi user", self.edit_user),
            ("Block / unblock WiFi user", self.block_user),
            ("Register unknown devices", self.register_unknown),
        ]
        self.submenu("WIFI USERS", items)

    def register_unknown(self):
        self.ensure_devices()
        self.setup_register_devices()

    def find_by_ip(self, ip):
        for device in self.devices:
            if device["ip"] == ip:
                return device
        ping_once(ip)
        mac = arp_table().get(ip)
        if mac:
            return new_device(ip, mac, resolve(ip), "Device")
        if self.driver.live:
            try:
                for client in self.driver.clients():
                    if client["ip"] == ip:
                        return new_device(ip, client["mac"], client["host"], "Device", alive=client["online"], source="router")
            except Exception:
                pass
        return None

    def disconnect(self, device):
        seconds = max(5, to_int(ask("Keep it disconnected for how many seconds", 60), 60))
        try:
            ok, message = self.driver.kick(device["mac"], seconds)
        except Exception as error:
            ok, message = False, f"Disconnect failed: {error}"
        (good if ok else warn)(message)
        self.store.log(f"Disconnect {self.device_name(device)} ({device['ip']} {device['mac']}): {message}")
        return ok

    def disconnect_ip(self, ip):
        if not valid_ip(ip):
            fail("Invalid IP address.")
            return
        if ip == self.router_ip():
            fail("That is the router itself, it cannot be disconnected.")
            return
        device = self.find_by_ip(ip)
        if device is None or device["mac"] == "-":
            fail(f"No device with IP {ip} was found. Run /scan or /connected first.")
            return
        kind, family, _ = self.profile(device)
        kv_table("Device to disconnect", [
            ("IP address", device["ip"]),
            ("MAC address", device["mac"]),
            ("Name", self.device_name(device)),
            ("Type / OS", f"{kind} / {family}"),
            ("WiFi", device["wifi"] or "-"),
        ], (22, 40))
        if ip == local_network()[0]:
            warn("This is the computer you are using now. Disconnecting it cuts this tool's own WiFi link.")
        if not ask_yes(f"Disconnect {ip} from WiFi?", "n"):
            return
        if self.disconnect(device) and ask_yes("Also block it from reconnecting (MAC filter)?", "n"):
            self.set_block(device["mac"], True, self.device_name(device))

    def disconnect_by_ip(self):
        heading("Disconnect a device by IP")
        self.disconnect_ip(ask("IP address of the device to disconnect"))

    def connected_now(self):
        heading("Real connected devices")
        say("Reading connected devices ...", "cyan")
        self.scan(deep=False, quiet=True)
        online = [d for d in self.devices if d["state"] == "Online"]
        lease_only = len([d for d in self.devices if d["state"] == "Lease only"])
        if not online:
            warn("No online devices found.")
            return
        rows = []
        for number, d in enumerate(online, 1):
            kind, family, _ = self.profile(d)
            blocked = self.store.data["policies"].get(d["mac"], {}).get("blocked")
            rows.append([
                number,
                d["ip"] + (" (R)" if d["role"] == "Router" else " (me)" if d["role"] == "This PC" else ""),
                d["mac"], self.device_name(d), kind, family,
                d["wifi"] or "-", signal_text(d["signal"]), "BLOCKED" if blocked else "allowed",
            ])
        table(
            ["No", "IP", "MAC", "Name", "Type", "OS", "WiFi", "Signal", "Access"], rows,
            [3, 17, 17, 18, 14, 16, 8, 14, 8],
            ["yellow", "cyan", "purple", "white+bold", kind_style, os_style, "teal", signal_style,
             lambda t: "red+bold" if t == "BLOCKED" else "green"],
        )
        say(f"{len(online)} device(s) online" + (f", {lease_only} lease(s) offline" if lease_only else ""), "cyan")
        if not self.driver.live:
            say("Demo mode: connect a real router (/connect) to also see the WiFi interface and signal strength.", "gray")
        ip = ask("Enter an IP to disconnect from WiFi (Enter = skip)", "")
        if ip:
            self.disconnect_ip(ip)

    def guard_mode(self):
        heading("Guard mode - unknown device protection")
        interval = max(3, to_int(ask("Check every N seconds", 10), 10))
        action = ask_choice("When an unknown device is online", ["alert", "disconnect"], "alert")
        seconds = 120
        if action == "disconnect":
            seconds = max(10, to_int(ask("Keep it disconnected for how many seconds", 120), 120))
        rounds = to_int(ask("Rounds (0 = until Ctrl+C)", 0), 0)
        good(f"Guard armed ({action} mode, every {interval}s). Registered WiFi users are trusted.")
        print()
        count = 0
        seen = set()
        caught = 0
        try:
            while rounds == 0 or count < rounds:
                count += 1
                self.scan(deep=False, quiet=True)
                trusted = self.user_map()
                online = [d for d in self.devices if d["state"] == "Online" and d["mac"] != "-" and d["role"] not in ("Router", "This PC")]
                unknown = [d for d in online if d["mac"] not in trusted]
                print(paint(f"[{datetime.now():%H:%M:%S}] ", "gray") + paint(f"online {len(online)}", "green")
                      + paint(" | ", "border") + paint(f"unknown {len(unknown)}", "red+bold" if unknown else "gray"))
                for device in unknown:
                    first = device["mac"] not in seen
                    seen.add(device["mac"])
                    if first:
                        device = enrich(device)
                    kind, family, _ = self.profile(device)
                    print("   " + paint("! UNKNOWN ", "red+bold") + paint(device["ip"], "cyan") + " " + paint(device["mac"], "purple")
                          + " " + paint(f"{device['host']} [{kind} / {family}]", "orange"))
                    if action == "disconnect":
                        caught += 1
                        try:
                            ok, message = self.driver.kick(device["mac"], seconds)
                        except Exception as error:
                            ok, message = False, str(error)
                        (good if ok else warn)(message)
                        self.store.log(f"GUARD disconnect {device['ip']} {device['mac']}: {message}")
                    elif first:
                        self.store.log(f"GUARD alert {device['ip']} {device['mac']}")
                if rounds == 0 or count < rounds:
                    time.sleep(interval)
        except KeyboardInterrupt:
            print()
            warn("Guard mode stopped.")
        say(f"Guard finished: {count} check(s), {len(seen)} unknown device(s) seen, {caught} disconnect(s).", "cyan")

    def wake_device(self):
        heading("Wake a device (Wake-on-LAN)")
        users = self.store.data["users"]
        choice = ask("Wake [1] a registered user or [2] type a MAC", "1") if users else "2"
        if choice == "1":
            index = self.pick_user()
            if index is None:
                return
            mac = users[index]["mac"]
        else:
            mac = ask("MAC address (aa:bb:cc:dd:ee:ff)")
        if not re.match(MAC_PATTERN, mac):
            fail("Invalid MAC address.")
            return
        mac = normalize_mac(mac)
        payload = bytes.fromhex("ff" * 6 + mac.replace(":", "") * 16)
        targets = ["255.255.255.255"]
        ip, mask, _ = local_network()
        try:
            targets.append(str(ipaddress.ip_network(f"{ip}/{mask}", strict=False).broadcast_address))
        except ValueError:
            pass
        sent = 0
        for target in dict.fromkeys(targets):
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            try:
                for port in (9, 7):
                    sock.sendto(payload, (target, port))
                    sent += 1
            except OSError as error:
                warn(f"Could not send to {target}: {error}")
            finally:
                sock.close()
        if sent:
            self.store.log(f"Wake-on-LAN sent to {mac}")
            good(f"Magic packet sent to {mac} ({sent} packets). The device needs Wake-on-LAN enabled in its BIOS and network card.")
        else:
            fail("Could not send the magic packet on this network.")

    def speed_test(self):
        heading("Internet speed test")
        say("Measuring latency ...", "cyan")
        times = tcp_latency()
        rows = []
        if times:
            rows.append(("Latency (average)", f"{sum(times) / len(times):.1f} ms"))
            rows.append(("Jitter", f"{max(times) - min(times):.1f} ms"))
        else:
            rows.append(("Latency", "failed (no internet?)"))
        try:
            say("Testing download (about 8 seconds) ...", "cyan")
            download = http_download_mbps()
            rows.append(("Download", f"{download:.1f} Mbps  {speed_bar(download)}"))
            say("Testing upload ...", "cyan")
            upload = http_upload_mbps()
            rows.append(("Upload", f"{upload:.1f} Mbps  {speed_bar(upload)}"))
            self.store.log(f"Speed test: down {download:.1f} Mbps, up {upload:.1f} Mbps")
        except Exception as error:
            rows.append(("Speed test", f"failed ({error.__class__.__name__}: check your internet connection)"))
        kv_table("Speed Test", rows, (20, 70))

    def dns_test(self):
        heading("DNS lookup test")
        name = ask("Domain to look up", "google.com")
        if not re.fullmatch(r"[A-Za-z0-9.\-]+", name):
            fail("Invalid domain name.")
            return
        rows = []
        for attempt in range(1, 4):
            start = time.time()
            try:
                addresses = sorted({item[4][0] for item in socket.getaddrinfo(name, None)})
                result = ", ".join(addresses[:3])
            except OSError as error:
                result = f"failed ({error.__class__.__name__})"
            rows.append([attempt, f"{(time.time() - start) * 1000:.1f} ms", result])
        table(["Try", "Time", "Result"], rows, [4, 10, 60], ["yellow", "yellow", lambda t: "red" if t.startswith("failed") else "cyan"])

    def traceroute(self):
        heading("Traceroute")
        host = ask("Host or IP", "8.8.8.8")
        if not re.fullmatch(r"[A-Za-z0-9.\-]+", host):
            fail("Invalid host name.")
            return
        if OS == "Windows":
            command = ["tracert", "-d", "-h", "20", host]
        elif shutil.which("traceroute"):
            command = ["traceroute", "-n", "-m", "20", host]
        elif shutil.which("tracepath"):
            command = ["tracepath", "-n", host]
        else:
            fail("traceroute is not installed on this computer.")
            return
        say("Tracing route, please wait ...", "cyan")
        say(run(command, 90), "teal")

    def port_check(self):
        heading("TCP port check")
        host = ask("Device IP on your own network", self.router_ip() or "192.168.1.1")
        if not valid_ip(host):
            fail("Invalid IP address.")
            return
        address = ipaddress.ip_address(host)
        if not (address.is_private or address.is_loopback):
            fail("Port check is limited to private network addresses (your own devices).")
            return
        raw = ask("Ports (comma separated)", "22,80,443,8080")
        ports = [p for p in (to_int(item.strip(), 0) for item in raw.split(",")) if 1 <= p <= 65535][:20]
        rows = []
        for port in ports:
            sock = socket.socket()
            sock.settimeout(1)
            try:
                state = "OPEN" if sock.connect_ex((host, port)) == 0 else "closed"
            except OSError:
                state = "closed"
            finally:
                sock.close()
            try:
                service = socket.getservbyport(port)
            except OSError:
                service = PORTS.get(port, "-")
            rows.append([port, service, state])
        table(["Port", "Service", "State"], rows, [6, 16, 8], ["orange", "white", lambda t: "green+bold" if t == "OPEN" else "gray"])

    def router_log(self):
        heading("Router system log")
        count = min(300, max(5, to_int(ask("How many lines", 40), 40)))
        for line in self.driver.log_lines(count):
            style = "red" if re.search(r"err|fail|crit|alert", line, re.I) else "yellow" if re.search(r"warn", line, re.I) else "gray"
            print(paint(line, style))

    def restart_service(self):
        heading("Restart a router service")
        name = ask_choice("Service", SERVICES, "network")
        if name == "network":
            warn("Restarting network drops WiFi and internet for about 20 seconds.")
        if not ask_yes(f"Restart '{name}' now?", "n"):
            return
        try:
            ok, message = self.driver.restart_service(name)
        except Exception as error:
            ok, message = False, f"Restart failed: {error}"
        self.store.log(f"Restart {name}: {message}")
        (good if ok else fail)(message)

    def set_hostname(self):
        heading("Router hostname")
        value = ask("Router hostname", self.config()["system"]["hostname"])
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9\-]{0,62}", value):
            fail("Hostname may contain letters, digits and dashes only.")
            return
        self.config()["system"]["hostname"] = value
        self.store.log(f"Hostname set to {value}")
        self.store.save()
        self.push("system", {"hostname": value})

    def export_report(self):
        heading("Export report")
        self.ensure_devices()
        kind = ask_choice("Format", ["csv", "json", "both"], "both")
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        folder = os.path.dirname(DATA_FILE)
        saved = []
        if kind in ("csv", "both"):
            path = os.path.join(folder, f"router_report_{stamp}.csv")
            with open(path, "w", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow(["ip", "mac", "name", "type", "os", "vendor", "state", "wifi", "signal_dbm", "kernel", "ports"])
                for d in self.devices:
                    device_type, family, _ = self.profile(d)
                    writer.writerow([
                        d["ip"], d["mac"], self.device_name(d), device_type, family, vendor_of(d["mac"]),
                        d["state"], d["wifi"] or "", d["signal"] or "", d["kernel"], " ".join(map(str, d["ports"])),
                    ])
            saved.append(path)
        if kind in ("json", "both"):
            path = os.path.join(folder, f"router_report_{stamp}.json")
            with open(path, "w", encoding="utf-8") as file:
                json.dump({
                    "generated": datetime.now().isoformat(timespec="seconds"),
                    "developer": DEVELOPER,
                    "router_ip": self.router_ip(),
                    "driver": self.driver.name,
                    "router_config": self.config(),
                    "devices": self.devices,
                    "users": self.store.data["users"],
                    "policies": self.store.data["policies"],
                }, file, indent=2, default=str)
            saved.append(path)
        self.store.log("Report exported: " + ", ".join(os.path.basename(x) for x in saved))
        for path in saved:
            good(f"Saved {path}")
        say("Reports never contain passwords.", "gray")

    def connect_router(self):
        heading("Connect to a real router")
        data = self.store.data
        kind = ask_choice("Router driver", ["demo", "openwrt"], data["driver"]["type"])
        if kind == "demo":
            self.driver = Driver()
            data["driver"]["type"] = "demo"
            self.store.save()
            say(self.driver.test()[1], "yellow")
            return
        ip = ask("Router IP", self.router_ip())
        user = ask("Router username", data["driver"]["user"])
        password = secret("Router password")
        driver = OpenWrtDriver(ip, user, password)
        ok, message = driver.test()
        if not ok:
            fail(message)
            return
        good(message)
        self.driver = driver
        data["router_ip"] = ip
        data["driver"] = {"type": "openwrt", "user": user}
        self.store.log(f"Connected to router {ip} with driver openwrt")
        self.store.save()
        if ask_yes("Load the router's real settings into this tool now?", "y"):
            try:
                self.pull_settings()
            except Exception as error:
                fail(f"Could not read settings: {error}")
        say("Syncing connected devices from the router ...", "cyan")
        self.scan_devices()

    def live_track(self):
        heading("Live router tracking")
        gateway = self.router_ip()
        if not gateway:
            fail("Router IP unknown. Set it in Settings.")
            return
        interval = to_int(ask("Interval seconds", 5), 5)
        rounds = to_int(ask("Rounds (0 = until Ctrl+C)", 0), 0)
        say("Taking baseline scan ...", "cyan")
        self.scan(deep=True, quiet=True)
        known = {(d["mac"] if d["mac"] != "-" else d["ip"]): d for d in self.devices if d["state"] == "Online"}
        good(f"Baseline: {len(known)} device(s) online. Tracking started (Ctrl+C to stop).")
        print()
        sent = lost = count = 0
        times = []
        try:
            while rounds == 0 or count < rounds:
                count += 1
                alive, ttl, ms = ping_once(gateway)
                sent += 1
                if alive:
                    times.append(ms)
                else:
                    lost += 1
                status = paint(f"UP   {ms:.1f} ms", "green") if alive else paint("DOWN", "red+bold")
                print(paint(f"[{datetime.now():%H:%M:%S}] ", "gray") + paint(f"Router {gateway} ", "white") + status
                      + paint(f" | devices online: {len(known)}", "gray"))
                self.scan(deep=False, quiet=True)
                current = {(d["mac"] if d["mac"] != "-" else d["ip"]): d for d in self.devices if d["state"] == "Online"}
                for key in current.keys() - known.keys():
                    device = enrich(current[key])
                    kind, family, _ = self.profile(device)
                    tag = "" if device["mac"] in self.user_map() else paint("  *** ALERT: UNKNOWN DEVICE ***", "red+bold")
                    print("   " + paint("+ JOINED ", "green+bold") + paint(device["ip"], "cyan") + " " + paint(device["mac"], "purple")
                          + " " + paint(self.device_name(device), "white+bold") + paint(f" [{kind} / {family}]", "orange") + tag)
                    self.store.log(f"JOINED {device['ip']} {device['mac']} {self.device_name(device)}")
                for key in known.keys() - current.keys():
                    device = known[key]
                    print("   " + paint("- LEFT   ", "yellow+bold") + paint(device["ip"], "cyan") + " " + paint(device["mac"], "purple")
                          + " " + paint(self.device_name(device), "white"))
                    self.store.log(f"LEFT {device['ip']} {device['mac']}")
                known = current
                if rounds == 0 or count < rounds:
                    time.sleep(interval)
        except KeyboardInterrupt:
            print()
            warn("Tracking stopped.")
        average = sum(times) / len(times) if times else None
        say(f"Summary: sent {sent}, lost {lost} ({lost * 100 // max(sent, 1)}%), "
            f"min {fmt_ms(min(times) if times else None)}, avg {fmt_ms(average)}, "
            f"max {fmt_ms(max(times) if times else None)}", "cyan")

    def bandwidth(self):
        heading("Bandwidth monitor")
        if psutil is None:
            fail("Install psutil first:  pip install psutil")
            return
        rounds = to_int(ask("Seconds to monitor (0 = until Ctrl+C)", 10), 10)
        print(paint(f"{'Time':<10}{'Download KB/s':>16}{'Upload KB/s':>16}", "head"))
        print(paint("─" * 42, "gray"))
        last = psutil.net_io_counters()
        count = 0
        try:
            while rounds == 0 or count < rounds:
                time.sleep(1)
                count += 1
                now = psutil.net_io_counters()
                down = (now.bytes_recv - last.bytes_recv) / 1024
                up = (now.bytes_sent - last.bytes_sent) / 1024
                last = now
                print(paint(f"{datetime.now():%H:%M:%S}  ", "gray") + paint(f"{down:>16.1f}", "green") + paint(f"{up:>16.1f}", "orange"))
        except KeyboardInterrupt:
            print()
            warn("Stopped.")
        total = psutil.net_io_counters()
        say(f"Total since boot: downloaded {total.bytes_recv / 1048576:.1f} MB, uploaded {total.bytes_sent / 1048576:.1f} MB", "cyan")

    def ping_test(self):
        heading("Ping test")
        host = ask("Host to ping", self.router_ip() or "8.8.8.8")
        if not re.fullmatch(r"[A-Za-z0-9.\-]+", host):
            fail("Invalid host name.")
            return
        count = max(1, to_int(ask("How many pings", 4), 4))
        times = []
        for number in range(1, count + 1):
            alive, ttl, ms = ping_once(host)
            if alive:
                times.append(ms)
            print(paint(f"  {number}. ", "yellow") + paint(f"{host}: ", "white")
                  + (paint(f"reply TTL={ttl} time={ms:.1f} ms", "green") if alive else paint("no reply", "red")))
        lost = count - len(times)
        average = sum(times) / len(times) if times else None
        say(f"Sent {count}, received {len(times)}, lost {lost} ({lost * 100 // count}%), avg {fmt_ms(average)}", "cyan")

    def nearby_wifi(self):
        heading("Nearby WiFi networks")
        if OS == "Windows":
            say(run("netsh wlan show networks mode=bssid", 30), "teal")
        elif OS == "Darwin":
            say(run(AIRPORT + " -s", 30), "teal")
        elif shutil.which("nmcli"):
            say(run(["nmcli", "-f", "SSID,SIGNAL,SECURITY,CHAN", "dev", "wifi", "list"], 30), "teal")
        else:
            warn("WiFi scan tool not available (needs nmcli on Linux).")

    def this_computer(self):
        heading("This computer")
        ip, mask, iface = local_network()
        ssid, signal = current_wifi()
        rows = [
            ("Device name", socket.gethostname()),
            ("Device type", local_kind()),
            ("Logged-in user", getpass.getuser()),
            ("Operating system", os_name()),
            ("OS family", os_family()),
            ("Platform", platform.platform()),
            ("Kernel", kernel_name()),
            ("Kernel version", platform.version()[:70]),
            ("Architecture", platform.machine()),
            ("Processor", platform.processor() or "-"),
            ("CPU cores", os.cpu_count()),
        ]
        if psutil:
            memory = psutil.virtual_memory()
            rows += [
                ("RAM", f"{memory.total / 1073741824:.1f} GB total, {memory.percent}% used"),
                ("Uptime", f"{(time.time() - psutil.boot_time()) / 3600:.1f} hours"),
            ]
        disk = shutil.disk_usage(os.path.abspath(os.sep))
        rows += [
            ("Disk", f"{disk.total / 1073741824:.0f} GB total, {disk.free / 1073741824:.0f} GB free"),
            ("IP address", ip),
            ("Subnet mask", mask),
            ("Interface", iface),
            ("MAC address", local_mac()),
            ("WiFi", f"{ssid} ({signal})"),
            ("Python", platform.python_version()),
        ]
        kv_table("This Computer", rows, (20, 72))

    def open_admin(self):
        ip = self.router_ip()
        if not ip:
            fail("Router IP unknown.")
            return
        webbrowser.open(f"http://{ip}")
        good(f"Opened http://{ip} in your browser.")

    def show_logs(self):
        heading("Activity logs")
        logs = self.store.data["logs"][-25:]
        if not logs:
            warn("No activity yet.")
        for entry in logs:
            stamp, _, text = entry.partition("  ")
            style = "red" if "Block" in text or "LEFT" in text else "green" if "JOINED" in text or "Applied" in text else "white"
            print(paint(stamp + "  ", "gray") + paint(text, style))

    def settings(self):
        heading("Settings")
        data = self.store.data
        value = ask("Router IP", data["router_ip"] or get_gateway())
        if value and not valid_ip(value):
            fail("Invalid IP address. Not changed.")
        else:
            data["router_ip"] = value
        self.store.save()
        good("Settings saved.")

    def setup_register_devices(self):
        pending = [d for d in self.devices if d["mac"] != "-" and d["mac"] not in self.user_map() and d["role"] != "Router"]
        if not pending:
            good("All devices are already registered.")
            return
        say(f"{len(pending)} device(s) are not registered. y = register, n = skip, q = stop.", "gray")
        for device in pending:
            kind, family, _ = self.profile(device)
            label = f"Register {device['ip']}  {device['mac']}  {self.device_name(device)}  [{kind} / {family}]?"
            answer = ask(label, "n").lower()
            if answer.startswith("q"):
                break
            if answer.startswith("y"):
                self.register_device(device)

    def setup_wizard(self):
        heading("Setup wizard")
        data = self.store.data
        detected = get_gateway()
        if detected:
            say(f"Detected router (gateway): {detected}", "cyan")
        ip = ask("Router IP", data["router_ip"] or detected or "192.168.1.1")
        if not valid_ip(ip):
            fail("Invalid IP address. Setup cancelled.")
            return
        data["router_ip"] = ip
        self.store.save()
        kind = ask_choice("Driver (openwrt = real control, demo = test only)", ["demo", "openwrt"], data["driver"]["type"])
        if kind == "openwrt":
            user = ask("Router username", data["driver"]["user"])
            password = secret("Router password")
            driver = OpenWrtDriver(ip, user, password)
            ok, message = driver.test()
            if ok:
                good(message)
                self.driver = driver
                data["driver"] = {"type": "openwrt", "user": user}
                self.store.save()
                if ask_yes("Load the router's real settings now?", "y"):
                    try:
                        self.pull_settings()
                    except Exception as error:
                        fail(f"Could not read settings: {error}")
            else:
                fail(message)
                warn("Staying in demo mode.")
                self.driver = Driver()
        else:
            self.driver = Driver()
            data["driver"]["type"] = "demo"
            self.store.save()
            if ask_yes("Set your WiFi name and password now?", "y"):
                self.edit_section("wifi", WIFI_FIELDS, "WiFi settings")
        if ask_yes("Scan connected devices now?", "y"):
            self.scan_devices()
            self.setup_register_devices()
        heading("Setup summary")
        kv_table("Setup", [
            ("Router IP", ip),
            ("Driver", self.driver.name),
            ("Mode", "REAL router" if self.driver.live else "demo"),
            ("WiFi name", self.config()["wifi"]["ssid"]),
            ("Devices found", len(self.devices)),
            ("Registered users", len(self.store.data["users"])),
            ("Developer", DEVELOPER),
        ])
        self.store.log("Setup wizard completed")
        good("Setup finished. Type /config to change router settings or /manage to control devices.")

    def show_help(self):
        heading("Help")
        for command, text in (
            ("number", "run that feature from the menu"),
            ("r", "refresh the screen, router link and device list"),
            ("/scan /status /config ...", "shortcut commands (see list below)"),
            ("?", "show this help"),
            ("0 / q", "exit"),
            ("Ctrl+c", "exit, or stop a running monitor"),
        ):
            print("  " + paint(command.ljust(26), "cyan") + paint(text, "white"))
        print()
        say("Shortcuts: " + "  ".join(sorted(set(ALIASES) | set(EXTRA_ALIASES))), "gray")
        print()
        warn("Real router changes always show a preview and ask before they are applied.")


MENU_GROUPS = [
    ("NETWORK", [
        ("Router information", Manager.router_info, "/info"),
        ("Real connected devices", Manager.connected_now, "/connected"),
        ("Connected devices (scan)", Manager.scan_devices, "/scan"),
        ("Real router live status", Manager.router_status, "/status"),
        ("Live dashboard", Manager.dashboard, "/dashboard"),
        ("Live tracking (alerts)", Manager.live_track, "/track"),
        ("Guard mode (auto kick)", Manager.guard_mode, "/guard"),
        ("Network tools", Manager.network_tools_menu, "/tools"),
    ]),
    ("ROUTER", [
        ("Router configuration", Manager.router_config_menu, "/config"),
        ("Router system manager", Manager.router_system_menu, "/system"),
        ("Pull settings from router", Manager.pull_settings, "/pull"),
        ("Connect to real router", Manager.connect_router, "/connect"),
    ]),
    ("DEVICES", [
        ("Disconnect device by IP", Manager.disconnect_by_ip, "/kick"),
        ("Manage a connected device", Manager.manage_device, "/manage"),
        ("Device full details", Manager.device_details, "/details"),
        ("WiFi users", Manager.wifi_users_menu, "/users"),
        ("Wake a device (WoL)", Manager.wake_device, "/wake"),
    ]),
    ("SYSTEM", [
        ("Setup wizard", Manager.setup_wizard, "/setup"),
        ("This computer details", Manager.this_computer, "/pc"),
        ("Export report", Manager.export_report, "/export"),
        ("Settings", Manager.settings, "/settings"),
        ("Activity logs", Manager.show_logs, "/logs"),
    ]),
]

MENU = [(label, action) for _, items in MENU_GROUPS for label, action, _ in items]
ALIASES = {}
for _index, (_, _, _alias) in enumerate([item for _, items in MENU_GROUPS for item in items], 1):
    ALIASES[_alias] = _index

EXTRA_ALIASES = {
    "/add": ("Add WiFi user", Manager.add_user),
    "/edit": ("Edit / remove WiFi user", Manager.edit_user),
    "/block": ("Block / unblock WiFi user", Manager.block_user),
    "/admin": ("Open router admin page", Manager.open_admin),
    "/bandwidth": ("Bandwidth monitor", Manager.bandwidth),
    "/ping": ("Ping test", Manager.ping_test),
    "/wifi": ("Nearby WiFi networks", Manager.nearby_wifi),
    "/speed": ("Internet speed test", Manager.speed_test),
    "/dns": ("DNS lookup test", Manager.dns_test),
    "/trace": ("Traceroute", Manager.traceroute),
    "/ports": ("TCP port check", Manager.port_check),
    "/routerlog": ("Router system log", Manager.router_log),
    "/restart": ("Restart a router service", Manager.restart_service),
    "/hostname": ("Set router hostname", Manager.set_hostname),
    "/reboot": ("Reboot router", Manager.reboot_router),
}


def resolve_command(choice):
    if choice in ALIASES:
        choice = str(ALIASES[choice])
    if choice.isdigit() and 1 <= int(choice) <= len(MENU):
        return MENU[int(choice) - 1]
    return EXTRA_ALIASES.get(choice)


def run_command(manager, choice):
    entry = resolve_command(choice)
    if entry is None:
        return False
    label, action = entry
    print(paint("Router Manager", "white+bold") + paint("  ›  ", "gray") + paint(label, "cyan"))
    try:
        action(manager)
    except KeyboardInterrupt:
        print()
        warn("Stopped.")
    except Exception as error:
        fail(f"Error: {error}")
    return True


def quick_refresh(manager):
    if manager.driver.live:
        ok, message = manager.driver.test()
        if not ok:
            manager.message = (message, "red")
            return
    if manager.devices:
        manager.scan(deep=False, quiet=True)
    manager.message = (f"Refreshed at {datetime.now():%H:%M:%S}", "green")


def tui_main(manager):
    sys.stdout.write("\033[?1049h")
    sys.stdout.flush()
    try:
        try:
            manager.intro()
        except KeyboardInterrupt:
            sys.stdout.write("\033[?25h")
        while True:
            try:
                choice = manager.home_screen().lower()
            except KeyboardInterrupt:
                break
            if choice in ("0", "q", "exit", "quit"):
                break
            if choice == "r":
                quick_refresh(manager)
                continue
            known = choice in ("?", "help") or resolve_command(choice) is not None
            if not known:
                manager.message = (f"Unknown command '{clip(choice, 20)}'. Type a number from the list.", "red")
                continue
            sys.stdout.write("\033[?1049l")
            sys.stdout.flush()
            print()
            if choice in ("?", "help"):
                manager.show_help()
            else:
                run_command(manager, choice)
            print()
            ask("Press Enter to return to Router Manager")
            sys.stdout.write("\033[?1049h")
            sys.stdout.flush()
    finally:
        sys.stdout.write("\033[?1049l")
        sys.stdout.flush()
    say("Goodbye.", "purple")


def text_main(manager):
    manager.refresh(full=True)
    while True:
        print()
        manager.show_menu()
        print()
        manager.show_status()
        manager.show_prompt_path()
        try:
            choice = manager.read_command().lower()
        except KeyboardInterrupt:
            print()
            say("Goodbye.", "purple")
            break
        if choice in ("0", "q", "exit", "quit"):
            say("Goodbye.", "purple")
            break
        if choice == "r":
            manager.refresh(full=True)
            continue
        if choice in ("?", "help"):
            manager.show_help()
            pause()
            continue
        if run_command(manager, choice):
            pause()
        else:
            warn("Invalid option. Type ? for help.")


def main():
    manager = Manager()
    if INTERACTIVE and RAW_SUPPORT:
        tui_main(manager)
    else:
        text_main(manager)


if __name__ == "__main__":
    main()
