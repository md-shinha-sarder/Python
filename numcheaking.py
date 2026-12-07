
import math

n = int(input("Enter 1st number: "))
x = int(input("Enter last number: "))

prime_numbers = []
not_prime_numbers = []

for num in range(n, x + 1):
    if num > 1:
        is_prime = True

        for i in range(2, int(math.sqrt(num)) + 1):
            if num % i == 0:
                is_prime = False
                break

        if is_prime:
            prime_numbers.append(num)
        else:
            not_prime_numbers.append(num)
    else:
        not_prime_numbers.append(num)

print("\nPrime numbers between", n, "and", x, "are:")
print(prime_numbers)

print("\nNot prime numbers between", n, "and", x, "are:")
print(not_prime_numbers)
