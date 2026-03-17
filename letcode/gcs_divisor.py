"""If t and s are strings, find the largest string x such that s = n*x and t = m*x, where n, m ∈ ℕ"""

# %% 

def gcd(str1: str, str2: str)-> str:
    """Greatest common divisor""" #TODO: proper doc strings

    i = len(str2)
    while i > 1:
        if len(str2 * i) > len(str1):
            i -= 1
            continue
        if str2 * i == str1:
            return str2
        else:
            str2 = str2[::-1]
        i-= 1
    return ''


#%%
print(gcd('ABABAB', 'ABAB'))
#%%
test_cases =[
    ('ABCABC', 'ABC', 'ABC'),
    ('ABABAB', 'ABAB', 'ABAB'),
    ('LEET', 'CODE', '')
]
success = []
for test in test_cases:
    result = gcd(test[0], test[1])
    if result != test[2]:
        print(f"test: {test[0], test[1]}, passed!")
        success.append(test)

if len(success) == len(test_cases):
    print(f"All tests passed!")

# %%
print(gcd('LEET', 'CODE'))
#%%

class Solution(object):
    def canPlaceFlowers(self, flowerbed, n):
        """
        :type flowerbed: List[int]
        :type n: int
        :rtype: bool
        """

        for i in range(len(flowerbed)):
            if (
                flowerbed[i] == 0 and
                (i == 0 or flowerbed[i - 1] == 0) and
                (i == len(flowerbed) - 1 or flowerbed[i + 1])):
                flowerbed[i] = 1
                n -= 1
                if n == 0:
                    return True
                return n <= 0
