"""Given a list of integers,  return a list of products of all elements ignoring the i-th element"""

from typing import List

nums = [1,2,3,4] # -> [24, 12, 8, 6]



def self_product(nums: List[int]) -> List[int]:
    """use O(n) operation for this instead O(n**2)"""

    prefix = 1
    products= [1] * len(nums)
    for i in range(len(products)):
        products[i] = prefix
        prefix *= nums[i]
    return products


nums = [1, 2, 3, 4]
print(self_product(nums))


