"""
Create final visualizations for report:
1. Temporal analysis (posts over time)
2. IMPROVED Inter-topic distance map (colored, with legend, cluster analysis)
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
import json
from datetime import datetime
from bertopic import BERTopic
from sklearn.manifold import MDS
from sklearn.metrics.pairwise import cosine_similarity
import warnings
warnings.filterwarnings('ignore')

def create_temporal_analysis():
    """Create posts over time visualization"""
    
    print("\n" + "=" * 70)
    print("CREATING TEMPORAL ANALYSIS")
    print("=" * 70)
    
    # Load original data
    DATA_FILES = [
        "deeply_cleaned_data/nosurf_cleaned_deep_cleaned.json",
        "deeply_cleaned_data/digitalminimalism_cleaned_deep_cleaned.json",
        "deeply_cleaned_data/dumbphones_cleaned_deep_cleaned.json",
        "deeply_cleaned_data/StopGaming_cleaned_deep_cleaned.json",
        "deeply_cleaned_data/productivity_cleaned_deep_cleaned.json",
        "deeply_cleaned_data/getdisciplined_cleaned_deep_cleaned.json",
        "deeply_cleaned_data/selfimprovement_cleaned_deep_cleaned.json"
    ]
    
    all_dates = []
    all_subreddits = []
    
    for file_path in DATA_FILES:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        subreddit = Path(file_path).stem.replace('_cleaned_deep_cleaned', '')
        
        for item in data:
            date_str = item.get('created_date', '')
            if date_str:
                try:
                    date = datetime.strptime(date_str, '%Y-%m-%d %H:%M:%S')
                    all_dates.append(date)
                    all_subreddits.append(subreddit)
                except:
                    pass
    
    temporal_df = pd.DataFrame({
        'date': all_dates,
        'subreddit': all_subreddits
    })
    
    temporal_df['year_month'] = temporal_df['date'].dt.to_period('M')
    
    print(f"✅ Loaded {len(temporal_df)} posts with dates")
    print(f"📅 Date range: {temporal_df['date'].min()} to {temporal_df['date'].max()}")
    
    # Monthly aggregation
    monthly_counts = temporal_df.groupby('year_month').size().reset_index(name='count')
    monthly_counts['date'] = monthly_counts['year_month'].dt.to_timestamp()
    
    # Overall temporal
    plt.figure(figsize=(14, 6))
    
    plt.plot(monthly_counts['date'], monthly_counts['count'], 
             linewidth=2.5, marker='o', markersize=6, color='#2E86AB')
    
    plt.xlabel('Date', fontweight='bold', fontsize=14)
    plt.ylabel('Number of Posts', fontweight='bold', fontsize=14)
    plt.title('Reddit Posts Over Time (Monthly)', fontweight='bold', fontsize=16, pad=20)
    plt.grid(True, alpha=0.3)
    plt.xticks(rotation=45, ha='right')
    
    plt.tight_layout()
    plt.savefig('final_clean_results/temporal_posts_over_time.png', dpi=300, bbox_inches='tight')
    print("✅ Temporal graph saved")
    plt.close()
    
    # By subreddit
    plt.figure(figsize=(14, 8))
    
    colors = sns.color_palette("husl", len(temporal_df['subreddit'].unique()))
    
    for idx, subreddit in enumerate(sorted(temporal_df['subreddit'].unique())):
        subreddit_data = temporal_df[temporal_df['subreddit'] == subreddit]
        subreddit_monthly = subreddit_data.groupby('year_month').size().reset_index(name='count')
        subreddit_monthly['date'] = subreddit_monthly['year_month'].dt.to_timestamp()
        
        plt.plot(subreddit_monthly['date'], subreddit_monthly['count'], 
                linewidth=2, marker='o', markersize=4, label=f"r/{subreddit}", 
                alpha=0.7, color=colors[idx])
    
    plt.xlabel('Date', fontweight='bold', fontsize=14)
    plt.ylabel('Number of Posts', fontweight='bold', fontsize=14)
    plt.title('Posts Over Time by Subreddit', fontweight='bold', fontsize=16, pad=20)
    plt.legend(loc='best', framealpha=0.9)
    plt.grid(True, alpha=0.3)
    plt.xticks(rotation=45, ha='right')
    
    plt.tight_layout()
    plt.savefig('final_clean_results/temporal_by_subreddit.png', dpi=300, bbox_inches='tight')
    print("✅ Temporal by subreddit saved")
    plt.close()
    
    summary = {
        'total_posts': len(temporal_df),
        'earliest_post': str(temporal_df['date'].min()),
        'latest_post': str(temporal_df['date'].max()),
        'posts_per_month_avg': len(temporal_df) / len(monthly_counts)
    }
    
    return summary

def create_improved_intertopic_map():
    """
    Create IMPROVED inter-topic distance map with:
    - Different colors for each topic
    - Legend with topic labels
    - Cluster identification
    """
    
    print("\n" + "=" * 70)
    print("CREATING IMPROVED INTER-TOPIC DISTANCE MAP")
    print("=" * 70)
    
    # Load model and topic info
    topic_model = BERTopic.load("final_clean_results/bertopic_model_clean")
    topics_df = pd.read_csv("final_clean_results/topics_clean.csv")
    
    # Get topic representations (c-TF-IDF vectors)
    topics = topic_model.get_topics()
    
    # Remove outlier topic
    if -1 in topics:
        del topics[-1]
    
    topic_ids = sorted(topics.keys())
    
    # Create topic labels
    topic_labels = {}
    for _, row in topics_df.iterrows():
        topic_id = row['Topic_ID']
        topic_num = row['Topic_Number']
        keywords = row['Keywords'].split(', ')[:3]
        label = f"Topic {topic_num}: {' & '.join(keywords)}"
        topic_labels[topic_id] = label
    
    print(f"✅ Found {len(topic_ids)} topics")
    
    # Get topic vectors
    topic_vectors = []
    for topic_id in topic_ids:
        topic_words = topic_model.get_topic(topic_id)
        # Create simple vector from word scores
        vector = [score for word, score in topic_words[:50]]
        topic_vectors.append(vector)
    
    topic_vectors = np.array(topic_vectors)
    
    # Calculate distance matrix
    similarity_matrix = cosine_similarity(topic_vectors)
    distance_matrix = 1 - similarity_matrix
    
    # Use MDS for 2D projection
    mds = MDS(n_components=2, dissimilarity='precomputed', random_state=42)
    topic_positions = mds.fit_transform(distance_matrix)
    
    # Identify clusters using simple distance threshold
    from scipy.cluster.hierarchy import linkage, fcluster
    
    linkage_matrix = linkage(distance_matrix, method='ward')
    cluster_labels = fcluster(linkage_matrix, t=3, criterion='maxclust')
    
    print(f"✅ Identified {len(set(cluster_labels))} semantic clusters")
    
    # Create visualization
    fig, ax = plt.subplots(figsize=(16, 12))
    
    # Color palette
    colors = sns.color_palette("husl", len(topic_ids))
    cluster_colors = sns.color_palette("Set2", len(set(cluster_labels)))
    
    # Plot topics
    for idx, (topic_id, pos) in enumerate(zip(topic_ids, topic_positions)):
        cluster_id = cluster_labels[idx] - 1
        
        # Plot point
        ax.scatter(pos[0], pos[1], 
                  s=500, 
                  color=colors[idx],
                  edgecolor='black',
                  linewidth=2,
                  alpha=0.7,
                  zorder=3)
        
        # Add topic number label
        topic_num = [row['Topic_Number'] for _, row in topics_df.iterrows() 
                     if row['Topic_ID'] == topic_id][0]
        
        ax.text(pos[0], pos[1], str(topic_num), 
               fontsize=14, fontweight='bold',
               ha='center', va='center',
               color='white',
               zorder=4)
        
        # Add cluster background (subtle circles)
        circle = plt.Circle((pos[0], pos[1]), 0.15, 
                           color=cluster_colors[cluster_id], 
                           alpha=0.2, 
                           zorder=1)
        ax.add_patch(circle)
    
    # Add legend
    legend_elements = []
    for idx, topic_id in enumerate(topic_ids):
        topic_num = [row['Topic_Number'] for _, row in topics_df.iterrows() 
                     if row['Topic_ID'] == topic_id][0]
        keywords = [row['Keywords'] for _, row in topics_df.iterrows() 
                   if row['Topic_ID'] == topic_id][0]
        short_keywords = ', '.join(keywords.split(', ')[:3])
        
        legend_elements.append(
            plt.Line2D([0], [0], marker='o', color='w', 
                      markerfacecolor=colors[idx], 
                      markersize=10,
                      label=f"T{topic_num}: {short_keywords}")
        )
    
    ax.legend(handles=legend_elements, 
             loc='center left', 
             bbox_to_anchor=(1, 0.5),
             fontsize=10,
             framealpha=0.9)
    
    ax.set_xlabel('Dimension 1', fontweight='bold', fontsize=14)
    ax.set_ylabel('Dimension 2', fontweight='bold', fontsize=14)
    ax.set_title('Inter-Topic Distance Map\n(Closer topics = more semantically similar)', 
                fontweight='bold', fontsize=16, pad=20)
    
    ax.grid(True, alpha=0.3)
    ax.axhline(y=0, color='k', linestyle='--', alpha=0.3)
    ax.axvline(x=0, color='k', linestyle='--', alpha=0.3)
    
    plt.tight_layout()
    plt.savefig('final_clean_results/intertopic_distance_map_colored.png', 
               dpi=300, bbox_inches='tight')
    print("✅ Colored inter-topic map saved")
    plt.close()
    
    # Analyze clusters
    print("\n" + "=" * 70)
    print("SEMANTIC CLUSTER ANALYSIS")
    print("=" * 70)
    
    cluster_analysis = {}
    
    for cluster_id in sorted(set(cluster_labels)):
        cluster_topics = [topic_ids[i] for i, c in enumerate(cluster_labels) if c == cluster_id]
        cluster_topic_nums = [
            [row['Topic_Number'] for _, row in topics_df.iterrows() if row['Topic_ID'] == tid][0]
            for tid in cluster_topics
        ]
        cluster_keywords = [
            [row['Keywords'] for _, row in topics_df.iterrows() if row['Topic_ID'] == tid][0]
            for tid in cluster_topics
        ]
        
        print(f"\n📌 SEMANTIC CLUSTER {cluster_id}:")
        print(f"   Topics: {cluster_topic_nums}")
        for topic_num, keywords in zip(cluster_topic_nums, cluster_keywords):
            print(f"   - Topic {topic_num}: {keywords.split(', ')[:5]}")
        
        cluster_analysis[cluster_id] = {
            'topic_numbers': cluster_topic_nums,
            'topics': cluster_topics
        }
    
    # Find outlier topic (furthest from center)
    center = topic_positions.mean(axis=0)
    distances_from_center = np.linalg.norm(topic_positions - center, axis=1)
    farthest_idx = distances_from_center.argmax()
    farthest_topic_id = topic_ids[farthest_idx]
    farthest_topic_num = [row['Topic_Number'] for _, row in topics_df.iterrows() 
                         if row['Topic_ID'] == farthest_topic_id][0]
    
    print(f"\n🎯 OUTLIER TOPIC (farthest from others):")
    print(f"   Topic {farthest_topic_num}")
    print(f"   Keywords: {[row['Keywords'] for _, row in topics_df.iterrows() if row['Topic_ID'] == farthest_topic_id][0]}")
    
    return cluster_analysis, farthest_topic_num

def main():
    print("=" * 70)
    print("CREATING FINAL VISUALIZATIONS (FIXED VERSION)")
    print("=" * 70)
    
    OUTPUT_DIR = Path("final_clean_results")
    OUTPUT_DIR.mkdir(exist_ok=True)
    
    # Temporal analysis
    temporal_summary = create_temporal_analysis()
    
    # Improved inter-topic map
    cluster_analysis, outlier_topic = create_improved_intertopic_map()
    
    # Summary
    print("\n" + "=" * 70)
    print("SUMMARY FOR REPORT")
    print("=" * 70)
    
    print(f"\n📅 TEMPORAL ANALYSIS:")
    print(f"   Date range: {temporal_summary['earliest_post']} to {temporal_summary['latest_post']}")
    print(f"   Total posts: {temporal_summary['total_posts']}")
    print(f"   Avg posts/month: {temporal_summary['posts_per_month_avg']:.1f}")
    
    print(f"\n🗺️ INTER-TOPIC ANALYSIS:")
    print(f"   Semantic clusters identified: {len(cluster_analysis)}")
    print(f"   Outlier topic (farthest): Topic {outlier_topic}")
    
    print("\n" + "=" * 70)
    print("✅ ALL VISUALIZATIONS COMPLETE!")
    print("=" * 70)
    
    print("\n📊 FILES CREATED:")
    print("   1. temporal_posts_over_time.png")
    print("   2. temporal_by_subreddit.png")
    print("   3. intertopic_distance_map_colored.png (with legend & colors)")

if __name__ == '__main__':
    main()