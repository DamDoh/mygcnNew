#!/usr/bin/env python3

with open('jobs/search_indexer.py', 'r') as f:
    lines = f.readlines()

# Find each 'ngrams = self._generate_ngrams' line that's followed by 
# a blank line and then 'return {' without a phonetic line in between
i = 0
while i < len(lines):
    if 'ngrams = self._generate_ngrams(searchable_text)' in lines[i]:
        # Check if next non-blank line is 'return {'
        j = i + 1
        while j < len(lines) and lines[j].strip() == '':
            j += 1
        if j < len(lines) and lines[j].strip().startswith('return {') and 'phonetic' not in lines[i+1]:
            # Add phonetic line before the blank line(s)
            indent = ' ' * (len(lines[i]) - len(lines[i].lstrip()))
            lines.insert(i+1, f'{indent}phonetic = FuzzyMatcher.generate_phonetic(" ".join(searchable_text))\n')
            i = j + 1
            continue
    i += 1

with open('jobs/search_indexer.py', 'w') as f:
    f.writelines(lines)

print("Fixed phonetic lines")
