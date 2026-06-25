"""
Topic Modeling for Nomophobia Research
Discovers themes using BERTopic
"""

import json
import os
from bertopic import BERTopic
from sentence_transformers import SentenceTransformer
from sklearn.feature_extraction.text import CountVectorizer, ENGLISH_STOP_WORDS
import pandas as pd
import warnings
warnings.filterwarnings('ignore')

# ============================================================================
# CONFIGURATION
# ============================================================================

CONFIG = {
    # Cleaned data files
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

    # Settings
    'min_topic_size': 15,
    'nr_topics': 'auto',
    'top_n_words': 10,
    'min_text_length': 50
}

# ============================================================================
# STOPWORDS
# ============================================================================

CUSTOM_STOPWORDS = {
    "reddit","subreddit","post","posts","comment","comments",
    "thread","threads","deleted","remove","removed","edit","edited",

    "phone","phones","smartphone","smartphones",
    "mobile","mobiles","device","devices",

    "using","use","used",

    "like","just","really","know","think","want",

    "im","ive","id","ill","dont","cant","didnt",
    "doesnt","isnt","wasnt",

    "make","made","making",
    "get","gets","getting","got",
    "go","going",

    "need","needs","needed",

    "feel","felt",

    "thing","things","people","person",
    "someone","something",

    "today","tomorrow","yesterday",
    "yeah","ok","okay","yes",
    "lol","haha"
}

STOPWORDS = list(ENGLISH_STOP_WORDS.union(CUSTOM_STOPWORDS))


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
    
    for filepath in CONFIG['cleaned_files']:
        if not os.path.exists(filepath):
            print(f"⚠️  Skipping {filepath} (not found)")
            continue
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                posts = json.load(f)
            
            subreddit = os.path.basename(filepath).replace('_cleaned.json', '')
            
            for post in posts:
                # Get post text
                text = post.get('combined_text', '')
                
                if len(text) >= CONFIG['min_text_length']:
                    all_texts.append(text)
                    all_metadata.append({
                        'subreddit': subreddit,
                        'title': post.get('title_cleaned', ''),
                        'post_id': post.get('post_id', '')
                    })
                
                # Get comments
                for comment in post.get('comments', []):
                    comment_text = comment.get('text_cleaned', '')
                    
                    if len(comment_text) >= CONFIG['min_text_length']:
                        all_texts.append(comment_text)
                        all_metadata.append({
                            'subreddit': subreddit,
                            'title': post.get('title_cleaned', ''),
                            'post_id': post.get('post_id', '')
                        })
            
            print(f"✅ Loaded r/{subreddit}")
        
        except Exception as e:
            print(f"❌ Error loading {filepath}: {e}")
    
    print(f"\n✅ Total texts: {len(all_texts)}")
    return all_texts, all_metadata



