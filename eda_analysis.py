"""
Exploratory Data Analysis (EDA) for Nomophobia Research
Analyzes cleaned Reddit data and generates visualizations
"""

import json
import os
from collections import Counter
import matplotlib.pyplot as plt
import seaborn as sns
from wordcloud import WordCloud
import nltk
from nltk.corpus import stopwords
import re
from datetime import datetime
import pandas as pd

# Set style
sns.set_style("whitegrid")
plt.rcParams['figure.figsize'] = (12, 8)

# ============================================================================
# CONFIGURATION
# ============================================================================

CONFIG = {
    # Input files (your cleaned data)
    'cleaned_files': [
        'cleaned_data/nosurf_cleaned.json',
        'cleaned_data/digitalminimalism_cleaned.json',
        'cleaned_data/dumbphones_cleaned.json',
        'cleaned_data/StopGaming_cleaned.json',
        'cleaned_data/productivity_cleaned.json',
        'cleaned_data/getdisciplined_cleaned.json',
        'cleaned_data/selfimprovement_cleaned.json'
    ],
    
    # Output folders
    'output_folder': 'eda_results',
    'wordcloud_folder': 'eda_results/wordclouds',
    'charts_folder': 'eda_results/charts',
    'reports_folder': 'eda_results/reports',
    
    # Analysis settings
    'top_words_count': 30,
    'min_word_length': 3,
    
    # Custom stopwords (add domain-specific words to ignore)
    'custom_stopwords': [
        'like', 'just', 'know', 'think', 'really', 'getting', 'want',
        'im', 'ive', 'dont', 'cant', 'would', 'could', 'also', 'even',
        'still', 'much', 'make', 'thing', 'things', 'lot', 'way',
        'one', 'get', 'got', 'go', 'going', 'need', 'use', 'used',
        'using', 'thats', 'youre', 'theyre', 'didnt', 'doesnt',
        'feel', 'feeling', 'feels', 'people', 'person', 'someone',
        'something', 'anyone', 'everyone', 'reddit', 'post', 'comment'
    ],
}

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def create_folders():
    """Create output folders"""
    for folder in [CONFIG['output_folder'], CONFIG['wordcloud_folder'], 
                   CONFIG['charts_folder'], CONFIG['reports_folder']]:
        if not os.path.exists(folder):
            os.makedirs(folder)
            print(f"✅ Created: {folder}/")

def get_stopwords():
    """Get comprehensive stopword list"""
    try:
        stop_words = set(stopwords.words('english'))
    except:
        print("⚠️  Downloading stopwords...")
        nltk.download('stopwords')
        stop_words = set(stopwords.words('english'))
    
    # Add custom stopwords
    stop_words.update(CONFIG['custom_stopwords'])
    
    return stop_words

def clean_word(word):
    """Clean individual word"""
    # Remove non-alphabetic characters
    word = re.sub(r'[^a-zA-Z]', '', word)
    return word.lower()

def extract_words(text, stop_words):
    """Extract meaningful words from text"""
    if not text:
        return []
    
    # Split into words
    words = text.lower().split()
    
    # Clean and filter
    cleaned_words = []
    for word in words:
        word = clean_word(word)
        
        # Keep if: long enough, not stopword, alphabetic
        if (len(word) >= CONFIG['min_word_length'] and 
            word not in stop_words and 
            word.isalpha()):
            cleaned_words.append(word)
    
    return cleaned_words

def extract_bigrams(text, stop_words):
    """Extract two-word phrases"""
    words = extract_words(text, stop_words)
    bigrams = []
    
    for i in range(len(words) - 1):
        bigram = f"{words[i]} {words[i+1]}"
        bigrams.append(bigram)
    
    return bigrams

# ============================================================================
# DATA LOADING
# ============================================================================

def load_all_data():
    """Load all cleaned data files"""
    
    print("\n" + "="*70)
    print("LOADING DATA")
    print("="*70)
    
    all_data = {}
    
    for filepath in CONFIG['cleaned_files']:
        if not os.path.exists(filepath):
            print(f"⚠️  Skipping {filepath} (not found)")
            continue
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Extract subreddit name
            filename = os.path.basename(filepath)
            subreddit = filename.replace('_cleaned.json', '')
            
            all_data[subreddit] = data
            
            print(f"✅ Loaded r/{subreddit}: {len(data)} posts")
        
        except Exception as e:
            print(f"❌ Error loading {filepath}: {e}")
    
    return all_data

