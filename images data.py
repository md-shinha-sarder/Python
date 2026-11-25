# ============================================================
#        IMAGE METADATA EXTRACTOR — THE CYBER BITE
# ============================================================

import sys
import subprocess


# Automatically install Pillow if it is not installed
try:
    from PIL import Image
    from PIL.ExifTags import TAGS

except ImportError:
    print("[!] Pillow not found.")
    print("[+] Installing Pillow automatically...")

    subprocess.check_call([
        sys.executable,
        "-m",
        "pip",
        "install",
        "Pillow"
    ])

    from PIL import Image
    from PIL.ExifTags import TAGS


def get_metadata(image_path):
    try:
        image = Image.open(image_path)
        exif_data = image.getexif()

        print("\n" + "=" * 55)
        print("             IMAGE METADATA")
        print("              THE CYBER BITE")
        print("=" * 55)

        print(f"\n[+] File   : {image_path}")
        print(f"[+] Format : {image.format}")
        print(f"[+] Size   : {image.size}")
        print(f"[+] Mode   : {image.mode}")

        if not exif_data:
            print("\n[-] No EXIF metadata found.")
            return

        print("\n[+] EXIF Metadata")
        print("-" * 55)

        for tag_id, value in exif_data.items():
            tag_name = TAGS.get(tag_id, tag_id)
            print(f"{tag_name:25}: {value}")

        print("-" * 55)
        print("[+] Metadata extraction completed.")
        print("    By The Cyber Bite")

    except FileNotFoundError:
        print("[-] Error: File not found.")
        print("[!] Please check the image path.")

    except Exception as e:
        print(f"[-] An error occurred: {e}")


if __name__ == "__main__":

    print("""
============================================================
             < IMAGE METADATA EXTRACTOR >

                    THE CYBER BITE
============================================================
          Analyze • Extract • Understand
============================================================
""")

    file_path = input(
        "Enter image file name or path: "
    ).strip()

    get_metadata(file_path)
