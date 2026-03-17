# %% 
from typing import List
nums  = [1, 2, 3, 4] # self_product - >  [24, 12, 8, 6]

def non_self_product_opt_in_order_and_mem(nums: List[int]) -> List[int]:
    pass

def non_self_product_opt_in_order(nums: List[int]) -> List[int]:
    """
    O(n) solution 
    Return a list,  where the i-th element in the result is
    the product of all elements in nums excluding the i-th element
    """
    base_r = 1
    base_l = 1
    result_r = [1] * len(nums)
    result_l = [1] * len(nums)
    result = [1] * len(nums)
    for i in range(len(nums)):
        result_r[i] = base_r
        base_r *= nums[i]

    nums.reverse()

    for i in range(len(nums)):
        result_l[i] = base_l
        base_l *= nums[i]
    result_l.reverse()

    if len(result_l) != len(result_r):
        raise ValueError("Partial Products are not of the same length")

    for i in range(len(result_l)):
        result[i] = result_l[i] * result_r[i]
    return result


    
def non_self_product(nums: List[int]) -> List[int]:
    """
    O(n**2) solution
    Return a list,  where the i-th element in the result is
    the product of all elements in nums excluding the i-th element
    """
    result = []
    for i in range(len(nums)):
        excluding_product = 1
        for j in range(len(nums)):
            if i == j:
                pass
            else:
                excluding_product *= nums[j]
        result.append(excluding_product)
    return result

# %%
print(non_self_product_opt_in_order(nums))
