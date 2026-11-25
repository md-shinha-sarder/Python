import os
import platform
import socket
import psutil
from datetime import datetime

def get_size(bytes_val, suffix="B"):
    factor = 1024
    for unit in ["", "K", "M", "G", "T", "P"]:
        if bytes_val < factor:
            return f"{bytes_val:.2f}{unit}{suffix}"
        bytes_val /= factor

print("-" * 50)
print("PC SYSTEM DATA")
print("-" * 50)
print(f"{'Property':<15} | {'Value'}")
print("-" * 50)

print(f"{'System':<15} | {platform.system()}")
print(f"{'Node Name':<15} | {platform.node()}")
print(f"{'Release':<15} | {platform.release()}")
print(f"{'Version':<15} | {platform.version()}")
print(f"{'Processor':<15} | {platform.processor()}")
try:
    print(f"{'IP Address':<15} | {socket.gethostbyname(socket.gethostname())}")
except:
    pass
print(f"{'Total RAM':<15} | {get_size(psutil.virtual_memory().total)}")
print(f"{'Total Disk':<15} | {get_size(psutil.disk_usage(os.path.abspath(os.sep)).total)}")

print("\n" + "-" * 100)
print("FILES DATA (Showing first 50 files in current folder)")
print("-" * 100)
print(f"{'File Name':<50} | {'Size':<10} | {'Modified Time'}")
print("-" * 100)

count = 0
start_path = os.getcwd()

for root, dirs, files in os.walk(start_path):
    for name in files:
        if count >= 50:
            break
        filepath = os.path.join(root, name)
        try:
            stat_info = os.stat(filepath)
            size = get_size(stat_info.st_size)
            mtime = datetime.fromtimestamp(stat_info.st_mtime).strftime('%Y-%m-%d %H:%M:%S')

            # File name length limit for perfect table formatting
            display_name = name if len(name) <= 48 else name[:45] + "..."

            print(f"{display_name:<50} | {size:<10} | {mtime}")
            count += 1
        except Exception:
            pass
    if count >= 50:
        break

print("-" * 100)
