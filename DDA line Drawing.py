"""Digital Differential Analyzer (DDA) line drawing algorithm."""

import math


def dda_steps(x1, y1, x2, y2):
	"""Return each DDA step as (k, exact_x, exact_y, pixel_x, pixel_y)."""
	delta_x = x2 - x1
	delta_y = y2 - y1
	steps = int(max(abs(delta_x), abs(delta_y)))

	if steps == 0:
		return [(0, x1, y1, math.floor(x1 + 0.5), math.floor(y1 + 0.5))]

	x_increment = delta_x / steps
	y_increment = delta_y / steps
	rows = []
	for k in range(steps + 1):
		x = x1 + k * x_increment
		y = y1 + k * y_increment
		rows.append((k, x, y, math.floor(x + 0.5), math.floor(y + 0.5)))
	return rows


def dda_line(x1, y1, x2, y2):
	"""Return the integer pixels connecting two endpoints using DDA."""
	return [(row[3], row[4]) for row in dda_steps(x1, y1, x2, y2)]


def print_table(rows):
	"""Print the exact coordinates and rounded pixels as a terminal table."""
	headers = ("k", "x", "y (exact)", "Pixel (x, round y)")
	formatted_rows = [
		(str(k), f"{x:g}", f"{y:.1f}", f"({pixel_x}, {pixel_y})")
		for k, x, y, pixel_x, pixel_y in rows
	]
	widths = [
		max(len(header), *(len(row[index]) for row in formatted_rows))
		for index, header in enumerate(headers)
	]
	print(" | ".join(header.ljust(widths[index]) for index, header in enumerate(headers)))
	print("-+-".join("-" * width for width in widths))
	for row in formatted_rows:
		print(" | ".join(value.rjust(widths[index]) for index, value in enumerate(row)))


def calculate_slope(x1, y1, x2, y2):
	"""Return the line slope m and the calculation text."""
	delta_x = x2 - x1
	delta_y = y2 - y1

	if delta_x == 0:
		return None, f"m = (y2-y1)/(x2-x1) = ({y2:g}-{y1:g})/({x2:g}-{x1:g}) = Undefined (vertical line)"

	m = delta_y / delta_x
	return m, f"m = (y2-y1)/(x2-x1) = ({y2:g}-{y1:g})/({x2:g}-{x1:g}) = {m:g}"


def print_slope(x1, y1, x2, y2):
	_, calculation = calculate_slope(x1, y1, x2, y2)
	print(calculation)


def show_graph(x1, y1, x2, y2, pixels):
	try:
		import tkinter as tk
	except ImportError:
		print("Tkinter is unavailable; cannot open the graph window.")
		return

	try:
		root = tk.Tk()
	except tk.TclError:
		print("A graphical display is unavailable; cannot open the graph window.")
		return

	root.title("DDA Line Drawing")
	width = 900
	height = 650
	margin = 60
	canvas = tk.Canvas(root, width=width, height=height, background="white")
	canvas.pack(padx=12, pady=12)

	all_x = [x1, x2] + [pixel[0] for pixel in pixels]
	all_y = [y1, y2] + [pixel[1] for pixel in pixels]
	min_x = min(all_x) - 1
	max_x = max(all_x) + 1
	min_y = min(all_y) - 1
	max_y = max(all_y) + 1
	span_x = max_x - min_x
	span_y = max_y - min_y
	scale = min((width - 2 * margin) / span_x, (height - 2 * margin) / span_y)
	plot_width = span_x * scale
	plot_height = span_y * scale
	left = (width - plot_width) / 2
	top = (height - plot_height) / 2

	def to_canvas(x, y):
		return left + (x - min_x) * scale, top + (max_y - y) * scale

	grid_step_x = max(1, int(span_x / 40))
	grid_step_y = max(1, int(span_y / 40))
	first_x = int(min_x // grid_step_x) * grid_step_x
	first_y = int(min_y // grid_step_y) * grid_step_y

	for x in range(first_x, int(max_x) + grid_step_x, grid_step_x):
		canvas_x, _ = to_canvas(x + 0.5, 0)
		canvas.create_line(canvas_x, top, canvas_x, top + plot_height, fill="#e5e7eb")
		if min_x <= x <= max_x:
			label_x, _ = to_canvas(x, 0)
			canvas.create_text(label_x, top + plot_height + 18, text=str(x), fill="#4b5563")
	for y in range(first_y, int(max_y) + grid_step_y, grid_step_y):
		_, canvas_y = to_canvas(0, y + 0.5)
		canvas.create_line(left, canvas_y, left + plot_width, canvas_y, fill="#e5e7eb")
		if min_y <= y <= max_y:
			_, label_y = to_canvas(0, y)
			canvas.create_text(left - 20, label_y, text=str(y), fill="#4b5563")

	axis_x = to_canvas(0, 0)[0] if min_x <= 0 <= max_x else left
	axis_y = to_canvas(0, 0)[1] if min_y <= 0 <= max_y else top + plot_height
	canvas.create_line(left, axis_y, left + plot_width, axis_y, fill="#374151", width=2)
	canvas.create_line(axis_x, top, axis_x, top + plot_height, fill="#374151", width=2)

	start_x, start_y = to_canvas(x1, y1)
	end_x, end_y = to_canvas(x2, y2)
	for pixel_x, pixel_y in pixels:
		cell_left, cell_bottom = to_canvas(pixel_x - 0.5, pixel_y - 0.5)
		cell_right, cell_top = to_canvas(pixel_x + 0.5, pixel_y + 0.5)
		canvas.create_rectangle(
			cell_left,
			cell_top,
			cell_right,
			cell_bottom,
			fill="#ed7837",
			outline="#ffffff",
			width=1,
		)
	canvas.create_line(start_x, start_y, end_x, end_y, fill="black", width=3)

	canvas.create_text(width / 2, 22, text="DDA Line Drawing", font=("TkDefaultFont", 14, "bold"))
	m, slope_text = calculate_slope(x1, y1, x2, y2)
	canvas.create_text(width / 2, 43, text=slope_text, font=("TkDefaultFont", 10), fill="#111827")
	canvas.create_text(left, height - 18, text=f"Start: ({x1:g}, {y1:g})", anchor="w", fill="#dc2626")
	canvas.create_text(width - margin, height - 18, text=f"End: ({x2:g}, {y2:g})", anchor="e", fill="#dc2626")

	root.mainloop()


def main():
	try:
		x1 = float(input("Enter x1: "))
		y1 = float(input("Enter y1: "))
		x2 = float(input("Enter x2: "))
		y2 = float(input("Enter y2: "))
	except ValueError:
		print("Please enter valid numbers.")
		return

	print_slope(x1, y1, x2, y2)
	rows = dda_steps(x1, y1, x2, y2)
	print_table(rows)
	show_graph(x1, y1, x2, y2, [(row[3], row[4]) for row in rows])


if __name__ == "__main__":
	main()
