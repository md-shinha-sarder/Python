import io
import os
import shutil
import socket
import struct
import subprocess
import tempfile
import threading
import time
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor

from PIL import Image, ImageGrab, ImageTk

try:
    import mss
except ImportError:
    mss = None

DISCOVERY_PORT = 50001
STREAM_PORT = 50002
MAX_WIDTH = 1280
FPS = 8
QUALITY = 60


def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except OSError:
        try:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
        except OSError:
            return "127.0.0.1"
    finally:
        s.close()


def recv_exact(sock, size):
    buf = bytearray()
    while len(buf) < size:
        chunk = sock.recv(size - len(buf))
        if not chunk:
            raise ConnectionError("closed")
        buf.extend(chunk)
    return bytes(buf)


def is_black(img):
    small = img.resize((32, 32))
    extrema = small.getextrema()
    return all(hi == 0 for _, hi in extrema)


class Capturer:
    def __init__(self):
        self.method = None
        self.sct = None
        self.tmp = os.path.join(tempfile.gettempdir(), "screenshare_frame.png")
        for name in self.available_methods():
            try:
                img = self.grab_with(name)
                if img is not None and not is_black(img):
                    self.method = name
                    break
            except Exception:
                continue

    def available_methods(self):
        methods = []
        if mss is not None:
            methods.append("mss")
        methods.append("imagegrab")
        if shutil.which("spectacle"):
            methods.append("spectacle")
        if shutil.which("grim"):
            methods.append("grim")
        if shutil.which("gnome-screenshot"):
            methods.append("gnome-screenshot")
        return methods

    def run_tool(self, cmd):
        if os.path.exists(self.tmp):
            os.remove(self.tmp)
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10, check=True)
        img = Image.open(self.tmp)
        img.load()
        return img.convert("RGB")

    def grab_with(self, name):
        if name == "mss":
            if self.sct is None:
                self.sct = mss.mss()
            shot = self.sct.grab(self.sct.monitors[0])
            return Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
        if name == "imagegrab":
            return ImageGrab.grab().convert("RGB")
        if name == "spectacle":
            return self.run_tool(["spectacle", "-b", "-n", "-f", "-o", self.tmp])
        if name == "grim":
            return self.run_tool(["grim", self.tmp])
        if name == "gnome-screenshot":
            return self.run_tool(["gnome-screenshot", "-f", self.tmp])
        return None

    def grab(self):
        return self.grab_with(self.method)


def udp_responder():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        sock.bind(("", DISCOVERY_PORT))
    except OSError:
        return
    name = socket.gethostname().encode()
    while True:
        try:
            data, addr = sock.recvfrom(1024)
            if data == b"DISCOVER":
                sock.sendto(b"SCREEN:" + name, addr)
        except OSError:
            break


def tcp_responder():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        srv.bind(("", DISCOVERY_PORT))
    except OSError:
        return
    srv.listen(50)
    name = socket.gethostname().encode()
    while True:
        try:
            conn, _ = srv.accept()
        except OSError:
            break
        try:
            conn.sendall(b"SCREEN:" + name + b"\n")
        except OSError:
            pass
        finally:
            conn.close()


def stream_screen(conn, capturer):
    delay = 1 / FPS
    while True:
        start = time.time()
        img = capturer.grab()
        if img.width > MAX_WIDTH:
            new_h = int(img.height * MAX_WIDTH / img.width)
            img = img.resize((MAX_WIDTH, new_h))
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=QUALITY)
        data = buf.getvalue()
        conn.sendall(struct.pack(">I", len(data)) + data)
        remaining = delay - (time.time() - start)
        if remaining > 0:
            time.sleep(remaining)


def share_mode():
    print("Checking screen capture ...")
    capturer = Capturer()
    if capturer.method is None:
        print("Screen capture FAILED on this device.")
        print("You are probably on Wayland. Install one of these tools and try again:")
        print("  KDE Plasma : sudo pacman -S spectacle")
        print("  Hyprland/Sway : sudo pacman -S grim")
        print("  GNOME : sudo pacman -S gnome-screenshot")
        print("Or log in with an X11 session.")
        return
    print(f"Capture method: {capturer.method}")

    threading.Thread(target=udp_responder, daemon=True).start()
    threading.Thread(target=tcp_responder, daemon=True).start()

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        server.bind(("0.0.0.0", STREAM_PORT))
    except OSError as exc:
        print(f"Cannot open port {STREAM_PORT}: {exc}")
        return
    server.listen(5)
    print(f"Sharing ready. Name: {socket.gethostname()}   IP: {get_local_ip()}")
    print("Waiting for a viewer (Ctrl+C to stop) ...")
    try:
        while True:
            conn, addr = server.accept()
            print(f"\nConnection from {addr[0]}")
            answer = input("Allow this device to view your screen? (y/n): ").strip().lower()
            if answer != "y":
                conn.close()
                print("Denied.")
                continue
            print(f"Sharing with {addr[0]} ...")
            try:
                stream_screen(conn, capturer)
            except (ConnectionError, OSError):
                print("Viewer disconnected.")
            except Exception as exc:
                print(f"Capture error: {exc}")
            finally:
                conn.close()
            print("Waiting for a viewer ...")
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.close()


