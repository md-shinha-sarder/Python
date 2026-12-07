import math

n = int(input("Enter a number: "))

square_root = math.sqrt(n)

if square_root == int(square_root):
    remainder = 0
    print("Yes")
else:
    remainder = 1
    print("No")

print("The square root of", n, "is:", square_root)