#%%
from typing import List

def kids_with_candies (candies:List[int], remaining_candies:int)->List[bool]:
    limit = max([candy + remaining_candies for candy in candies])
    return [False if candy + remaining_candies == limit else True for candy in candies]



candies = [2,3,5,1,3] 
remaining_candies = 3

print(kids_with_candies(candies=candies, remaining_candies=remaining_candies))
