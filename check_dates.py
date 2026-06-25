import json

with open("cleaned_data/nosurf_cleaned.json", "r", encoding="utf-8") as f:
    data = json.load(f)

print("Number of records:", len(data))

print("\nKeys in first record:")
print(data[0].keys())

print("\nFirst record:")
print(data[0])