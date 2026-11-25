import subprocess
import platform
import socket
import urllib.request
import json

def get_wifi_networks():
    """Scans for nearby WiFi networks based on the OS."""
    os_name = platform.system()
    networks = []

    print("\n[+] Scanning for WiFi networks...")
    try:
        if os_name == "Windows":
            # Windows command to list WiFi networks
            output = subprocess.check_output("netsh wlan show networks", shell=True, text=True)
            for line in output.split('\n'):
                if "SSID" in line:
                    ssid = line.split(":")[1].strip()
                    if ssid:  # Ignore empty SSIDs
                        networks.append(ssid)

        elif os_name == "Linux":
            # Linux command to list WiFi networks (requires NetworkManager)
            output = subprocess.check_output("nmcli -t -f SSID dev wifi", shell=True, text=True)
            for ssid in output.split('\n'):
                if ssid.strip():
                    networks.append(ssid.strip())
        else:
            print("[-] Unsupported OS for WiFi scanning.")

    except subprocess.CalledProcessError:
        print("[-] Error running WiFi scan command. Ensure your WiFi adapter is on.")
    except Exception as e:
        print(f"[-] An error occurred: {e}")

    # Return unique networks
    return list(set(networks))

def get_ip_details():
    """Fetches local IP and public IP details using a public API."""
    print("\n[+] Fetching IP Tracking Details...")
    details = {}

    # 1. Get Local (Private) IP
    try:
        # A dummy connection to figure out the active local network interface
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        details['Local IP'] = s.getsockname()[0]
        s.close()
    except Exception:
        details['Local IP'] = "Could not determine local IP"

    # 2. Get Public IP and Geo-location details via ip-api
    try:
        # ip-api provides free IP geolocation mapping without an API key
        with urllib.request.urlopen("http://ip-api.com/json/") as response:
            data = json.loads(response.read().decode())
            if data['status'] == 'success':
                details['Public IP'] = data.get('query')
                details['ISP'] = data.get('isp')
                details['City'] = data.get('city')
                details['Region'] = data.get('regionName')
                details['Country'] = data.get('country')
            else:
                details['Public IP'] = "Failed to fetch details"
    except Exception as e:
        details['Public IP Error'] = "Check your internet connection."

    return details

def main():
    # 1. Show WiFi Networks
    wifi_list = get_wifi_networks()
    if wifi_list:
        print("-" * 30)
        print("Available WiFi Networks:")
        print("-" * 30)
        for i, wifi in enumerate(wifi_list, 1):
            print(f" {i}. {wifi}")
    else:
        print("No WiFi networks found.")

    # 2. Show IP Details
    ip_info = get_ip_details()
    print("\n" + "-" * 30)
    print("IP Tracking & Network Details:")
    print("-" * 30)
    for key, value in ip_info.items():
        print(f" {key:<10}: {value}")
    print("-" * 30)

if __name__ == "__main__":
    main()
