"""
Topic Model Validation - Coherence Score Calculation
Calculates quality metrics for BERTopic results
"""

import json
import os
from gensim.corpora import Dictionary
from gensim.models import CoherenceModel
import warnings
warnings.filterwarnings('ignore')

# ============================================================================
# CONFIGURATION
# ============================================================================

CONFIG = {
    # Input files
    'topics_file': 'topic_modeling_results/topics_detailed.json',
    'cleaned_files': [
        'cleaned_data/nosurf_cleaned.json',
        'cleaned_data/digitalminimalism_cleaned.json',
        'cleaned_data/dumbphones_cleaned.json',
        'cleaned_data/StopGaming_cleaned.json',
        'cleaned_data/productivity_cleaned.json',
        'cleaned_data/getdisciplined_cleaned.json',
        'cleaned_data/selfimprovement_cleaned.json'
    ],
    
    # Output
    'output_file': 'topic_modeling_results/validation_metrics.txt',
    
    # Settings
    'min_text_length': 50,
}

# ============================================================================
# FUNCTIONS
# ============================================================================

def load_topics():
    """Load topic keywords from JSON"""
    
    print("\n" + "="*70)
    print("LOADING TOPICS")
    print("="*70)
    
    with open(CONFIG['topics_file'], 'r', encoding='utf-8') as f:
        topics_data = json.load(f)
    
    # Extract just the keywords for each topic
    topics = {}
    for topic_name, topic_info in topics_data.items():
        if 'keywords' in topic_info:
            topics[topic_name] = topic_info['keywords'][:10]  # Top 10 keywords
    
    print(f"✅ Loaded {len(topics)} topics")
    return topics

def load_texts():
    """Load all texts for coherence calculation"""
    
    print("\n" + "="*70)
    print("LOADING TEXTS")
    print("="*70)
    
    all_texts = []
    
    for filepath in CONFIG['cleaned_files']:
        if not os.path.exists(filepath):
            continue
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                posts = json.load(f)
            
            for post in posts:
                # Add post text
                text = post.get('combined_text', '')
                if len(text) >= CONFIG['min_text_length']:
                    all_texts.append(text)
                
                # Add comments
                for comment in post.get('comments', []):
                    comment_text = comment.get('text_cleaned', '')
                    if len(comment_text) >= CONFIG['min_text_length']:
                        all_texts.append(comment_text)
        
        except Exception as e:
            print(f"❌ Error loading {filepath}: {e}")
    
    print(f"✅ Loaded {len(all_texts)} texts")
    return all_texts

def tokenize_texts(texts):
    """Convert texts to word lists"""
    
    print("\n⏳ Tokenizing texts...")
    
    tokenized = []
    for text in texts:
        # Simple tokenization: lowercase and split
        words = text.lower().split()
        # Remove very short words
        words = [w for w in words if len(w) > 2]
        tokenized.append(words)
    
    print(f"✅ Tokenized {len(tokenized)} texts")
    return tokenized

def calculate_coherence(topics, texts):
    """Calculate coherence score for topics"""
    
    print("\n" + "="*70)
    print("CALCULATING COHERENCE SCORES")
    print("="*70)
    print("⏳ This may take 5-10 minutes...")
    print("-" * 70)
    
    # Tokenize texts
    tokenized_texts = tokenize_texts(texts)
    
    # Create dictionary
    print("\n📚 Creating dictionary...")
    dictionary = Dictionary(tokenized_texts)
    
    # Filter extreme words
    dictionary.filter_extremes(no_below=5, no_above=0.7)
    print(f"✅ Dictionary size: {len(dictionary)} words")
    
    # Prepare topic word lists
    topic_words = []
    topic_names = []
    
    for topic_name, keywords in sorted(topics.items()):
        topic_words.append(keywords)
        topic_names.append(topic_name)
    
    # Calculate coherence
    print("\n🔍 Calculating coherence (c_v metric)...")
    
    try:
        coherence_model = CoherenceModel(
            topics=topic_words,
            texts=tokenized_texts,
            dictionary=dictionary,
            coherence='c_v'
        )
        
        overall_coherence = coherence_model.get_coherence()
        per_topic_coherence = coherence_model.get_coherence_per_topic()
        
        print(f"\n✅ Coherence calculation complete!")
        
        return overall_coherence, per_topic_coherence, topic_names
    
    except Exception as e:
        print(f"\n❌ Error calculating coherence: {e}")
        return None, None, None

def calculate_topic_diversity(topics):
    """Calculate topic diversity (how unique topics are)"""
    
    print("\n" + "="*70)
    print("CALCULATING TOPIC DIVERSITY")
    print("="*70)
    
    all_words = set()
    total_words = 0
    
    for keywords in topics.values():
        for word in keywords:
            all_words.add(word)
            total_words += 1
    
    # Diversity = unique words / total words
    # Higher = more diverse topics
    diversity = len(all_words) / total_words if total_words > 0 else 0
    
    print(f"\nTotal topic keywords: {total_words}")
    print(f"Unique keywords: {len(all_words)}")
    print(f"Diversity score: {diversity:.4f}")
    
    return diversity, len(all_words), total_words

