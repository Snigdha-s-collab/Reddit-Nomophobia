"""
Topic Modeling for Nomophobia Research - IMPROVED VERSION
Discovers meaningful themes using BERTopic with proper filtering
"""

import json
import os
from bertopic import BERTopic
from sentence_transformers import SentenceTransformer
from sklearn.feature_extraction.text import CountVectorizer
import pandas as pd
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

# ============================================================================
# CONFIGURATION
# ============================================================================

CONFIG = {
    # Input files
    'cleaned_files': [
        'cleaned_data/nosurf_cleaned.json',
        'cleaned_data/digitalminimalism_cleaned.json',
        'cleaned_data/dumbphones_cleaned.json',
        'cleaned_data/StopGaming_cleaned.json',
        'cleaned_data/productivity_cleaned.json',
        'cleaned_data/getdisciplined_cleaned.json',
        'cleaned_data/selfimprovement_cleaned.json'
    ],
    
    # Output folder
    'output_folder': 'topic_modeling_results',
    
    # Topic modeling settings
    'min_topic_size': 50,           # Minimum 50 texts per topic (filters small topics)
    'nr_topics': 15,                # Fixed number of topics (prevents too many)
    'top_n_words': 10,              # Number of keywords per topic
    'min_text_length': 50,          # Minimum characters in text
    
    # Comprehensive stopwords list
    'custom_stopwords': [
        # Common filler words
        'like', 'just', 'know', 'really', 'think', 'want', 'make', 'get', 
        'go', 'need', 'use', 'feel', 'people', 'thing', 'things', 'lot',
        'way', 'one', 'two', 'three', 'much', 'many', 'good', 'bad',
        
        # Contractions and basic verbs
        'im', 'ive', 'dont', 'cant', 'didnt', 'doesnt', 'isnt', 'youre',
        'thats', 'would', 'could', 'should', 'also', 'even', 'still',
        'said', 'say', 'says', 'tell', 'told', 'ask', 'asked', 'doing',
        
        # Reddit-specific
        'reddit', 'post', 'posted', 'comment', 'comments', 'subreddit', 
        'thread', 'edit', 'deleted', 'removed',
        
        # Pronouns (removes generic references)
        'he', 'she', 'him', 'her', 'his', 'hers', 'you', 'your', 'yours',
        'they', 'their', 'theirs', 'them', 'it', 'its', 'that', 'this',
        'these', 'those', 'we', 'our', 'ours', 'us',
        
        # Articles and prepositions
        'the', 'and', 'for', 'with', 'from', 'about', 'into', 'through',
        'during', 'before', 'after', 'above', 'below', 'between', 'under',
        'again', 'further', 'then', 'once', 'here', 'there', 'when', 'where',
        'why', 'how', 'all', 'each', 'other', 'some', 'such', 'than',
        'too', 'very', 'can', 'will', 'now', 'just', 'than', 'so',
        
        # Question words
        'what', 'when', 'where', 'why', 'how', 'who', 'which', 'whom',
        
        # Politeness/generic
        'thank', 'thanks', 'thank you', 'please', 'yes', 'yeah', 'yep', 
        'nope', 'okay', 'ok', 'well', 'sorry',
        
        # Time words (too generic)
        'today', 'yesterday', 'tomorrow', 'week', 'month', 'year',
        
        # Being verbs
        'is', 'are', 'was', 'were', 'be', 'been', 'being', 'am',
        'has', 'have', 'had', 'do', 'does', 'did',
    ],
}

# ============================================================================
# FUNCTIONS
# ============================================================================

def create_folder():
    """Create output folder"""
    if not os.path.exists(CONFIG['output_folder']):
        os.makedirs(CONFIG['output_folder'])
        print(f"✅ Created: {CONFIG['output_folder']}/")

