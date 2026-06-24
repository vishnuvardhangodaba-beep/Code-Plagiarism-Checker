from tokenizer import tokenize
from rabin_karp import rabin_karp

file1 = input("Enter first file name: ")
file2 = input("Enter second file name: ")

with open(file1) as f:
    code1 = f.read()

with open(file2) as f:
    code2 = f.read()

tokens1 = tokenize(code1)
tokens2 = tokenize(code2)

score, blocks = rabin_karp(tokens1, tokens2)

print("\nPlagiarism Similarity:", score, "%")
print("\nMatched Blocks:")

for block in blocks:
    print(block)