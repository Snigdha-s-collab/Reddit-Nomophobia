"""
Optimal Topic Number Selection for Nomophobia Research
FIXED VERSION - Works perfectly on Windows
Uses alternative coherence calculation without multiprocessing issues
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
import time
from collections import defaultdict
import warnings
warnings.filterwarnings('ignore')

# Import our enhanced stopwords
from enhanced_stopwords import ALL_STOPWORDS_LIST

def calculate_npmi_coherence(topic_model, texts, top_n=10):
    """
    Calculate NPMI coherence without multiprocessing
    NPMI = Normalized Pointwise Mutual Information
    Works perfectly on Windows
    """
    try:
        topics = topic_model.get_topics()
        
        # Remove outlier topic
        if -1 in topics:
            del topics[-1]
        
        if len(topics) == 0:
            return 0.0
        
        # Get top words for each topic
        topic_words = []
        for topic_id in sorted(topics.keys()):
            words = [word for word, _ in topic_model.get_topic(topic_id)[:top_n]]
            topic_words.append(words)
        
        # Build word co-occurrence matrix from texts
        word_doc_freq = defaultdict(int)
        word_pair_doc_freq = defaultdict(int)
        total_docs = len(texts)
        
        # Count document frequencies
        for text in texts:
            text_lower = text.lower()
            words_in_doc = set()
            
            # Check which topic words appear in this document
            for topic in topic_words:
                for word in topic:
                    if word in text_lower:
                        words_in_doc.add(word)
            
            # Update word frequencies
            for word in words_in_doc:
                word_doc_freq[word] += 1
            
            # Update word pair frequencies
            words_list = list(words_in_doc)
            for i in range(len(words_list)):
                for j in range(i + 1, len(words_list)):
                    pair = tuple(sorted([words_list[i], words_list[j]]))
                    word_pair_doc_freq[pair] += 1
        
        # Calculate NPMI for each topic
        topic_coherences = []
        
        for topic in topic_words:
            pair_scores = []
            
            for i in range(len(topic)):
                for j in range(i + 1, len(topic)):
                    word1, word2 = topic[i], topic[j]
                    
                    # Get frequencies
                    freq_w1 = word_doc_freq.get(word1, 0)
                    freq_w2 = word_doc_freq.get(word2, 0)
                    freq_pair = word_pair_doc_freq.get(tuple(sorted([word1, word2])), 0)
                    
                    # Avoid division by zero
                    if freq_w1 > 0 and freq_w2 > 0 and freq_pair > 0:
                        # Calculate PMI
                        p_w1 = freq_w1 / total_docs
                        p_w2 = freq_w2 / total_docs
                        p_pair = freq_pair / total_docs
                        
                        pmi = np.log((p_pair + 1e-10) / (p_w1 * p_w2 + 1e-10))
                        
                        # Normalize by joint probability (NPMI)
                        npmi = pmi / (-np.log(p_pair + 1e-10))
                        pair_scores.append(npmi)
            
            if len(pair_scores) > 0:
                topic_coherences.append(np.mean(pair_scores))
        
        # Return average coherence across all topics
        if len(topic_coherences) > 0:
            return np.mean(topic_coherences)
        else:
            return 0.0
            
    except Exception as e:
        print(f"⚠️ Coherence calculation error: {e}")
        return 0.0

def calculate_diversity(topic_model):
    """Calculate topic diversity (percentage of unique words across topics)"""
    try:
        topics = topic_model.get_topics()
        
        # Remove outlier topic
        if -1 in topics:
            del topics[-1]
        
        if len(topics) == 0:
            return 0.0
        
        # Get all words
        unique_words = set()
        total_words = 0
        
        for topic_id in topics:
            words = [word for word, _ in topic_model.get_topic(topic_id)[:10]]
            unique_words.update(words)
            total_words += len(words)
        
        diversity = len(unique_words) / total_words if total_words > 0 else 0
        return diversity
        
    except Exception as e:
        print(f"⚠️ Diversity calculation error: {e}")
        return 0.0

def main():
    print("=" * 70)
    print("OPTIMAL TOPIC NUMBER SELECTION - FIXED VERSION")
    print("=" * 70)
    
    # ========================================================================
    # CONFIGURATION
    # ========================================================================
    
    DATA_FILES = [
        "cleaned_data/nosurf_cleaned.json",
        "cleaned_data/digitalminimalism_cleaned.json",
        "cleaned_data/dumbphones_cleaned.json",
        "cleaned_data/StopGaming_cleaned.json",
        "cleaned_data/productivity_cleaned.json",
        "cleaned_data/getdisciplined_cleaned.json",
        "cleaned_data/selfimprovement_cleaned.json"
    ]
    
    TOPIC_NUMBERS = [8, 10, 12, 14, 16, 18, 20]
    
    OUTPUT_DIR = Path("topic_selection_results")
    OUTPUT_DIR.mkdir(exist_ok=True)
    
    # ========================================================================
    # LOAD DATA
    # ========================================================================
    
    print("\n📂 Loading data from 7 subreddit files...")
    
    all_texts = []
    all_metadata = []
    
    for file_path in DATA_FILES:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            subreddit_name = Path(file_path).stem.replace('_cleaned', '')
            
            for item in data:
                combined_text = item.get('combined_text', '')
                
                if len(combined_text) >= 50:
                    all_texts.append(combined_text)
                    all_metadata.append({
                        'subreddit': subreddit_name,
                        'original_item': item
                    })
            
            count = len([d for d in all_metadata if d['subreddit'] == subreddit_name])
            print(f"   ✅ {subreddit_name}: {count} posts")
            
        except Exception as e:
            print(f"   ❌ Error loading {file_path}: {e}")
    
    print(f"\n✅ Total documents loaded: {len(all_texts)}")
    
    if len(all_texts) == 0:
        print("❌ ERROR: No texts loaded!")
        return
    
    # ========================================================================
    # PRE-COMPUTE EMBEDDINGS
    # ========================================================================
    
    print("\n🔄 Computing embeddings (one-time process)...")
    embedding_model = SentenceTransformer("all-MiniLM-L6-v2")
    embeddings = embedding_model.encode(all_texts, show_progress_bar=True)
    print(f"✅ Embeddings computed: {embeddings.shape}")
    
    np.save(OUTPUT_DIR / "embeddings.npy", embeddings)
    print(f"✅ Embeddings saved")
    
    # ========================================================================
    # TEST MULTIPLE TOPIC NUMBERS
    # ========================================================================
    
    results = []
    
    print("\n" + "=" * 70)
    print("TESTING DIFFERENT TOPIC NUMBERS")
    print("=" * 70)
    
    for num_topics in TOPIC_NUMBERS:
        print(f"\n{'='*70}")
        print(f"🔄 Testing {num_topics} topics...")
        print(f"{'='*70}")
        
        start_time = time.time()
        
        try:
            # Create vectorizer
            vectorizer = CountVectorizer(
                max_df=0.95,
                min_df=2,
                stop_words=ALL_STOPWORDS_LIST,
                ngram_range=(1, 2)
            )
            
            # Create BERTopic model
            topic_model = BERTopic(
                embedding_model=embedding_model,
                vectorizer_model=vectorizer,
                nr_topics=num_topics,
                top_n_words=10,
                language='english',
                calculate_probabilities=False,
                verbose=False
            )
            
            # Fit model
            topics, _ = topic_model.fit_transform(all_texts, embeddings)
            
            # Calculate metrics
            print("   📊 Calculating NPMI coherence...")
            coherence = calculate_npmi_coherence(topic_model, all_texts, top_n=10)
            
            print("   📊 Calculating diversity...")
            diversity = calculate_diversity(topic_model)
            
            actual_topics = len(set(topics)) - (1 if -1 in topics else 0)
            elapsed = time.time() - start_time
            
            results.append({
                'num_topics': num_topics,
                'actual_topics': actual_topics,
                'coherence': coherence,
                'diversity': diversity,
                'time_seconds': elapsed
            })
            
            print(f"   ✅ Coherence: {coherence:.4f}")
            print(f"   ✅ Diversity: {diversity:.4f}")
            print(f"   ✅ Actual topics: {actual_topics}")
            print(f"   ⏱️  Time: {elapsed:.1f}s")
            
        except Exception as e:
            print(f"   ❌ Error: {e}")
            import traceback
            traceback.print_exc()
            
            results.append({
                'num_topics': num_topics,
                'actual_topics': 0,
                'coherence': 0,
                'diversity': 0,
                'time_seconds': 0
            })
    
    # ========================================================================
    # SAVE RESULTS
    # ========================================================================
    
    results_df = pd.DataFrame(results)
    results_df.to_csv(OUTPUT_DIR / "topic_optimization_results.csv", index=False)
    print(f"\n✅ Results saved to {OUTPUT_DIR / 'topic_optimization_results.csv'}")
    
    print("\n" + "=" * 70)
    print("RESULTS SUMMARY")
    print("=" * 70)
    print(results_df.to_string(index=False))
    
    # ========================================================================
    # CREATE GRAPHS
    # ========================================================================
    
    print("\n📊 Generating publication-quality graphs...")
    
    sns.set_style("whitegrid")
    plt.rcParams['font.size'] = 12
    plt.rcParams['axes.labelsize'] = 14
    plt.rcParams['axes.titlesize'] = 16
    plt.rcParams['xtick.labelsize'] = 12
    plt.rcParams['ytick.labelsize'] = 12
    
    # ========================================================================
    # GRAPH 1: COHERENCE
    # ========================================================================
    
    fig, ax = plt.subplots(figsize=(10, 6))
    
    ax.plot(results_df['num_topics'], results_df['coherence'], 
            marker='o', linewidth=2.5, markersize=10, color='#2E86AB')
    
    ax.set_xlabel('Number of Topics', fontweight='bold')
    ax.set_ylabel('Coherence Score (NPMI)', fontweight='bold')
    ax.set_title('Topic Coherence vs Number of Topics', fontweight='bold', pad=20)
    ax.grid(True, alpha=0.3)
    ax.set_xticks(TOPIC_NUMBERS)
    
    for i, row in results_df.iterrows():
        ax.annotate(f'{row["coherence"]:.3f}', 
                    xy=(row['num_topics'], row['coherence']),
                    xytext=(0, 10), textcoords='offset points',
                    ha='center', fontsize=10, fontweight='bold')
    
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / 'coherence_vs_topics.png', dpi=300, bbox_inches='tight')
    print(f"✅ Graph 1 saved: coherence_vs_topics.png")
    plt.close()
    
    # ========================================================================
    # GRAPH 2: DIVERSITY
    # ========================================================================
    
    fig, ax = plt.subplots(figsize=(10, 6))
    
    ax.plot(results_df['num_topics'], results_df['diversity'], 
            marker='s', linewidth=2.5, markersize=10, color='#A23B72')
    
    ax.set_xlabel('Number of Topics', fontweight='bold')
    ax.set_ylabel('Topic Diversity Score', fontweight='bold')
    ax.set_title('Topic Diversity vs Number of Topics', fontweight='bold', pad=20)
    ax.grid(True, alpha=0.3)
    ax.set_xticks(TOPIC_NUMBERS)
    
    for i, row in results_df.iterrows():
        ax.annotate(f'{row["diversity"]:.3f}', 
                    xy=(row['num_topics'], row['diversity']),
                    xytext=(0, 10), textcoords='offset points',
                    ha='center', fontsize=10, fontweight='bold')
    
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / 'diversity_vs_topics.png', dpi=300, bbox_inches='tight')
    print(f"✅ Graph 2 saved: diversity_vs_topics.png")
    plt.close()
    
    # ========================================================================
    # COMBINED GRAPH
    # ========================================================================
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))
    
    # Coherence
    ax1.plot(results_df['num_topics'], results_df['coherence'], 
             marker='o', linewidth=2.5, markersize=10, color='#2E86AB')
    ax1.set_xlabel('Number of Topics', fontweight='bold')
    ax1.set_ylabel('Coherence Score (NPMI)', fontweight='bold')
    ax1.set_title('(a) Topic Coherence', fontweight='bold', pad=15)
    ax1.grid(True, alpha=0.3)
    ax1.set_xticks(TOPIC_NUMBERS)
    
    # Diversity
    ax2.plot(results_df['num_topics'], results_df['diversity'], 
             marker='s', linewidth=2.5, markersize=10, color='#A23B72')
    ax2.set_xlabel('Number of Topics', fontweight='bold')
    ax2.set_ylabel('Topic Diversity Score', fontweight='bold')
    ax2.set_title('(b) Topic Diversity', fontweight='bold', pad=15)
    ax2.grid(True, alpha=0.3)
    ax2.set_xticks(TOPIC_NUMBERS)
    
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / 'combined_metrics.png', dpi=300, bbox_inches='tight')
    print(f"✅ Combined graph saved: combined_metrics.png")
    plt.close()
    
    # ========================================================================
    # RECOMMENDATION
    # ========================================================================
    
    print("\n" + "=" * 70)
    print("RECOMMENDATION")
    print("=" * 70)
    
    best_coherence_idx = results_df['coherence'].idxmax()
    best_coherence_topics = results_df.loc[best_coherence_idx, 'num_topics']
    best_coherence_score = results_df.loc[best_coherence_idx, 'coherence']
    
    print(f"\n🎯 Highest Coherence: {best_coherence_topics} topics (score: {best_coherence_score:.4f})")
    
    best_diversity_idx = results_df['diversity'].idxmax()
    best_diversity_topics = results_df.loc[best_diversity_idx, 'num_topics']
    best_diversity_score = results_df.loc[best_diversity_idx, 'diversity']
    
    print(f"🎯 Highest Diversity: {best_diversity_topics} topics (score: {best_diversity_score:.4f})")
    
    print("\n📝 Review graphs to select optimal topic number")
    print("   - Look for elbow point in coherence")
    print("   - Balance coherence, diversity, and interpretability")
    
    print("\n" + "=" * 70)
    print("✅ STEPS 2 & 3 COMPLETE!")
    print("=" * 70)
    
    print("\n📊 FILES CREATED FOR YOUR REPORT:")
    print(f"   1. coherence_vs_topics.png")
    print(f"   2. diversity_vs_topics.png")
    print(f"   3. combined_metrics.png")
    print(f"   4. topic_optimization_results.csv")

if __name__ == '__main__':
    main() 