def load_all_data():
    """Load all cleaned data"""
    
    print("\n" + "="*70)
    print("LOADING DATA")
    print("="*70)
    
    all_texts = []
    all_metadata = []
    subreddit_counts = {}
    
    for filepath in CONFIG['cleaned_files']:
        if not os.path.exists(filepath):
            print(f"⚠️  Skipping {filepath} (not found)")
            continue
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                posts = json.load(f)
            
            subreddit = os.path.basename(filepath).replace('_cleaned.json', '')
            subreddit_counts[subreddit] = 0
            
            for post in posts:
                # Get post text
                text = post.get('combined_text', '')
                
                if len(text) >= CONFIG['min_text_length']:
                    all_texts.append(text)
                    all_metadata.append({
                        'subreddit': subreddit,
                        'title': post.get('title_cleaned', ''),
                        'post_id': post.get('post_id', ''),
                        'type': 'post'
                    })
                    subreddit_counts[subreddit] += 1
                
                # Get comments
                for comment in post.get('comments', []):
                    comment_text = comment.get('text_cleaned', '')
                    
                    if len(comment_text) >= CONFIG['min_text_length']:
                        all_texts.append(comment_text)
                        all_metadata.append({
                            'subreddit': subreddit,
                            'title': post.get('title_cleaned', ''),
                            'post_id': post.get('post_id', ''),
                            'type': 'comment'
                        })
                        subreddit_counts[subreddit] += 1
            
            print(f"✅ r/{subreddit}: {subreddit_counts[subreddit]} texts")
        
        except Exception as e:
            print(f"❌ Error loading {filepath}: {e}")
    
    print(f"\n✅ Total texts: {len(all_texts)}")
    return all_texts, all_metadata

def create_bertopic_model():
    """Create BERTopic model with optimized settings"""
    
    print("\n🤖 Creating BERTopic model...")
    print(f"   Settings:")
    print(f"   - Min topic size: {CONFIG['min_topic_size']}")
    print(f"   - Number of topics: {CONFIG['nr_topics']}")
    print(f"   - Stopwords: {len(CONFIG['custom_stopwords'])} words filtered")
    
    # Sentence transformer for embeddings
    embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
    
    # Vectorizer with comprehensive stopwords
    vectorizer = CountVectorizer(
        stop_words=CONFIG['custom_stopwords'],
        min_df=5,              # Word must appear in at least 5 documents
        max_df=0.7,            # Word must appear in less than 70% of documents
        ngram_range=(1, 2)     # Include single words and two-word phrases
    )
    
    # BERTopic model
    model = BERTopic(
        embedding_model=embedding_model,
        vectorizer_model=vectorizer,
        min_topic_size=CONFIG['min_topic_size'],
        nr_topics=CONFIG['nr_topics'],
        top_n_words=CONFIG['top_n_words'],
        language='english',
        calculate_probabilities=False,
        verbose=True
    )
    
    print("✅ Model created")
    return model

def run_topic_modeling(texts, metadata):
    """Run topic modeling"""
    
    print("\n" + "="*70)
    print("RUNNING TOPIC MODELING")
    print("="*70)
    print(f"Analyzing {len(texts)} texts...")
    print("\n⏳ This will take 10-20 minutes...")
    print("   Please be patient - this is complex AI processing!")
    print("-" * 70)
    
    # Create model
    model = create_bertopic_model()
    
    # Fit model
    try:
        topics, _ = model.fit_transform(texts)
        
        num_topics = len(set(topics)) - 1  # -1 for outlier topic (-1)
        
        print("\n" + "="*70)
        print(f"✅ TOPIC MODELING COMPLETE!")
        print("="*70)
        print(f"Topics discovered: {num_topics}")
        print("="*70)
        
        return model, topics
    
    except Exception as e:
        print(f"\n❌ Error: {e}")
        return None, None