def save_results(overall_coherence, per_topic_coherence, topic_names, diversity, unique_words, total_words):
    """Save validation results to file"""
    
    print("\n" + "="*70)
    print("SAVING RESULTS")
    print("="*70)
    
    with open(CONFIG['output_file'], 'w', encoding='utf-8') as f:
        f.write("="*70 + "\n")
        f.write("TOPIC MODEL VALIDATION METRICS\n")
        f.write("="*70 + "\n\n")
        
        f.write("1. OVERALL COHERENCE SCORE\n")
        f.write("-" * 70 + "\n")
        f.write(f"Coherence (c_v): {overall_coherence:.4f}\n\n")
        
        f.write("Interpretation:\n")
        if overall_coherence >= 0.5:
            f.write("  ✅ EXCELLENT - Topics are highly coherent\n")
        elif overall_coherence >= 0.4:
            f.write("  ✅ GOOD - Topics are coherent\n")
        elif overall_coherence >= 0.3:
            f.write("  ⚠️  ACCEPTABLE - Topics have moderate coherence\n")
        else:
            f.write("  ❌ POOR - Topics may need refinement\n")
        
        f.write("\nNote: Coherence scores typically range from 0.3 to 0.7\n")
        f.write("Higher scores indicate more interpretable, meaningful topics.\n\n")
        
        f.write("\n2. PER-TOPIC COHERENCE SCORES\n")
        f.write("-" * 70 + "\n")
        
        for topic_name, score in zip(topic_names, per_topic_coherence):
            topic_num = topic_name.replace('Topic_', '')
            f.write(f"{topic_name}: {score:.4f}\n")
        
        f.write("\n3. TOPIC DIVERSITY\n")
        f.write("-" * 70 + "\n")
        f.write(f"Diversity score: {diversity:.4f}\n")
        f.write(f"Unique keywords: {unique_words}\n")
        f.write(f"Total keywords: {total_words}\n\n")
        
        f.write("Interpretation:\n")
        if diversity >= 0.8:
            f.write("  ✅ EXCELLENT - Topics are very distinct\n")
        elif diversity >= 0.6:
            f.write("  ✅ GOOD - Topics are reasonably distinct\n")
        else:
            f.write("  ⚠️  MODERATE - Some topic overlap exists\n")
        
        f.write("\nNote: Higher diversity indicates topics are more distinct.\n")
        f.write("Lower diversity may indicate overlapping themes.\n\n")
        
        f.write("\n4. SUMMARY FOR RESEARCH PAPER\n")
        f.write("-" * 70 + "\n")
        f.write("To report in Methods/Results section:\n\n")
        
        f.write(f'"Topic model quality was validated using coherence score (c_v = {overall_coherence:.3f}) ')
        
        if overall_coherence >= 0.4:
            f.write("indicating good topic interpretability. ")
        else:
            f.write("indicating acceptable topic interpretability. ")
        
        f.write(f"Topic diversity score ({diversity:.3f}) suggests ")
        
        if diversity >= 0.6:
            f.write("topics are reasonably distinct from one another.\n")
        else:
            f.write("moderate distinctiveness among topics.\n")
        
        f.write("\n" + "="*70 + "\n")
        f.write("END OF VALIDATION REPORT\n")
        f.write("="*70 + "\n")
    
    print(f"✅ Results saved: {CONFIG['output_file']}")

def print_summary(overall_coherence, diversity):
    """Print summary to console"""
    
    print("\n" + "="*70)
    print("VALIDATION SUMMARY")
    print("="*70)
    
    print(f"\n📊 Overall Coherence Score: {overall_coherence:.4f}")
    
    if overall_coherence >= 0.5:
        print("   ✅ EXCELLENT - Topics are highly coherent!")
    elif overall_coherence >= 0.4:
        print("   ✅ GOOD - Topics are coherent")
    elif overall_coherence >= 0.3:
        print("   ⚠️  ACCEPTABLE - Moderate coherence")
    else:
        print("   ❌ POOR - May need refinement")
    
    print(f"\n🎯 Topic Diversity: {diversity:.4f}")
    
    if diversity >= 0.8:
        print("   ✅ EXCELLENT - Topics very distinct")
    elif diversity >= 0.6:
        print("   ✅ GOOD - Topics reasonably distinct")
    else:
        print("   ⚠️  MODERATE - Some overlap")
    
    print("\n" + "="*70)

# ============================================================================
# MAIN
# ============================================================================

def main():
    print("\n" + "="*70)
    print("TOPIC MODEL VALIDATION")
    print("="*70)
    
    # Check files exist
    if not os.path.exists(CONFIG['topics_file']):
        print(f"\n❌ Error: {CONFIG['topics_file']} not found!")
        print("Run topic modeling first!")
        return
    
    print("\nThis will calculate:")
    print("  1. Coherence score (topic quality)")
    print("  2. Topic diversity (topic distinctness)")
    print("\n⏳ Estimated time: 5-10 minutes")
    
    input("\nPress ENTER to start...")
    
    # Load data
    topics = load_topics()
    texts = load_texts()
    
    if len(texts) == 0:
        print("\n❌ No texts loaded! Check your data files.")
        return
    
    # Calculate metrics
    overall_coherence, per_topic_coherence, topic_names = calculate_coherence(topics, texts)
    
    if overall_coherence is None:
        print("\n❌ Coherence calculation failed!")
        return
    
    diversity, unique_words, total_words = calculate_topic_diversity(topics)
    
    # Save results
    save_results(overall_coherence, per_topic_coherence, topic_names, diversity, unique_words, total_words)
    
    # Print summary
    print_summary(overall_coherence, diversity)
    
    print("\n📄 Full results saved to:")
    print(f"   {CONFIG['output_file']}")
    print("\n✅ Validation complete!")
    print("="*70 + "\n")

if __name__ == "__main__":
    main()