def create_bertopic_model():
    print("\n🤖 Creating BERTopic model...")

    embedding_model = SentenceTransformer("all-MiniLM-L6-v2")

    vectorizer = CountVectorizer(
        stop_words=STOPWORDS,
        ngram_range=(1,2),
        min_df=5,
        max_df=0.85
    )

    model = BERTopic(
        embedding_model=embedding_model,
        vectorizer_model=vectorizer,
        min_topic_size=CONFIG["min_topic_size"],
        nr_topics=CONFIG["nr_topics"],
        top_n_words=CONFIG["top_n_words"],
        language="english",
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
    print("\n⏳ This will take 10-15 minutes - please wait...")
    print("-" * 70)
    
    # Create model
    model = create_bertopic_model()
    
    # Fit model
    try:
        topics, _ = model.fit_transform(texts)
        
        num_topics = len(set(topics)) - 1  # -1 for outlier topic
        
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
    """Save topic modeling results"""
    
    print("\n💾 Saving results...")
    
    # Get topic info
    topic_info = model.get_topic_info()
    
    # Save topic keywords CSV
    csv_path = os.path.join(CONFIG['output_folder'], 'topics.csv')
    topic_info.to_csv(csv_path, index=False)
    print(f"✅ Saved: {csv_path}")
    
    # Save detailed topic info
    topics_dict = {}
    
    for topic_id in topic_info['Topic'].values:
        if topic_id == -1:  # Skip outlier
            continue
        
        keywords = model.get_topic(topic_id)
        
        topics_dict[f'Topic_{topic_id + 1}'] = {
            'id': int(topic_id + 1),
            'keywords': [word for word, _ in keywords],
            'scores': [float(score) for _, score in keywords],
            'size': int(topic_info[topic_info['Topic'] == topic_id]['Count'].values[0])
        }
    
    json_path = os.path.join(CONFIG['output_folder'], 'topics_detailed.json')
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(topics_dict, f, indent=2)
    print(f"✅ Saved: {json_path}")
    
    # Save sample posts per topic
    samples = {}
    
    for topic_id in set(topics):
        if topic_id == -1:
            continue
        
        # Get indices of this topic
        indices = [i for i, t in enumerate(topics) if t == topic_id][:5]
        
        samples[f'Topic_{topic_id + 1}'] = []
        for idx in indices:
            samples[f'Topic_{topic_id + 1}'].append({
                'text': texts[idx][:200] + '...',
                'subreddit': metadata[idx]['subreddit'],
                'title': metadata[idx]['title'][:100]
            })
    
    sample_path = os.path.join(CONFIG['output_folder'], 'topic_samples.json')
    with open(sample_path, 'w', encoding='utf-8') as f:
        json.dump(samples, f, indent=2, ensure_ascii=False)
    print(f"✅ Saved: {sample_path}")
    
    # Create visualizations
    print("\n📊 Creating visualizations...")
    
    try:
        # Bar chart
        fig = model.visualize_barchart(
             top_n_topics=len(topic_info[topic_info["Topic"] != -1]),
             height=800)
        bar_path = os.path.join(CONFIG['output_folder'], 'topics_barchart.html')
        fig.write_html(bar_path)
        print(f"✅ Bar chart: {bar_path}")
    except:
        print("⚠️  Could not create bar chart")
    
    try:
        # Topic map
        fig = model.visualize_topics()
        map_path = os.path.join(CONFIG['output_folder'], 'topics_map.html')
        fig.write_html(map_path)
        print(f"✅ Topic map: {map_path}")
    except:
        print("⚠️  Could not create topic map")
    
    print("\n✅ All results saved!")

def create_summary(model, topics):
    """Create text summary"""

    print("\n" + "="*70)
    print("TOPIC SUMMARY")
    print("="*70)

    topic_info = model.get_topic_info()

    print("\nTop Topics:\n")

    # Remove outlier topic
    valid_topics = topic_info[topic_info["Topic"] != -1].reset_index(drop=True)

    for display_id, (_, row) in enumerate(valid_topics.iterrows(), start=1):

        topic_id = row["Topic"]
        count = row["Count"]

        keywords = model.get_topic(topic_id)[:5]
        keyword_str = ", ".join([w for w, _ in keywords])

        print(f"Topic {display_id}: {keyword_str}")
        print(f"  Size: {count} texts\n")

    # ================= Save Summary ================= #

    summary_path = os.path.join(CONFIG['output_folder'], 'summary.txt')

    with open(summary_path, 'w', encoding='utf-8') as f:

        f.write("="*70 + "\n")
        f.write("TOPIC MODELING SUMMARY - NOMOPHOBIA RESEARCH\n")
        f.write("="*70 + "\n\n")

        f.write(f"Total texts analyzed: {len(topics)}\n")
        f.write(f"Topics discovered: {len(valid_topics)}\n\n")

        f.write("="*70 + "\n")
        f.write("ALL TOPICS\n")
        f.write("="*70 + "\n\n")

        for display_id, (_, row) in enumerate(valid_topics.iterrows(), start=1):

            topic_id = row["Topic"]
            count = row["Count"]

            keywords = model.get_topic(topic_id)[:10]

            keyword_str = ", ".join([w for w, _ in keywords])

            percentage = (count / len(topics)) * 100

            f.write(f"TOPIC {display_id}\n")
            f.write(f"Size: {count} texts ({percentage:.1f}%)\n")
            f.write(f"Keywords: {keyword_str}\n\n")

    print(f"✅ Summary saved: {summary_path}")
# ============================================================================
# MAIN
# ============================================================================

def main():
    print("\n" + "="*70)
    print("TOPIC MODELING - BERTOPIC")
    print("NOMOPHOBIA RESEARCH")
    print("="*70)
    
    # Create folder
    create_folder()
    
    # Load data
    texts, metadata = load_all_data()
    
    if len(texts) < 100:
        print("\n❌ Not enough texts!")
        return
    
    input("\nPress ENTER to start topic modeling (takes 10-15 min)...")
    
    # Run topic modeling
    model, topics = run_topic_modeling(texts, metadata)
    
    if model is None:
        print("\n❌ Topic modeling failed")
        return
    
    # Save results
    save_results(model, topics, texts, metadata)
    
    # Create summary
    create_summary(model, topics)
    
    print("\n" + "="*70)
    print("🎉 COMPLETE!")
    print("="*70)
    print(f"\nResults in: {CONFIG['output_folder']}/")
    print("\nFiles created:")
    print("  📊 topics.csv - Topic keywords and sizes")
    print("  📄 topics_detailed.json - Detailed topic info")
    print("  📝 topic_samples.json - Sample posts per topic")
    print("  📈 topics_barchart.html - Visual bar chart")
    print("  🗺️  topics_map.html - Topic clustering map")
    print("  📋 summary.txt - Text summary")
    print("\nOpen .html files in browser to see visualizations!")
    print("="*70 + "\n")

if __name__ == "__main__":
    main()