def save_results(model, topics, texts, metadata):
    """Save all results"""
    
    print("\n💾 Saving results...")
    
    # Get topic info
    topic_info = model.get_topic_info()
    
    # 1. Save topic keywords CSV
    csv_path = os.path.join(CONFIG['output_folder'], 'topics.csv')
    topic_info.to_csv(csv_path, index=False)
    print(f"✅ CSV: {csv_path}")
    
    # 2. Save detailed topic information
    topics_dict = {}
    
    for topic_id in topic_info['Topic'].values:
        if topic_id == -1:  # Skip outlier topic
            continue
        
        keywords = model.get_topic(topic_id)
        
        topics_dict[f'Topic_{topic_id}'] = {
            'id': int(topic_id),
            'keywords': [word for word, _ in keywords],
            'keyword_scores': [float(score) for _, score in keywords],
            'size': int(topic_info[topic_info['Topic'] == topic_id]['Count'].values[0])
        }
    
    json_path = os.path.join(CONFIG['output_folder'], 'topics_detailed.json')
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(topics_dict, f, indent=2)
    print(f"✅ Detailed JSON: {json_path}")
    
    # 3. Save sample texts per topic
    samples = {}
    
    for topic_id in set(topics):
        if topic_id == -1:
            continue
        
        # Get indices of texts in this topic
        indices = [i for i, t in enumerate(topics) if t == topic_id][:5]
        
        samples[f'Topic_{topic_id}'] = []
        for idx in indices:
            samples[f'Topic_{topic_id}'].append({
                'text': texts[idx][:250] + '...',
                'subreddit': metadata[idx]['subreddit'],
                'title': metadata[idx]['title'][:100],
                'type': metadata[idx]['type']
            })
    
    sample_path = os.path.join(CONFIG['output_folder'], 'topic_samples.json')
    with open(sample_path, 'w', encoding='utf-8') as f:
        json.dump(samples, f, indent=2, ensure_ascii=False)
    print(f"✅ Sample texts: {sample_path}")
    
    # 4. Topic distribution by subreddit
    topic_by_subreddit = {}
    
    for subreddit in set(m['subreddit'] for m in metadata):
        topic_by_subreddit[subreddit] = {}
        
        # Get topics for this subreddit
        subreddit_topics = [topics[i] for i, m in enumerate(metadata) if m['subreddit'] == subreddit]
        
        # Count topics
        for topic_id in set(subreddit_topics):
            if topic_id == -1:
                continue
            count = subreddit_topics.count(topic_id)
            topic_by_subreddit[subreddit][f'Topic_{topic_id}'] = count
    
    dist_path = os.path.join(CONFIG['output_folder'], 'topic_distribution_by_subreddit.json')
    with open(dist_path, 'w', encoding='utf-8') as f:
        json.dump(topic_by_subreddit, f, indent=2)
    print(f"✅ Topic distribution: {dist_path}")
    
    # 5. Create visualizations
    print("\n📊 Creating visualizations...")
    
    try:
        fig = model.visualize_barchart(top_n_topics=CONFIG['nr_topics'], height=600)
        bar_path = os.path.join(CONFIG['output_folder'], 'topics_barchart.html')
        fig.write_html(bar_path)
        print(f"✅ Bar chart: {bar_path}")
    except Exception as e:
        print(f"⚠️  Bar chart failed: {e}")
    
    try:
        fig = model.visualize_topics()
        map_path = os.path.join(CONFIG['output_folder'], 'topics_map.html')
        fig.write_html(map_path)
        print(f"✅ Topic map: {map_path}")
    except Exception as e:
        print(f"⚠️  Topic map failed: {e}")
    
    try:
        if len(set(topics)) > 3:
            fig = model.visualize_hierarchy()
            hier_path = os.path.join(CONFIG['output_folder'], 'topics_hierarchy.html')
            fig.write_html(hier_path)
            print(f"✅ Hierarchy: {hier_path}")
    except Exception as e:
        print(f"⚠️  Hierarchy failed: {e}")

