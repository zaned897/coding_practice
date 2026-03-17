""""""
# TODO: script comments


def find_sum_indices(numbers:list = [int], target:int=0) -> tuple[int, int]:
    #TODO: add docstrings

    for indice, number in enumerate(numbers):
        complement = target - number
        if complement in numbers[indice + 1:]:
            return indice, numbers[indice + 1:].index(complement) + indice + 1
    return (None, None)

def find_sum_indices_opt(numbers:list[int], target:int=0) -> tuple[int, int]:
    #TODO: Add comment: tihs functionis supposed to be o(n) by iterating only once

    complements = {}
    for indice, number in enumerate(numbers):
        complement = target - number
        if complement in complements:
            return complements[complement], indice
        complements[number] = indice
    return None, None


# %%

target = 11
test_case = [3,3,4,4,7,3,6]
            #0,1,2,3,4,5,6 
indices = find_sum_indices_opt(
    numbers=test_case,
    target=target
)
print(f"indices: {indices}")

