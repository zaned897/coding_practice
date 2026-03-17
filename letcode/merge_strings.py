# %%
"""Given tow strings merge alternating the letters"""
import unittest

def merge_words(word_a: str, word_b: str) -> str:
    """
    :type word_a: str
    :type word_b: str
    :rtype: str
    """
    merged_word = []
    len_a = len(word_a)
    len_b = len(word_b)
    max_len = max(len_a, len_b)

    for i in range(max_len):
        if i < len_a:
            merged_word.append(word_a[i])
        if i < len_b:
            merged_word.append(word_b[i])
    return "".join(merged_word)

class Solution:
    def mergeAlternately(self, word1: str, word2: str) -> str:
        """
        :type word1: str
        :type word2: str
        :rtype: str
        """
        return merge_words(word1, word2)


# Test cases for the merge_words function
case_1 = merge_words('abc', 'pqr')
print(f"Case 1: {case_1}")

case_2 = merge_words('ab', 'pqrs')
print(f"Case 2: {case_2}")

case_3 = merge_words('abcd', 'pq')
print(f"Case 3: {case_3}")

class TestMergeAlternately(unittest.TestCase):
    def test_case_1(self):
        self.assertEqual(merge_words('abc', 'pqr'), 'apbqcr')

    def test_case_2(self):
        self.assertEqual(merge_words('ab', 'pqrs'), 'apbqrs')

    def test_case_3(self):
        self.assertEqual(merge_words('abcd', 'pq'), 'apbqcd')

    def test_empty_strings(self):
        self.assertEqual(merge_words('', ''), '')

    def test_one_empty_string_a(self):
        self.assertEqual(merge_words('', 'abc'), 'abc')

    def test_one_empty_string_b(self):
        self.assertEqual(merge_words('abc', ''), 'abc')

    def test_single_char_strings(self):
        self.assertEqual(merge_words('a', 'b'), 'ab')

#%%
word1 = 'ab'
word2 = 'pqrs'

word1[len(word2):]
word2[len(word1):]