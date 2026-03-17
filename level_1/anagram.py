"""Determinate if tow strings are anagram"""

# %% anagram function  
def is_valid_string(string: str) -> bool:

    cleaned_string = string.replace(' ', '')
    abc = 'abcdefghijklmnopqrstuvwxyz'
    for c in cleaned_string.lower():
        if not c in abc:
            return False

    return True

def is_anagram(string_a: str='', string_b: str='') -> bool:
    """Check if string a is an anagram of string b.

    Is not case sensitive.
    not accent or other symbols allowed
    """

    # Validation: no case sensitive, only alphanum
    if not is_valid_string(string_a) or not is_valid_string(string_b):
        return False

    lower_a = string_a.lower().replace(' ', '')
    lower_b = string_b.lower().replace(' ', '')
    content_a = [char for char in lower_a]
    content_b = [char for char in lower_b]
    content_a.sort()
    content_b.sort()
    return content_a == content_b

test_cases = [
    ("listen", "silent", True),
    ("anagram", "nagaram", True),
    ("rat", "car", False),
    ("hello", "bello", False),
    ("", "", True),
    ("a", "a", True),
    ("ab", "ba", True),
    ("ab", "abc", False),
    ("ábc", "cáb", False),
    ("Dormitory", "dirtyroom", True)
]

#%%
success = []
for case in test_cases:
    string_a = case[0]
    string_b = case[1]
    ground_truth =  case[2]
    evaluation = is_anagram(string_a, string_b)
    if evaluation == ground_truth:
        print(f"String: {string_a} - Success!")
        success.append((string_a, string_b, ground_truth))
    else:
       print(f"string: {string_a} - Fail")
    
if len(success) == len(test_cases):
    print(f"All tests passes")
else:
    print(f"Not all test passed")