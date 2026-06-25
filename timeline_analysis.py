import json
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

files = [
    "cleaned_data/nosurf_cleaned.json",
    "cleaned_data/digitalminimalism_cleaned.json",
    "cleaned_data/dumbphones_cleaned.json",
    "cleaned_data/StopGaming_cleaned.json",
    "cleaned_data/productivity_cleaned.json",
    "cleaned_data/getdisciplined_cleaned.json",
    "cleaned_data/selfimprovement_cleaned.json"
]

all_posts = []

for file in files:
    try:
        with open(file, "r", encoding="utf-8") as f:
            data = json.load(f)

        for post in data:
            if "created_date" in post:
                all_posts.append({
                    "subreddit": post["subreddit"],
                    "date": post["created_date"]
                })

    except Exception as e:
        print(f"Error reading {file}: {e}")

df = pd.DataFrame(all_posts)

df["date"] = pd.to_datetime(df["date"])
df["year"] = df["date"].dt.year
df["month"] = df["date"].dt.to_period("M")

print("\n===== TIMELINE ANALYSIS =====")
print(f"Total Posts: {len(df)}")
print(f"Earliest Post: {df['date'].min()}")
print(f"Latest Post: {df['date'].max()}")

print("\nPosts per Year:")
print(df["year"].value_counts().sort_index())

print("\nPosts per Month:")
print(df["month"].value_counts().sort_index())

# Plot monthly distribution
monthly_counts = df["month"].value_counts().sort_index()

plt.figure(figsize=(12,6))
monthly_counts.plot(kind="line", marker="o")
plt.title("Post Timeline Distribution")
plt.xlabel("Month")
plt.ylabel("Number of Posts")
plt.grid(True)

Path("timeline_results").mkdir(exist_ok=True)

plt.savefig(
    "timeline_results/post_timeline.png",
    bbox_inches="tight"
)

print("\nChart saved:")
print("timeline_results/post_timeline.png")