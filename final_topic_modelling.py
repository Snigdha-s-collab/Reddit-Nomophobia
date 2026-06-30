"""
Final Topic Modeling on DEEPLY CLEANED Data
"""

import pandas as pd
import numpy as np
from bertopic import BERTopic
from sentence_transformers import SentenceTransformer
from sklearn.feature_extraction.text import CountVectorizer
import matplotlib.pyplot as plt
import seaborn as sns
import json
from pathlib import Path
from collections import Counter
import warnings
warnings.filterwarnings('ignore')

from enhanced_stopwords import ALL_STOPWORDS_LIST

def main():
    print("=" * 70)
    print("FINAL TOPIC MODELING - DEEPLY CLEANED DATA")
    print("=" * 70)
    
    # ========================================================================
    # CONFIGURATION
    # ========================================================================
    
    DATA_FILES = [
        "deeply_cleaned_data/nosurf_cleaned_deep_cleaned.json",
        "deeply_cleaned_data/digitalminimalism_cleaned_deep_cleaned.json",
        "deeply_cleaned_data/dumbphones_cleaned_deep_cleaned.json",
        "deeply_cleaned_data/StopGaming_cleaned_deep_cleaned.json",
        "deeply_cleaned_data/productivity_cleaned_deep_cleaned.json",
        "deeply_cleaned_data/getdisciplined_cleaned_deep_cleaned.json",
        "deeply_cleaned_data/selfimprovement_cleaned_deep_cleaned.json"
    ]
    
    OUTPUT_DIR = Path("final_clean_results")
    OUTPUT_DIR.mkdir(exist_ok=True)
    
    # ========================================================================
    # LOAD DATA
    # ========================================================================
    
    print("\n📂 Loading deeply cleaned data...")
    
    all_texts = []
    all_metadata = []
    
    for file_path in DATA_FILES:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            subreddit_name = Path(file_path).stem.replace('_cleaned_deep_cleaned', '')
            
            for item in data:
                combined_text = item.get('combined_text', '')
                
                if len(combined_text) >= 50:
                    all_texts.append(combined_text)
                    all_metadata.append({
                        'subreddit': subreddit_name,
                        'post_id': item.get('post_id', ''),
                        'title': item.get('title_original', ''),
                        'created_date': item.get('created_date', ''),
                        'full_item': item
                    })
            
            count = len([d for d in all_metadata if d['subreddit'] == subreddit_name])
            print(f"   ✅ {subreddit_name}: {count} posts")
            
        except Exception as e:
            print(f"   ❌ Error loading {file_path}: {e}")
    
    print(f"\n✅ Total documents loaded: {len(all_texts)}")
    
    # ========================================================================
    # COMPUTE EMBEDDINGS
    # ========================================================================
    
    print("\n🔄 Computing embeddings...")
    embedding_model = SentenceTransformer("all-MiniLM-L6-v2")
    embeddings = embedding_model.encode(all_texts, show_progress_bar=True)
    print(f"✅ Embeddings computed: {embeddings.shape}")
    
    np.save(OUTPUT_DIR / "embeddings_clean.npy", embeddings)
    
    # ========================================================================
    # RUN BERTOPIC WITH 14 TOPICS
    # ========================================================================
    
    print("\n" + "=" * 70)
    print("RUNNING BERTOPIC MODEL (14 TOPICS)")
    print("=" * 70)
    
    vectorizer = CountVectorizer(
        max_df=0.95,
        min_df=2,
        stop_words=ALL_STOPWORDS_LIST,
        ngram_range=(1, 2)
    )
    
    topic_model = BERTopic(
        embedding_model=embedding_model,
        vectorizer_model=vectorizer,
        nr_topics=14,
        top_n_words=10,
        language='english',
        calculate_probabilities=False,
        verbose=True
    )
    
    print("\n🔄 Fitting model...")
    topics, _ = topic_model.fit_transform(all_texts, embeddings)
    
    print(f"\n✅ Model fitted!")
    print(f"📊 Topics created: {len(set(topics))}")
    print(f"📊 Topic range: {min(topics)} to {max(topics)}")
    
    # ========================================================================
    # ANALYZE TOPICS
    # ========================================================================
    
    topic_counts = Counter(topics)
    total_docs = len(topics)
    docs_in_topics = total_docs - topic_counts.get(-1, 0)
    
    print(f"\n📊 Document distribution:")
    print(f"   Total documents: {total_docs}")
    print(f"   Documents in topics: {docs_in_topics}")
    print(f"   Outliers: {topic_counts.get(-1, 0)} ({(topic_counts.get(-1, 0)/total_docs*100):.1f}%)")
    
    # ========================================================================
    # CREATE TOPIC DETAILS TABLE
    # ========================================================================
    
    print("\n🔄 Creating topic details...")
    
    topic_details = []
    valid_topics = sorted([t for t in set(topics) if t != -1])
    
    for topic_num, topic_id in enumerate(valid_topics, start=1):
        topic_words = topic_model.get_topic(topic_id)
        keywords = [word for word, score in topic_words[:10]]
        keyword_str = ", ".join(keywords)
        
        doc_count = topic_counts[topic_id]
        doc_percentage = (doc_count / docs_in_topics) * 100
        
        # Get sample posts
        topic_doc_indices = [i for i, t in enumerate(topics) if t == topic_id]
        sample_indices = topic_doc_indices[:2]
        samples = []
        
        for idx in sample_indices:
            title = all_metadata[idx]['title']
            if len(title) > 100:
                title = title[:97] + "..."
            samples.append(title)
        
        topic_details.append({
            'Topic_Number': topic_num,
            'Topic_ID': topic_id,
            'Keywords': keyword_str,
            'Doc_Count': doc_count,
            'Percentage': f"{doc_percentage:.2f}%",
            'Sample_1': samples[0] if len(samples) > 0 else "",
            'Sample_2': samples[1] if len(samples) > 1 else ""
        })
    
    topic_df = pd.DataFrame(topic_details)
    topic_df.to_csv(OUTPUT_DIR / "topics_clean.csv", index=False)
    
    print("\n" + "=" * 70)
    print("TOPIC SUMMARY (CLEANED DATA)")
    print("=" * 70)
    print(topic_df[['Topic_Number', 'Keywords', 'Doc_Count', 'Percentage']].to_string(index=False))
    
    # ========================================================================
    # CREATE BAR CHART
    # ========================================================================
    
    print("\n📊 Creating bar chart...")
    
    fig, ax = plt.subplots(figsize=(14, 8))
    
    colors = sns.color_palette("husl", len(topic_df))
    bars = ax.barh(topic_df['Topic_Number'].astype(str), topic_df['Doc_Count'], color=colors)
    
    ax.set_xlabel('Number of Documents', fontweight='bold', fontsize=14)
    ax.set_ylabel('Topic Number', fontweight='bold', fontsize=14)
    ax.set_title('Document Distribution Across Topics (Cleaned Data)', fontweight='bold', fontsize=16, pad=20)
    
    for bar, count, pct in zip(bars, topic_df['Doc_Count'], topic_df['Percentage']):
        width = bar.get_width()
        ax.text(width + 5, bar.get_y() + bar.get_height()/2, 
                f'{count} ({pct})',
                va='center', fontweight='bold', fontsize=10)
    
    ax.set_yticks(range(len(topic_df)))
    ax.set_yticklabels([f"Topic {num}" for num in topic_df['Topic_Number']])
    ax.grid(axis='x', alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / 'topics_barchart_clean.png', dpi=300, bbox_inches='tight')
    print(f"✅ Bar chart saved")
    plt.close()
    
    # ========================================================================
    # SAVE EVERYTHING
    # ========================================================================
    
    topic_model.save(str(OUTPUT_DIR / "bertopic_model_clean"))
    
    assignments_df = pd.DataFrame({
        'document_index': range(len(topics)),
        'topic_id': topics,
        'subreddit': [meta['subreddit'] for meta in all_metadata],
        'title': [meta['title'] for meta in all_metadata]
    })
    
    assignments_df.to_csv(OUTPUT_DIR / "assignments_clean.csv", index=False)
    
    print("\n" + "=" * 70)
    print("✅ TOPIC MODELING ON CLEAN DATA COMPLETE!")
    print("=" * 70)
    
    print(f"\n📊 FILES CREATED:")
    print(f"   1. topics_clean.csv")
    print(f"   2. topics_barchart_clean.png")
    print(f"   3. assignments_clean.csv")
    print(f"   4. bertopic_model_clean/")
    
    print(f"\n📈 RESULTS:")
    print(f"   - {len(valid_topics)} topics identified")
    print(f"   - {docs_in_topics} documents assigned")
    print(f"   - {topic_counts.get(-1, 0)} outliers ({(topic_counts.get(-1, 0)/total_docs*100):.1f}%)")

if __name__ == '__main__':
    main()
    