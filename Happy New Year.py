import math
import random
import tkinter as tk

W, H = 900, 560
COLORS = ["#ffd746", "#ff5f6e", "#50dcff", "#aa78ff", "#6effa0", "#ffa53c", "#ff6edc"]

root = tk.Tk()
root.title("Happy New Year 2027")
canvas = tk.Canvas(root, width=W, height=H, bg="#080a22", highlightthickness=0)
canvas.pack()

stars = [(random.randint(0, W), random.randint(0, int(H * 0.75)), random.randint(1, 2)) for _ in range(70)]
particles = []
frame = 0


def launch():
    x = random.randint(120, W - 120)
    y = random.randint(80, H // 2)
    c1 = random.choice(COLORS)
    c2 = random.choice(COLORS)
    for i in range(42):
        a = (math.tau * i) / 42 + random.uniform(-0.1, 0.1)
        s = random.uniform(2.5, 6.5)
        particles.append([x, y, math.cos(a) * s, math.sin(a) * s, c1 if i % 3 else c2, random.randint(24, 42)])


def update():
    global frame
    canvas.delete("all")
    t = frame / 30

    for sx, sy, sr in stars:
        if (frame + sx) % 25 < 18:
            canvas.create_oval(sx - sr, sy - sr, sx + sr, sy + sr, fill="#fff8d6", outline="")

    if t < 3:
        n = 3 - int(t)
        pulse = 1 - (t - int(t))
        r = 75 + int(45 * (1 - pulse))
        canvas.create_oval(W / 2 - r, H / 2 - r, W / 2 + r, H / 2 + r, outline="#ffd746", width=5)
        canvas.create_text(W / 2, H / 2, text=str(n), fill="#fff0b0", font=("Arial", 96, "bold"))
    else:
        if frame % 14 == 0:
            launch()

        alive = []
        for p in particles:
            p[0] += p[2]
            p[1] += p[3]
            p[2] *= 0.96
            p[3] = p[3] * 0.96 + 0.12
            p[5] -= 1
            if p[5] > 0:
                rad = max(1, p[5] / 10)
                canvas.create_oval(p[0] - rad, p[1] - rad, p[0] + rad, p[1] + rad, fill=p[4], outline="")
                alive.append(p)
        particles[:] = alive

        y_col = "#ffd746" if frame % 20 < 10 else "#fff090"
        canvas.create_text(W / 2, H / 2 - 75, text="HAPPY NEW YEAR", fill="white", font=("Arial", 44, "bold"))
        canvas.create_text(W / 2, H / 2 + 25, text="2027", fill=y_col, font=("Arial", 104, "bold"))
        canvas.create_text(W / 2, H / 2 + 120, text="Wishing you joy, health & success", fill="#dce6ff", font=("Arial", 20))

    frame += 1
    root.after(33, update)


update()
root.mainloop()
