"""Check if brackets are balanced in a sentence"""
# %% Main function 

def check_balance(sentence:str)-> bool:
    brackets = {']':'[','}':'{',')':'('}
    balance = []

    for char in sentence:
        if char in brackets.values():
            balance.append(char)
        if char in brackets.keys():
            if not balance or balance[-1] != brackets[char]:
                return False
            else:
                balance.pop()
    if balance:
        return False
    else:
        return True


# %%  Test Cases 
test_cases = [
    ("()", True),
    ("()[]{}", True),
    ("(]", False),
    ("([)]", False),
    ("{[]}", True),
    ("((()))", True),
    ("((())", False),
    ("{[()]}", True),
    ("{[(])}", False),
    ("", True)
]

success = []
for test in test_cases:
    input = test[0]
    output = test[1]
    result = check_balance(input) 
    if result == output:
        print(f"Input: {input} - Success")
    else:
        print(f"Input: {input} - Fail")

 