# ============================================================================
# ANALYSIS FUNCTIONS
# ============================================================================

def calculate_basic_stats(all_data):
    """Calculate basic statistics"""
    
    print("\n" + "="*70)
    print("CALCULATING STATISTICS")
    print("="*70)
    
    stats = {}
    
    for subreddit, posts in all_data.items():
        
        total_posts = len(posts)
        total_comments = sum(len(p['comments']) for p in posts)
        
        # Text lengths
        post_lengths = [len(p['combined_text']) for p in posts]
        avg_post_length = sum(post_lengths) / len(post_lengths) if post_lengths else 0
        
        comment_texts = [c['text_cleaned'] for p in posts for c in p['comments']]
        comment_lengths = [len(c) for c in comment_texts]
        avg_comment_length = sum(comment_lengths) / len(comment_lengths) if comment_lengths else 0
        
        # Scores
        scores = [p['score'] for p in posts]
        avg_score = sum(scores) / len(scores) if scores else 0
        
        stats[subreddit] = {
            'total_posts': total_posts,
            'total_comments': total_comments,
            'avg_comments_per_post': total_comments / total_posts if total_posts > 0 else 0,
            'avg_post_length': avg_post_length,
            'avg_comment_length': avg_comment_length,
            'avg_score': avg_score,
            'total_text_pieces': total_posts + total_comments
        }
        
        print(f"\nr/{subreddit}:")
        print(f"  Posts: {total_posts}")
        print(f"  Comments: {total_comments}")
        print(f"  Avg post length: {avg_post_length:.0f} chars")
        print(f"  Avg comments/post: {stats[subreddit]['avg_comments_per_post']:.1f}")
    
    return stats

def analyze_word_frequency(all_data, stop_words):
    """Analyze word frequencies"""
    
    print("\n" + "="*70)
    print("ANALYZING WORD FREQUENCIES")
    print("="*70)
    
    word_freq = {}
    bigram_freq = {}
    
    for subreddit, posts in all_data.items():
        
        print(f"\nProcessing r/{subreddit}...")
        
        all_words = []
        all_bigrams = []
        
        # Extract from posts
        for post in posts:
            text = post.get('combined_text', '')
            all_words.extend(extract_words(text, stop_words))
            all_bigrams.extend(extract_bigrams(text, stop_words))
            
            # Extract from comments
            for comment in post.get('comments', []):
                comment_text = comment.get('text_cleaned', '')
                all_words.extend(extract_words(comment_text, stop_words))
                all_bigrams.extend(extract_bigrams(comment_text, stop_words))
        
        # Count frequencies
        word_counts = Counter(all_words)
        bigram_counts = Counter(all_bigrams)
        
        word_freq[subreddit] = word_counts.most_common(CONFIG['top_words_count'])
        bigram_freq[subreddit] = bigram_counts.most_common(20)
        
        print(f"  Total unique words: {len(word_counts)}")
        print(f"  Total unique bigrams: {len(bigram_counts)}")
        print(f"  Top 5 words: {[w[0] for w in word_freq[subreddit][:5]]}")
    
    return word_freq, bigram_freq

# ============================================================================
# VISUALIZATION FUNCTIONS
# ============================================================================

def create_wordclouds(all_data, stop_words):
    """Create word clouds for each subreddit"""
    
    print("\n" + "="*70)
    print("GENERATING WORD CLOUDS")
    print("="*70)
    
    for subreddit, posts in all_data.items():
        
        print(f"\nCreating word cloud for r/{subreddit}...")
        
        # Combine all text
        all_text = []
        for post in posts:
            all_text.append(post.get('combined_text', ''))
            for comment in post.get('comments', []):
                all_text.append(comment.get('text_cleaned', ''))
        
        combined_text = ' '.join(all_text)
        
        # Create word cloud
        wordcloud = WordCloud(
            width=1600,
            height=800,
            background_color='white',
            stopwords=stop_words,
            max_words=100,
            colormap='viridis',
            relative_scaling=0.5,
            min_font_size=10
        ).generate(combined_text)
        
        # Save
        plt.figure(figsize=(16, 8))
        plt.imshow(wordcloud, interpolation='bilinear')
        plt.axis('off')
        plt.title(f'r/{subreddit} - Word Cloud', fontsize=20, pad=20)
        
        output_path = os.path.join(CONFIG['wordcloud_folder'], f'{subreddit}_wordcloud.png')
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"  ✅ Saved: {output_path}")

