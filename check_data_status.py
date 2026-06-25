import json
import os

# Check if files exist and count posts
files = {
    "nosurf": {"file": "data/nosurf_data.json", "target": 800},
    "digitalminimalism": {"file": "data/digitalminimalism_data.json", "target": 600},
    "dumbphones": {"file": "data/dumbphones_data.json", "target": 600}
}

print("=" * 70)
print("COLLECTION STATUS CHECK")
print("=" * 70)

total_collected = 0
total_target = 0
all_complete = True

for subreddit, info in files.items():
    filepath = info['file']
    target = info['target']
    total_target += target
    
    if os.path.exists(filepath):
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            collected = len(data)
            total_collected += collected
            comments = sum(len(p.get('comments', [])) for p in data)
            
            # Check completion status
            if collected >= target:
                status = "✅ COMPLETE"
            elif collected > 0:
                status = f"⚠️  INCOMPLETE ({collected}/{target})"
                all_complete = False
            else:
                status = "❌ EMPTY"
                all_complete = False
            
            print(f"\nr/{subreddit}:")
            print(f"   Status: {status}")
            print(f"   Posts collected: {collected}/{target}")
            print(f"   Comments: {comments}")
            print(f"   Progress: {(collected/target)*100:.1f}%")
            
            # Show date range
            if data:
                dates = [p.get('created_date', '') for p in data if p.get('created_date')]
                if dates:
                    print(f"   Date range: {min(dates)} to {max(dates)}")
        
        except Exception as e:
            print(f"\n❌ r/{subreddit}: Error reading file - {e}")
            all_complete = False
    
    else:
        print(f"\n❌ r/{subreddit}: FILE NOT FOUND")
        all_complete = False

print("\n" + "=" * 70)
print("SUMMARY")
print("=" * 70)
print(f"Total collected: {total_collected}/{total_target} posts")
print(f"Overall progress: {(total_collected/total_target)*100:.1f}%")

if all_complete:
    print("\n🎉 ALL DATA COLLECTED! You're ready for analysis!")
else:
    print("\n⚠️  Collection incomplete. You need to resume collection.")
    print("\nTo resume:")
    print("1. Just run the script again: python collect_reddit_data.py")
    print("2. It will automatically continue from where it stopped!")

print("=" * 70)