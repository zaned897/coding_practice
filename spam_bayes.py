"""Spam detector in mails based on the venky dataset and the naive bayes"""

#%% load dataset
from kagglehub import  dataset_download
from pathlib import Path
from os import  listdir
from pandas import read_csv


dataset_name = 'venky73/spam-mails-dataset'
dataset_root_path = dataset_download(dataset_name)
dataset_path = Path(dataset_root_path)  / listdir(dataset_root_path)[0]

dataset = read_csv(dataset_path)

dataset.head()
mails = dataset['text']
labels = dataset['label']

#%% create train  / test data
from sklearn.model_selection import train_test_split

train_mails, test_mails, train_labels, test_labels = train_test_split(
    mails,
    labels,
    stratify=labels,
    train_size=0.8,
    random_state=42
)

#%% get prior probabilities
from collections import Counter
from re import sub as re_sub
from math import log as math_log
from typing import List

spam_prior = (train_labels == 'spam').astype(int).mean()
ham_prior = (train_labels == 'ham').astype(int).mean()


if not (spam_prior + ham_prior == 1):
    print("There is an error on the prior probabilities")

def tokenizer(text: str) -> List:
    text = text.lower()
    text = re_sub(r'[^a-zA-Z0-9]', ' ', text)
    return [token for token in text.split() if token]

#%% Extract the spam / ham data

spam_mails = train_mails[train_labels=='spam']
ham_mails = train_mails[train_labels=='ham']

spam_words = [tokens for mail in spam_mails for tokens in tokenizer(mail)]
ham_words = [tokens for mail in ham_mails for tokens in tokenizer(mail)]

spam_histogram = Counter(spam_words)
ham_histogram = Counter(ham_words)

vocabulary = set(spam_histogram) | set(ham_histogram)
V = len(vocabulary)

#%%
def bayes_estimation(histogram, word, total_words):
    return (histogram[word] + 1) / (total_words + V)


def mail_prediction(mail: str):
    spam_score = math_log(spam_prior)
    ham_score = math_log(ham_prior)

    for word in tokenizer(mail):
        spam_score += math_log(bayes_estimation(spam_histogram, word, len(spam_words)))
        ham_score += math_log(bayes_estimation(ham_histogram, word, len(ham_words)))
    
    return 1 if spam_score > ham_score else 0 



#%%
predictions = [mail_prediction(mail) for mail in test_mails]
target = (test_labels == 'spam').astype(int)
accuracy = (predictions == target).astype(int).mean()

print(f"Model Accuracy: {accuracy}")
#%%