def create_frequency_charts(word_freq):
    """Create word frequency bar charts"""
    
    print("\n" + "="*70)
    print("GENERATING FREQUENCY CHARTS")
    print("="*70)
    
    for subreddit, top_words in word_freq.items():
        
        if not top_words:
            continue
        
        print(f"\nCreating chart for r/{subreddit}...")
        
        words = [w[0] for w in top_words[:20]]
        counts = [w[1] for w in top_words[:20]]
        
        plt.figure(figsize=(12, 8))
        plt.barh(words[::-1], counts[::-1], color='steelblue')
        plt.xlabel('Frequency', fontsize=12)
        plt.ylabel('Words', fontsize=12)
        plt.title(f'r/{subreddit} - Top 20 Words', fontsize=16, pad=20)
        plt.tight_layout()
        
        output_path = os.path.join(CONFIG['charts_folder'], f'{subreddit}_top_words.png')
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"  ✅ Saved: {output_path}")

def create_comparison_chart(stats):
    """Create comparison chart across subreddits"""
    
    print("\n" + "="*70)
    print("GENERATING COMPARISON CHARTS")
    print("="*70)
    
    subreddits = list(stats.keys())
    posts = [stats[s]['total_posts'] for s in subreddits]
    comments = [stats[s]['total_comments'] for s in subreddits]
    
    # Posts vs Comments comparison
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))
    
    # Posts
    ax1.bar(subreddits, posts, color='coral')
    ax1.set_xlabel('Subreddit', fontsize=12)
    ax1.set_ylabel('Number of Posts', fontsize=12)
    ax1.set_title('Posts per Subreddit', fontsize=14)
    ax1.tick_params(axis='x', rotation=45)
    
    # Comments
    ax2.bar(subreddits, comments, color='skyblue')
    ax2.set_xlabel('Subreddit', fontsize=12)
    ax2.set_ylabel('Number of Comments', fontsize=12)
    ax2.set_title('Comments per Subreddit', fontsize=14)
    ax2.tick_params(axis='x', rotation=45)
    
    plt.tight_layout()
    
    output_path = os.path.join(CONFIG['charts_folder'], 'subreddit_comparison.png')
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()
    
    print(f"✅ Saved: {output_path}")

# ============================================================================
# REPORTING
# ============================================================================

