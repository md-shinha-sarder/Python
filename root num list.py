
import math

n = int(input("Enter 1st number: "))
x = int(input("Enter last number: "))

square_numbers = []
not_square_numbers = []

for num in range(n, x + 1):
    root = math.sqrt(num) if num >= 0 else -1

    if root >= 0 and root == int(root):
        square_numbers.append(num)
        print(num, "=", int(root), "x", int(root), "True")
    else:
        not_square_numbers.append(num)

print("\nSquare Root Numbers (True):")
print(square_numbers)

print("\nNot Square Root Numbers (False):")
print(not_square_numbers)
