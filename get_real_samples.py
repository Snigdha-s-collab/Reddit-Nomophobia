"""
Extract 5 sample posts per topic and let you choose the best 2
"""

import pandas as pd
import json

def main():
    # Load topics and assignments
    topics_df = pd.read_csv("final_clean_results/topics_clean.csv")
    assignments_df = pd.read_csv("final_clean_results/assignments_clean.csv")
    
    # Load original data to get full text if needed
    DATA_FILES = [
        "deeply_cleaned_data/nosurf_cleaned_deep_cleaned.json",
        "deeply_cleaned_data/digitalminimalism_cleaned_deep_cleaned.json",
        "deeply_cleaned_data/dumbphones_cleaned_deep_cleaned.json",
        "deeply_cleaned_data/StopGaming_cleaned_deep_cleaned.json",
        "deeply_cleaned_data/productivity_cleaned_deep_cleaned.json",
        "deeply_cleaned_data/getdisciplined_cleaned_deep_cleaned.json",
        "deeply_cleaned_data/selfimprovement_cleaned_deep_cleaned.json"
    ]
    
    print("=" * 70)
    print("INTERACTIVE SAMPLE POST SELECTOR")
    print("=" * 70)
    
    selected_samples = {}
    
    for _, topic_row in topics_df.iterrows():
        topic_num = topic_row['Topic_Number']
        topic_id = topic_row['Topic_ID']
        keywords = topic_row['Keywords']
        doc_count = topic_row['Doc_Count']
        percentage = topic_row['Percentage']
        
        print(f"\n{'='*70}")
        print(f"TOPIC {topic_num}")
        print(f"Keywords: {keywords}")
        print(f"Documents: {doc_count} ({percentage})")
        print(f"{'='*70}")
        
        # Get posts in this topic
        topic_posts = assignments_df[assignments_df['topic_id'] == topic_id]
        
        # Get 5 random samples
        num_samples = min(5, len(topic_posts))
        sample_posts = topic_posts.sample(num_samples)
        
        print(f"\n📄 5 SAMPLE POSTS:")
        for i, (_, row) in enumerate(sample_posts.iterrows(), 1):
            print(f"\n{i}. {row['title']}")
            print(f"   Subreddit: r/{row['subreddit']}")
        
        # Let user choose
        print("\n" + "-"*70)
        choice = input(f"Which 2 posts best represent this topic? (e.g., '1,3' or '2,5'): ").strip()
        
        try:
            indices = [int(x.strip()) for x in choice.split(',')]
            
            if len(indices) != 2:
                print("⚠️ Please select exactly 2 posts. Using first 2 by default.")
                indices = [1, 2]
            
            # Get selected posts
            selected_titles = []
            for idx in indices:
                if 1 <= idx <= num_samples:
                    selected_title = sample_posts.iloc[idx-1]['title']
                    selected_titles.append(selected_title)
                else:
                    print(f"⚠️ Invalid choice {idx}. Skipping.")
            
            # If we don't have 2, fill with first available
            while len(selected_titles) < 2 and len(sample_posts) > len(selected_titles):
                selected_titles.append(sample_posts.iloc[len(selected_titles)]['title'])
            
            selected_samples[topic_num] = {
                'keywords': keywords,
                'doc_count': doc_count,
                'percentage': percentage,
                'sample_1': selected_titles[0] if len(selected_titles) > 0 else "N/A",
                'sample_2': selected_titles[1] if len(selected_titles) > 1 else "N/A"
            }
            
            print(f"✅ Selected: {selected_titles}")
            
        except Exception as e:
            print(f"❌ Error: {e}. Using first 2 posts by default.")
            selected_samples[topic_num] = {
                'keywords': keywords,
                'doc_count': doc_count,
                'percentage': percentage,
                'sample_1': sample_posts.iloc[0]['title'] if len(sample_posts) > 0 else "N/A",
                'sample_2': sample_posts.iloc[1]['title'] if len(sample_posts) > 1 else "N/A"
            }
    
    # Generate formatted output for report
    print("\n" + "=" * 70)
    print("FORMATTED OUTPUT FOR YOUR REPORT")
    print("=" * 70)
    
    output_file = "final_clean_results/selected_samples_for_report.txt"
    
    with open(output_file, 'w', encoding='utf-8') as f:
        for topic_num, data in selected_samples.items():
            output = f"""
{'='*70}
**Topic {topic_num}: [GIVE THIS A MEANINGFUL NAME]**
**Keywords:** {data['keywords']}
**Posts:** {data['doc_count']} ({data['percentage']})

**Sample Posts:**
1. "{data['sample_1']}"
2. "{data['sample_2']}"

[Write 1-2 lines explaining what this topic is about based on the samples above]

{'='*70}
"""
            print(output)
            f.write(output)
    
    print(f"\n✅ Output saved to: {output_file}")
    print("\n📝 Next steps:")
    print("   1. Open the file and replace [GIVE THIS A MEANINGFUL NAME]")
    print("   2. Write 1-2 line descriptions")
    print("   3. Copy to your report!")

if __name__ == '__main__':
    main()