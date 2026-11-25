import sys
import subprocess
import re
import socket
import datetime
import urllib.request
import json
import time
import shutil
import concurrent.futures

try:
    import speedtest
    SPEEDTEST_AVAILABLE = True
except ImportError:
    SPEEDTEST_AVAILABLE = False

try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False


def install_requirements():
    required_packages = {
        "speedtest-cli": "speedtest",
        "psutil": "psutil"
    }
    for package, import_name in required_packages.items():
        try:
            __import__(import_name)
        except ImportError:
            print(f"[*] Missing library '{package}'. Auto-installing now, please wait...")
            try:
                subprocess.check_call([sys.executable, "-m", "pip", "install", package], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except Exception:
                pass

def get_isp_info():
    try:
        req = urllib.request.Request('https://ipinfo.io/json', headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=5) as response:
            data = json.loads(response.read().decode())
            return data.get('org', 'Unknown ISP'), data.get('ip', 'Unknown Public IP'), data.get('city', 'Unknown City')
    except Exception:
        return "Unknown ISP", "Unknown IP", "Unknown City"

def get_router_ip():
    try:
        if shutil.which("ipconfig"):
            output = subprocess.check_output("ipconfig", shell=True).decode(errors="ignore")
            for line in output.splitlines():
                if "Default Gateway" in line:
                    match = re.search(r"(\d{1,3}(?:\.\d{1,3}){3})", line)
                    if match:
                        return match.group(1)
        if shutil.which("ip"):
            output = subprocess.check_output("ip route show default", shell=True).decode(errors="ignore")
            match = re.search(r"(\d{1,3}(?:\.\d{1,3}){3})", output)
            if match:
                return match.group(1)
    except Exception:
        pass
    return "Unknown"

def run_speed_test():
    if not SPEEDTEST_AVAILABLE:
        return "N/A", "N/A"
    try:
        st = speedtest.Speedtest(secure=True)
        st.get_best_server()
        download_speed = st.download() / 1_000_000
        upload_speed = st.upload() / 1_000_000
        return f"{download_speed:.2f} Mbps", f"{upload_speed:.2f} Mbps"
    except Exception:
        return "Timeout", "Timeout"

def get_pc_data_usage():
    if not PSUTIL_AVAILABLE:
        return "N/A", "N/A"
    try:
        net_io = psutil.net_io_counters()
        downloaded = net_io.bytes_recv / (1024 * 1024)
        uploaded = net_io.bytes_sent / (1024 * 1024)
        return f"{downloaded:.2f} MB", f"{uploaded:.2f} MB"
    except Exception:
        return "Error", "Error"

def get_saved_wifi_password():
    try:
        if shutil.which("netsh"):
            output = subprocess.check_output("netsh wlan show interfaces", shell=True).decode(errors="ignore")
            ssid_match = re.search(r"^\s*SSID\s*:\s*(.*)$", output, re.MULTILINE)
            if ssid_match:
                ssid_name = ssid_match.group(1).strip()
                profile_info = subprocess.check_output(f'netsh wlan show profile name="{ssid_name}" key=clear', shell=True).decode(errors="ignore")
                password_match = re.search(r"Key Content\s*:\s*(.*)$", profile_info, re.MULTILINE)
                if password_match:
                    return ssid_name, password_match.group(1).strip()
                return ssid_name, "Open Network / Not Saved"
    except Exception:
        pass
    return "Not Connected to Wi-Fi", "N/A"

def ping_ip(ip):
    try:
        if sys.platform.startswith("win"):
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            subprocess.call(["ping", "-n", "1", "-w", "500", ip], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, startupinfo=startupinfo)
        else:
            subprocess.call(["ping", "-c", "1", "-W", "1", ip], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass

def get_actual_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "192.168.1.100"

def scan_network_active(subnet):
    with concurrent.futures.ThreadPoolExecutor(max_workers=50) as executor:
        for i in range(1, 255):
            ip = f"{subnet}.{i}"
            executor.submit(ping_ip, ip)
    time.sleep(2)

def get_device_category(name):
    name_lower = name.lower()
    if any(keyword in name_lower for keyword in ["android", "iphone", "phone", "mobile", "galaxy"]):
        return "Mobile"
    elif any(keyword in name_lower for keyword in ["ipad", "tab", "pad"]):
        return "Tablet"
    elif any(keyword in name_lower for keyword in ["desktop", "laptop", "pc", "mac", "windows"]):
        return "Laptop / PC"
    elif any(keyword in name_lower for keyword in ["tv", "smart", "chromecast"]):
        return "Smart TV"
    else:
        return "Unknown"

def parse_arp_output(output):
    devices = []
    for line in output.splitlines():
        ip_match = re.search(r"(\d{1,3}(?:\.\d{1,3}){3})", line)
        mac_match = re.search(r"([0-9a-fA-F]{2}[:-][0-9a-fA-F]{2}[:-][0-9a-fA-F]{2}[:-][0-9a-fA-F]{2}[:-][0-9a-fA-F]{2}[:-][0-9a-fA-F]{2})", line)
        if ip_match and mac_match:
            devices.append((ip_match.group(1), mac_match.group(1).replace('-', ':').upper()))
    return devices

def get_devices(router_ip):
    devices = []
    raw_pairs = []

    # FORCED ARP EXECUTION (Bypassing shutil.which check that fails on some Windows)
    try:
        output = subprocess.check_output("arp -a", shell=True).decode(errors="ignore")
        raw_pairs.extend(parse_arp_output(output))
    except Exception as e:
        print(f"[DEBUG] Failed to run arp command: {e}")

    for ip, mac in raw_pairs:
        if ip == router_ip or ip.startswith("224.") or ip.startswith("239.") or ip.endswith(".255") or ip == "127.0.0.1":
            continue
        try:
            socket.setdefaulttimeout(0.5)
            name = socket.gethostbyaddr(ip)[0]
        except Exception:
            name = "Unknown"

        category = get_device_category(name)
        devices.append((ip, mac, name, category))

    return list(set(devices)), len(raw_pairs)

def main():
    install_requirements()
    current_time = datetime.datetime.now().strftime("%Y-%m-%d %I:%M:%S %p")

    print("\nLoading Network & ISP Data... (Deep Scan & Speed test takes 10-20 seconds)\n")

    local_ip = get_actual_local_ip()
    subnet = ".".join(local_ip.split('.')[:-1])

    isp_name, public_ip, city = get_isp_info()
    router_ip = get_router_ip()
    dl_speed, ul_speed = run_speed_test()
    pc_dl_data, pc_ul_data = get_pc_data_usage()
    wifi_name, wifi_pass = get_saved_wifi_password()

    scan_network_active(subnet)
    devices, raw_count = get_devices(router_ip)

    print("="*115)
    print(f" ULTIMATE NETWORK & ISP DASHBOARD | {current_time}")
    print("="*115)
    print(f" ISP Name            : {isp_name}")
    print(f" ISP Location (City) : {city}")
    print(f" Public IP Address   : {public_ip}")
    print(f" Connected Wi-Fi Name: {wifi_name}")
    print(f" Wi-Fi Password      : {wifi_pass}")
    print("-" * 115)
    print(f" Internet Speed Test : Download: {dl_speed} | Upload: {ul_speed}")
    print(f" Local PC Data Usage : Downloaded: {pc_dl_data} | Uploaded: {pc_ul_data} (Since Last Boot)")
    print("="*115)

    # --- DEBUG INFO ADDED HERE ---
    print(f" [DEBUG] Script Local IP   : {local_ip}")
    print(f" [DEBUG] Scanned Subnet    : {subnet}.1 to {subnet}.254")
    print(f" [DEBUG] Router IP matched : {router_ip}")
    print(f" [DEBUG] Raw ARP Entries   : {raw_count} (Before filtering out broadcast/router IPs)")
    print("="*115)

    print(f"| {'IP Address':<15} | {'MAC Address':<17} | {'Device Category':<15} | {'Device Name (Hostname)':<55} |")
    print("-" * 115)

    if not devices:
        print(f"| {'No active devices found (excluding router).':<111} |")
    else:
        sorted_devices = sorted(devices, key=lambda x: tuple(map(int, x[0].split('.'))))
        for ip, mac, name, category in sorted_devices:
            print(f"| {ip:<15} | {mac:<17} | {category:<15} | {name[:55]:<55} |")

    print("="*115)
    print(f"Total Client Devices Tracked: {len(devices)}")

if __name__ == "__main__":
    main()