def create_eda_report(stats, word_freq, bigram_freq):
    """Create comprehensive EDA report"""
    
    print("\n" + "="*70)
    print("GENERATING REPORT")
    print("="*70)
    
    report_path = os.path.join(CONFIG['reports_folder'], 'eda_report.txt')
    
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write("="*70 + "\n")
        f.write("EXPLORATORY DATA ANALYSIS REPORT\n")
        f.write("NOMOPHOBIA RESEARCH - REDDIT DATA\n")
        f.write("="*70 + "\n")
        f.write(f"\nGenerated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        
        # Overall statistics
        total_posts = sum(s['total_posts'] for s in stats.values())
        total_comments = sum(s['total_comments'] for s in stats.values())
        
        f.write(f"\n{'='*70}\n")
        f.write("OVERALL DATASET SUMMARY\n")
        f.write(f"{'='*70}\n")
        f.write(f"Total subreddits: {len(stats)}\n")
        f.write(f"Total posts: {total_posts}\n")
        f.write(f"Total comments: {total_comments}\n")
        f.write(f"Total text pieces: {total_posts + total_comments}\n")
        
        # Per subreddit
        f.write(f"\n{'='*70}\n")
        f.write("SUBREDDIT BREAKDOWN\n")
        f.write(f"{'='*70}\n")
        
        for subreddit, stat in stats.items():
            f.write(f"\nr/{subreddit}:\n")
            f.write(f"  Posts: {stat['total_posts']}\n")
            f.write(f"  Comments: {stat['total_comments']}\n")
            f.write(f"  Avg comments/post: {stat['avg_comments_per_post']:.1f}\n")
            f.write(f"  Avg post length: {stat['avg_post_length']:.0f} characters\n")
            f.write(f"  Avg comment length: {stat['avg_comment_length']:.0f} characters\n")
            f.write(f"  Avg score: {stat['avg_score']:.1f}\n")
        
        # Top words per subreddit
        f.write(f"\n{'='*70}\n")
        f.write("TOP WORDS PER SUBREDDIT\n")
        f.write(f"{'='*70}\n")
        
        for subreddit, words in word_freq.items():
            f.write(f"\nr/{subreddit} - Top 20 Words:\n")
            for i, (word, count) in enumerate(words[:20], 1):
                f.write(f"  {i:2d}. {word:20s} ({count:5d})\n")
        
        # Top bigrams
        f.write(f"\n{'='*70}\n")
        f.write("TOP PHRASES (BIGRAMS) PER SUBREDDIT\n")
        f.write(f"{'='*70}\n")
        
        for subreddit, bigrams in bigram_freq.items():
            f.write(f"\nr/{subreddit} - Top 10 Phrases:\n")
            for i, (bigram, count) in enumerate(bigrams[:10], 1):
                f.write(f"  {i:2d}. {bigram:30s} ({count:5d})\n")
        
        f.write(f"\n{'='*70}\n")
        f.write("END OF REPORT\n")
        f.write(f"{'='*70}\n")
    
    print(f"✅ Saved: {report_path}")
    
    # Also create CSV for easy analysis
    csv_path = os.path.join(CONFIG['reports_folder'], 'subreddit_stats.csv')
    
    df_data = []
    for subreddit, stat in stats.items():
        df_data.append({
            'Subreddit': subreddit,
            'Posts': stat['total_posts'],
            'Comments': stat['total_comments'],
            'Avg_Comments_Per_Post': round(stat['avg_comments_per_post'], 2),
            'Avg_Post_Length': round(stat['avg_post_length'], 0),
            'Avg_Comment_Length': round(stat['avg_comment_length'], 0),
            'Avg_Score': round(stat['avg_score'], 2)
        })
    
    df = pd.DataFrame(df_data)
    df.to_csv(csv_path, index=False)
    
    print(f"✅ Saved: {csv_path}")
    
    return report_path

# ============================================================================
# MAIN EXECUTION
# ============================================================================

def main():
    """Main EDA pipeline"""
    
    print("\n" + "="*70)
    print("EXPLORATORY DATA ANALYSIS (EDA)")
    print("NOMOPHOBIA RESEARCH")
    print("="*70)
    
    # Create folders
    create_folders()
    
    # Load stopwords
    print("\nLoading stopwords...")
    stop_words = get_stopwords()
    print(f"✅ Loaded {len(stop_words)} stopwords")
    
    # Load data
    all_data = load_all_data()
    
    if not all_data:
        print("\n❌ No data loaded. Check your file paths.")
        return
    
    print(f"\n✅ Loaded {len(all_data)} subreddits")
    
    # Calculate statistics
    stats = calculate_basic_stats(all_data)
    
    # Analyze word frequencies
    word_freq, bigram_freq = analyze_word_frequency(all_data, stop_words)
    
    # Create visualizations
    create_wordclouds(all_data, stop_words)
    create_frequency_charts(word_freq)
    create_comparison_chart(stats)
    
    # Create report
    report_path = create_eda_report(stats, word_freq, bigram_freq)
    
    # Summary
    print("\n" + "="*70)
    print("🎉 EDA COMPLETE!")
    print("="*70)
    print(f"\nResults saved in: {CONFIG['output_folder']}/")
    print(f"\n📊 Word clouds: {CONFIG['wordcloud_folder']}/")
    print(f"📈 Charts: {CONFIG['charts_folder']}/")
    print(f"📄 Reports: {CONFIG['reports_folder']}/")
    print(f"\n📋 Main report: {report_path}")
    print("\n✅ Review the visualizations and report!")
    print("="*70 + "\n")

if __name__ == "__main__":
    main()