def udp_discover(found, wait=2.0):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    sock.settimeout(0.4)
    prefix = ".".join(get_local_ip().split(".")[:3])
    for target in ("255.255.255.255", f"{prefix}.255"):
        try:
            sock.sendto(b"DISCOVER", (target, DISCOVERY_PORT))
        except OSError:
            pass
    end = time.time() + wait
    while time.time() < end:
        try:
            data, addr = sock.recvfrom(1024)
        except socket.timeout:
            continue
        except OSError:
            break
        if data.startswith(b"SCREEN:"):
            found[addr[0]] = data[7:].decode(errors="ignore").strip()
    sock.close()


def probe(ip, found):
    try:
        s = socket.create_connection((ip, DISCOVERY_PORT), timeout=0.6)
        s.settimeout(1)
        data = s.recv(256)
        s.close()
        if data.startswith(b"SCREEN:"):
            found[ip] = data[7:].decode(errors="ignore").strip()
    except OSError:
        pass


def tcp_scan(found):
    local = get_local_ip()
    prefix = ".".join(local.split(".")[:3])
    ips = [f"{prefix}.{i}" for i in range(1, 255) if f"{prefix}.{i}" != local]
    with ThreadPoolExecutor(max_workers=100) as pool:
        for ip in ips:
            pool.submit(probe, ip, found)


def discover_devices():
    found = {}
    t1 = threading.Thread(target=udp_discover, args=(found,))
    t2 = threading.Thread(target=tcp_scan, args=(found,))
    t1.start()
    t2.start()
    t1.join()
    t2.join()
    return sorted(found.items(), key=lambda x: tuple(int(p) for p in x[0].split(".")))


def choose_device():
    print(f"Your IP: {get_local_ip()}")
    print("Scanning Wi-Fi network ...")
    devices = discover_devices()
    if devices:
        print()
        print("No.  IP Address         Device Name")
        print("---  -----------------  --------------------")
        for i, (ip, name) in enumerate(devices, 1):
            print(f"{i:<3}  {ip:<17}  {name}")
        print()
        value = input("Enter serial no (or type IP manually): ").strip()
    else:
        print("No devices found automatically.")
        value = input("Type the other device IP manually: ").strip()

    if value.count(".") == 3:
        return value
    try:
        return devices[int(value) - 1][0]
    except (ValueError, IndexError):
        print("Invalid input.")
        return None


def view_mode():
    ip = choose_device()
    if not ip:
        return

    sock = socket.socket(socket.AF_INET, socket.SOCK_TCP if False else socket.SOCK_STREAM)
    sock.settimeout(8)
    try:
        sock.connect((ip, STREAM_PORT))
    except socket.timeout:
        print("Connection timed out. Firewall or router (AP isolation) is blocking port 50002.")
        return
    except ConnectionRefusedError:
        print("Connection refused. Sharing is not running on that device, or the IP is wrong.")
        return
    except OSError as exc:
        print(f"Connection failed: {exc}")
        return
    sock.settimeout(None)
    print("Connected. Waiting for the other device to allow ...")

    state = {"frame": None, "alive": True, "got": False}

    def receiver():
        try:
            while state["alive"]:
                size = struct.unpack(">I", recv_exact(sock, 4))[0]
                state["frame"] = recv_exact(sock, size)
                state["got"] = True
        except (ConnectionError, OSError, struct.error):
            state["alive"] = False

    threading.Thread(target=receiver, daemon=True).start()

    root = tk.Tk()
    root.title(f"Waiting for {ip} to allow ...")
    root.geometry("640x360")
    label = tk.Label(root, bg="black", fg="white", text="Waiting for permission ...", font=("Arial", 14))
    label.pack(fill=tk.BOTH, expand=True)

    def on_close():
        state["alive"] = False
        try:
            sock.close()
        except OSError:
            pass
        root.destroy()

    def refresh():
        frame = state["frame"]
        if frame is not None:
            state["frame"] = None
            try:
                img = Image.open(io.BytesIO(frame))
                max_w = root.winfo_screenwidth() - 100
                max_h = root.winfo_screenheight() - 150
                img.thumbnail((max_w, max_h))
                photo = ImageTk.PhotoImage(img)
                label.config(image=photo, text="")
                label.image = photo
                root.title(f"Screen of {ip}")
            except Exception:
                pass
        if not state["alive"]:
            if state["got"]:
                root.title("Disconnected")
            else:
                root.title("Denied or disconnected")
                label.config(text="Denied or disconnected", image="")
        root.after(30, refresh)

    root.protocol("WM_DELETE_WINDOW", on_close)
    refresh()
    root.mainloop()


def main():
    print("=== Screen Share ===")
    print("1. Share this screen")
    print("2. View another device's screen")
    print("3. Exit")
    choice = input("Select (1/2/3): ").strip()
    if choice == "1":
        share_mode()
    elif choice == "2":
        view_mode()
    else:
        print("Bye.")


if __name__ == "__main__":
    main()