def create_summary(model, topics, metadata):
    """Create comprehensive text summary"""
    
    print("\n" + "="*70)
    print("CREATING SUMMARY")
    print("="*70)
    
    topic_info = model.get_topic_info()
    
    # Console output
    print("\nTop Topics Discovered:\n")
    
    for idx, row in topic_info.head(CONFIG['nr_topics'] + 1).iterrows():
        if row['Topic'] == -1:
            continue
        
        topic_id = row['Topic']
        count = row['Count']
        
        keywords = model.get_topic(topic_id)[:7]
        keyword_str = ', '.join([w for w, _ in keywords])
        
        print(f"Topic {topic_id}: {keyword_str}")
        print(f"  Size: {count} texts ({count/len(topics)*100:.1f}%)\n")
    
    # File output
    summary_path = os.path.join(CONFIG['output_folder'], 'SUMMARY.txt')
    
    with open(summary_path, 'w', encoding='utf-8') as f:
        f.write("="*70 + "\n")
        f.write("TOPIC MODELING SUMMARY - NOMOPHOBIA RESEARCH\n")
        f.write("="*70 + "\n")
        f.write(f"\nGenerated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"\nTotal texts analyzed: {len(topics)}\n")
        f.write(f"Topics discovered: {len(set(topics)) - 1}\n")
        f.write(f"Min topic size: {CONFIG['min_topic_size']}\n")
        f.write(f"Target number of topics: {CONFIG['nr_topics']}\n")
        
        f.write("\n" + "="*70 + "\n")
        f.write("ALL TOPICS (Ordered by Size)\n")
        f.write("="*70 + "\n\n")
        
        for idx, row in topic_info.iterrows():
            if row['Topic'] == -1:
                continue
            
            topic_id = row['Topic']
            count = row['Count']
            percentage = count / len(topics) * 100
            
            keywords = model.get_topic(topic_id)
            
            f.write(f"TOPIC {topic_id}\n")
            f.write(f"Size: {count} texts ({percentage:.1f}%)\n")
            f.write(f"Keywords:\n")
            for word, score in keywords:
                f.write(f"  - {word} ({score:.4f})\n")
            f.write("\n")
        
        f.write("="*70 + "\n")
        f.write("END OF SUMMARY\n")
        f.write("="*70 + "\n")
    
    print(f"✅ Summary saved: {summary_path}")

# ============================================================================
# MAIN
# ============================================================================

def main():
    print("\n" + "="*70)
    print("TOPIC MODELING - BERTOPIC (IMPROVED VERSION)")
    print("NOMOPHOBIA RESEARCH")
    print("="*70)
    
    # Create folder
    create_folder()
    
    # Load data
    texts, metadata = load_all_data()
    
    if len(texts) < 100:
        print("\n❌ Not enough texts for topic modeling!")
        return
    
    print("\n" + "="*70)
    input("Press ENTER to start (will take 10-20 minutes)...")
    print("="*70)
    
    start_time = datetime.now()
    
    # Run topic modeling
    model, topics = run_topic_modeling(texts, metadata)
    
    if model is None:
        print("\n❌ Topic modeling failed!")
        return
    
    # Save all results
    save_results(model, topics, texts, metadata)
    
    # Create summary
    create_summary(model, topics, metadata)
    
    # Calculate duration
    duration = (datetime.now() - start_time).total_seconds() / 60
    
    # Final output
    print("\n" + "="*70)
    print("🎉 TOPIC MODELING COMPLETE!")
    print("="*70)
    print(f"\nDuration: {duration:.1f} minutes")
    print(f"\nResults folder: {CONFIG['output_folder']}/")
    print("\nKey files created:")
    print("  📄 SUMMARY.txt - Read this first!")
    print("  📊 topics.csv - All topics (open in Excel)")
    print("  📋 topics_detailed.json - Detailed topic data")
    print("  📝 topic_samples.json - Example texts per topic")
    print("  📈 topics_barchart.html - Visual chart (open in browser)")
    print("  🗺️  topics_map.html - Topic clusters (open in browser)")
    print("\nNext: Review SUMMARY.txt to see all discovered topics!")
    print("="*70 + "\n")

if __name__ == "__main__":
    main()