# find missing element 
arr = [1,2,4,5,6,7]
n = 7
total_sum = n*(n+1)//2
arr_sum = sum(arr) 
missing = total_sum-arr_sum
print(missing)

#print hello world
print("hello world")
    
# find the first repecting number 
 arr = [1,1,2,3,1,1,2,4]
count = 0
for i in arr:
  if i == 1:
    count +=1
    print (i)