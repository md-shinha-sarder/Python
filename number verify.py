import re
import os
import threading
import tkinter as tk
from tkinter import messagebox

import requests
import phonenumbers
from phonenumbers import geocoder, carrier, timezone

API_URL = "https://api.apilayer.com/number_verification/validate"
API_KEY = os.environ.get("APILAYER_KEY", "")


def fetch_api_data(number):
    if not API_KEY:
        return {}
    try:
        resp = requests.get(
            API_URL,
            params={"number": number},
            headers={"apikey": API_KEY},
            timeout=5,
        )
        if resp.status_code == 200:
            return resp.json()
    except requests.RequestException:
        pass
    return {}


def build_result(parsed, number, api_data):
    is_valid = phonenumbers.is_valid_number(parsed)
    national = phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.NATIONAL)
    international = phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.INTERNATIONAL)

    country_name = api_data.get("country_name") or "Unknown"
    country_code = api_data.get("country_code") or str(parsed.country_code)
    local_format = api_data.get("local_format") or national
    intl_format = api_data.get("international_format") or international

    geo_location = geocoder.description_for_number(parsed, "en")
    location = api_data.get("location") or geo_location or "Unknown"
    region = geo_location or "Unknown"
    carrier_name = carrier.name_for_number(parsed, "en") or "Unknown"
    zones = timezone.time_zones_for_number(parsed)
    zone_text = ", ".join(zones) if zones else "Unknown"

    lines = [
        f"Validate Phone Number : {'Valid' if is_valid else 'Invalid/Incomplete'}",
        f"Country name         : {country_name}",
        f"Country code         : {country_code}",
        f"Local format         : {local_format}",
        f"International number : {intl_format}",
        f"Location             : {location}",
        f"Validity             : {is_valid}",
        f"State/City/Region    : {region}",
        f"Carrier/Network      : {carrier_name}",
        f"Timezone             : {zone_text}",
    ]
    return "\n".join(lines)


def show_result(text):
    output_text.config(state=tk.NORMAL)
    output_text.delete("1.0", tk.END)
    output_text.insert(tk.END, text)
    output_text.config(state=tk.DISABLED)
    btn_check.config(state=tk.NORMAL)


def worker(number, parsed):
    api_data = fetch_api_data(number) if phonenumbers.is_valid_number(parsed) else {}
    result = build_result(parsed, number, api_data)
    root.after(0, show_result, result)


def check_number():
    raw = entry.get().strip()
    if not raw:
        messagebox.showwarning("Warning", "Please enter a mobile number.")
        return

    cleaned = re.sub(r"[^\d+]", "", raw)
    if not cleaned.startswith("+"):
        cleaned = "+" + cleaned

    try:
        parsed = phonenumbers.parse(cleaned)
    except phonenumbers.NumberParseException:
        messagebox.showerror("Error", "Invalid number format. Include the country code.")
        return

    btn_check.config(state=tk.DISABLED)
    threading.Thread(target=worker, args=(cleaned, parsed), daemon=True).start()


def show_about():
    messagebox.showinfo("About", "Mobile Number Validation Tool")


root = tk.Tk()
root.title("Mobile Number Validation")
root.geometry("700x550")
root.configure(bg="#f0f0f0")

top_frame = tk.Frame(root, bg="black")
top_frame.pack(fill=tk.X)

tk.Label(
    top_frame,
    text="MOBILE NUMBER VALIDATION",
    bg="black",
    fg="#00ff00",
    font=("Courier", 18, "bold"),
    pady=15,
).pack()

mid_frame = tk.Frame(root, bg="#f0f0f0")
mid_frame.pack(pady=10)

tk.Label(mid_frame, text="Enter your mobile number:", font=("Arial", 12), bg="#f0f0f0").pack()

entry = tk.Entry(mid_frame, font=("Arial", 12), width=40, justify=tk.CENTER)
entry.pack(pady=8)
entry.bind("<Return>", lambda event: check_number())

btn_frame = tk.Frame(mid_frame, bg="#f0f0f0")
btn_frame.pack(pady=5)

btn_check = tk.Button(btn_frame, text="Check", width=15, font=("Arial", 11), bd=2, command=check_number)
btn_check.grid(row=0, column=0, padx=15)

btn_about = tk.Button(btn_frame, text="About", width=15, font=("Arial", 11), bd=2, command=show_about)
btn_about.grid(row=0, column=1, padx=15)

output_frame = tk.Frame(root, bg="#f0f0f0")
output_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=10)

output_text = tk.Text(output_frame, font=("Courier", 11), bg="white", fg="black", bd=2, relief=tk.SUNKEN, state=tk.DISABLED)
output_text.pack(fill=tk.BOTH, expand=True)

root.mainloop()
