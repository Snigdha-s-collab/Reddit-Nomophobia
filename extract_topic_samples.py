"""
Extract REAL sample posts from dataset for each topic
"""

import pandas as pd
import json
from pathlib import Path

def main():
    print("=" * 70)
    print("EXTRACTING REAL SAMPLE POSTS FROM DATASET")
    print("=" * 70)
    
    # Load document assignments
    assignments_path = Path("final_topic_results/document_topic_assignments.csv")
    
    if not assignments_path.exists():
        print("❌ Error: Run final_topic_modeling.py first!")
        return
    
    assignments_df = pd.read_csv(assignments_path)
    
    print(f"\n✅ Loaded {len(assignments_df)} document assignments")
    
    # Load original data to get full text
    DATA_FILES = [
        "cleaned_data/nosurf_cleaned.json",
        "cleaned_data/digitalminimalism_cleaned.json",
        "cleaned_data/dumbphones_cleaned.json",
        "cleaned_data/StopGaming_cleaned.json",
        "cleaned_data/productivity_cleaned.json",
        "cleaned_data/getdisciplined_cleaned.json",
        "cleaned_data/selfimprovement_cleaned.json"
    ]
    
    all_posts = []
    
    for file_path in DATA_FILES:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        for item in data:
            if len(item.get('combined_text', '')) >= 50:
                all_posts.append(item)
    
    print(f"✅ Loaded {len(all_posts)} original posts")
    
    # Get unique topics (excluding -1 outliers)
    topics = sorted(assignments_df[assignments_df['topic_id'] != -1]['topic_id'].unique())
    
    print(f"\n📊 Found {len(topics)} topics (excluding outliers)")
    
    # Extract samples for each topic
    print("\n" + "=" * 70)
    print("REAL SAMPLE POSTS FOR EACH TOPIC")
    print("=" * 70)
    
    for topic_num, topic_id in enumerate(topics, start=1):
        print(f"\n{'='*70}")
        print(f"TOPIC {topic_num} (ID: {topic_id})")
        print(f"{'='*70}")
        
        # Get documents in this topic
        topic_docs = assignments_df[assignments_df['topic_id'] == topic_id]
        
        print(f"Total documents: {len(topic_docs)}")
        
        # Get 3 sample post titles
        sample_titles = topic_docs['title'].head(3).tolist()
        
        print(f"\nSample Post Titles:")
        for i, title in enumerate(sample_titles, 1):
            # Truncate if too long
            display_title = title if len(title) <= 100 else title[:97] + "..."
            print(f"{i}. {display_title}")
        
        # Also show first few words of combined text for verification
        print(f"\nFirst post preview:")
        first_idx = topic_docs.iloc[0]['document_index']
        first_text = all_posts[first_idx]['combined_text'][:200]
        print(f"   {first_text}...")
    
    # Save to file for easy copy-paste to report
    print("\n" + "=" * 70)
    print("SAVING SAMPLES TO FILE")
    print("=" * 70)
    
    with open("final_topic_results/real_sample_posts.txt", 'w', encoding='utf-8') as f:
        for topic_num, topic_id in enumerate(topics, start=1):
            topic_docs = assignments_df[assignments_df['topic_id'] == topic_id]
            
            f.write(f"\n{'='*70}\n")
            f.write(f"TOPIC {topic_num}\n")
            f.write(f"{'='*70}\n")
            f.write(f"Documents: {len(topic_docs)}\n\n")
            
            sample_titles = topic_docs['title'].head(3).tolist()
            
            f.write("Sample Posts:\n")
            for i, title in enumerate(sample_titles, 1):
                f.write(f"{i}. {title}\n")
            
            f.write("\n")
    
    print("✅ Sample posts saved to: final_topic_results/real_sample_posts.txt")
    print("\n✅ DONE! Use these REAL posts in your report!")

if __name__ == '__main__':
    main()