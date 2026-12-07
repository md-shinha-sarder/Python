import tkinter as tk
import math

def bresenham(x1, y1, x2, y2):
    if x1 > x2:
        x1, y1, x2, y2 = x2, y2, x1, y1

    if x2 != x1:
        m = (y2 - y1) / (x2 - x1)
        c = y1 - m * x1
        sign = "+" if c >= 0 else "-"
        print(f"\nm = ({y2} - {y1}) / ({x2} - {x1}) = {m:.2f}")
        print(f"c = {y1} - ({m:.2f} * {x1}) = {c:.2f}")
        print(f"Equation: y = {m:.2f}x {sign} {abs(c):.2f}")
    else:
        print(f"\nm = ({y2} - {y1}) / ({x2} - {x1}) = Undefined")
        print(f"Equation: x = {x1}")

    
    dx = x2 - x1
    dy = abs(y2 - y1)
    sy = 1 if y2 >= y1 else -1
    steep = dy > dx
    if steep:
        dx, dy = dy, dx

    p = 2 * dy - dx
    x, y = x1, y1
    points = [(x, y)]

    print("\nStep |   p_i |  (x_i, y_i) | (x_i+1, y_i+1)")
    print("-" * 44)

    for step in range(1, dx + 1):
        old_p, old_pt = p, (x, y)
        if p < 0:
            if steep:
                y += sy
            else:
                x += 1
            p += 2 * dy
        else:
            x += 1
            y += sy
            p += 2 * dy - 2 * dx

        points.append((x, y))
        print(f"{step:4d} | {old_p:5d} | {str(old_pt):>11} | {str((x, y)):>14}")

    return points


def draw_graph(points):
    min_x = min(px for px, _ in points) - 1
    max_x = max(px for px, _ in points) + 1
    min_y = min(py for _, py in points) - 1
    max_y = max(py for _, py in points) + 1

    cols = max_x - min_x + 1
    rows = max_y - min_y + 1
    cell = min(50, max(15, 450 // max(cols, rows)))
    left, top = 55, 30

    root = tk.Tk()
    root.title("Bresenham Line Drawing")
    canvas = tk.Canvas(root, width=left + cols * cell + 160, height=top + rows * cell + 50, bg="white", highlightthickness=0)
    canvas.pack()

    for gx in range(min_x, max_x + 1):
        for gy in range(min_y, max_y + 1):
            cx = left + (gx - min_x) * cell
            cy = top + (max_y - gy) * cell
            color = "#166e65" if (gx, gy) == points[-1] else ("#e67832" if (gx, gy) in points else "white")
            " if (gx, gy) == points[-1] else ("#e67832" if (gx, gy) in points else "white")
            canvas.create_rectangle(cx, cy, cx + cell, cy + cell, fill=color, outline="#cfd8dc")

    for gx in range(min_x, max_x + 1):
        canvas.create_text(left + (gx - min_x + 0.5) * cell, top + rows * cell + 18, text=str(gx), fill="#546e7a")
    for gy in range(min_y, max_y + 1):
        canvas.create_text(left - 20, top + (max_y - gy + 0.5) * cell, text=str(gy), fill="#546e7a")

    sx = left + (points[0][0] - min_x + 0.5) * cell
    sy = top + (max_y - points[0][1] + 0.5) * cell
    ex = left + (points[-1][0] - min_x + 0.5) * cell
    ey = top + (max_y - points[-1][1] + 0.5) * cell
    canvas.create_line(sx, sy, ex, ey, fill="#263238", width=2, dash=(6, 4))

    lx = left + cols * cell + 25
    for i, (color, label) in enumerate([("#166e65", "New pixel"), ("#e67832", "Plotted")]):
        ly = top + 20 + i * 42
        canvas.create_rectangle(lx, ly, lx + 24, ly + 24, fill=color, outline="#cfd8dc")
        canvas.create_text(lx + 35, ly + 12, text=label, anchor="w", fill="#263238")

    root.mainloop()


if __name__ == "__main__":
    x1 = int(input("Enter x1: "))
    y1 = int(input("Enter y1: "))
    x2 = int(input("Enter x2: "))
    y2 = int(input("Enter y2: "))

    draw_graph(bresenham(x1, y1, x2, y2))
