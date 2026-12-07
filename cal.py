a = input( )
b = input( )
a = int(a)
b = int(b)
sum = a + b
mul = a * b
sub = a - b
div = a / b
G= 6.6673*10**-11
F= (G*a*b)/(a-b)**2
print ("a=", a)
print ("b=", b)
print("Sum:", sum)
print("Difference:", sub)
print("Product:", mul)
print("Quotient:", div)
print("Force:", F)