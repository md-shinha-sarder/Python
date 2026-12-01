import math
import tkinter as tk

print("DDA Line Drawing Algorithm")
x1 = float(input("Enter x1: "))
y1 = float(input("Enter y1: "))
x2 = float(input("Enter x2: "))
y2 = float(input("Enter y2: "))


dx = x2 - x1
dy = y2 - y1
steps = int(max(abs(dx), abs(dy)))
x_inc = dx / steps if steps else 0
y_inc = dy / steps if steps else 0

rows = []
for k in range(steps + 1):
    x = x1 + k * x_inc
    y = y1 + k * y_inc
    px = math.floor(x + 0.5)
    py = math.floor(y + 0.5)
    rows.append((k, x, y, px, py))

m = dy / dx if dx != 0 else None
print("m = y2 - y1 / x2 - x1")
print(f"m = {y2} - {y1} / {x2} - {x1}")
print("\nSlope (m):", f"{m:g}" if m is not None else "Undefined")
print("-" * 58)
print(f"{'k':>4} | {'x':>10} | {'y':>10} | {'Pixel':>16}")
print("-" * 58)
for k, x, y, px, py in rows:
    print(f"{k:>4} | {x:>10.2f} | {y:>10.2f} | {f'({px}, {py})':>16}")
print("-" * 58)

root = tk.Tk()
root.title("DDA Line Drawing Algorithm")
root.geometry("900x600")

canvas = tk.Canvas(root, width=850, height=550, bg="white")
canvas.pack(padx=20, pady=20)

pixels = [(px, py) for _, _, _, px, py in rows]
xs = [x1, x2] + [px for px, py in pixels]
ys = [y1, y2] + [py for px, py in pixels]
min_x, max_x = min(xs) - 1, max(xs) + 1
min_y, max_y = min(ys) - 1, max(ys) + 1

width, height, margin = 850, 550, 50
scale = min((width - 2 * margin) / (max_x - min_x),
            (height - 2 * margin) / (max_y - min_y))
plot_w = (max_x - min_x) * scale
plot_h = (max_y - min_y) * scale
left = (width - plot_w) / 2
top = (height - plot_h) / 2

def point(x, y):
    return left + (x - min_x) * scale, top + (max_y - y) * scale

for x in range(int(min_x), int(max_x) + 1):
    cx, _ = point(x, 0)
    canvas.create_line(cx, top, cx, top + plot_h, fill="#dbe0e5")
    canvas.create_text(cx, top + plot_h + 18, text=str(x))
for y in range(int(min_y), int(max_y) + 1):
    _, cy = point(0, y)
    canvas.create_line(left, cy, left + plot_w, cy, fill="#dbe0e5")
    canvas.create_text(left - 20, cy, text=str(y))

for px, py in pixels:
    xa, ya = point(px - 0.5, py - 0.5)
    xb, yb = point(px + 0.5, py + 0.5)
    canvas.create_rectangle(xa, yb, xb, ya, fill="#ed7837", outline="white")

xa, ya = point(x1, y1)
xb, yb = point(x2, y2)
canvas.create_line(xa, ya, xb, yb, fill="black", width=2)
canvas.create_oval(xa - 5, ya - 5, xa + 5, ya + 5, fill="blue")
canvas.create_oval(xb - 5, yb - 5, xb + 5, yb + 5, fill="blue")

root.mainloop()
