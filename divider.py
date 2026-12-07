import math

n= int (input("Enter a number: "))
x= int (input("Enter a divider: "))
if x == 0:
    print("Error: Division by zero is not allowed.")
else:
    result = n / x
    print("Result of division:", result)    