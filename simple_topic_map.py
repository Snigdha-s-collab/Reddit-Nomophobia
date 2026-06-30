"""
Create a SIMPLE, CLEAR inter-topic map
- No confusing overlapping bubbles
- Just dots with numbers and labels
- Easy to understand
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from bertopic import BERTopic
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.manifold import MDS

def create_simple_clear_map():
    
    print("Creating SIMPLE topic map...")
    
    # Load model and topics
    topic_model = BERTopic.load("final_clean_results/bertopic_model_clean")
    topics_df = pd.read_csv("final_clean_results/topics_clean.csv")
    
    # Get topics (excluding outliers)
    topics = topic_model.get_topics()
    if -1 in topics:
        del topics[-1]
    
    topic_ids = sorted(topics.keys())
    
    # Create topic vectors
    topic_vectors = []
    for topic_id in topic_ids:
        topic_words = topic_model.get_topic(topic_id)
        vector = [score for word, score in topic_words[:50]]
        topic_vectors.append(vector)
    
    topic_vectors = np.array(topic_vectors)
    
    # Calculate distances
    similarity_matrix = cosine_similarity(topic_vectors)
    distance_matrix = 1 - similarity_matrix
    
    # 2D projection
    mds = MDS(n_components=2, dissimilarity='precomputed', random_state=42)
    positions = mds.fit_transform(distance_matrix)
    
    # Create SIMPLE visualization
    fig, ax = plt.subplots(figsize=(18, 14))
    
    # Use distinct colors
    colors = [
        '#FF6B6B', '#4ECDC4', '#45B7D1', '#FFA07A', '#98D8C8',
        '#F7DC6F', '#BB8FCE', '#85C1E2', '#F8B739', '#52B788',
        '#E63946', '#A8DADC', '#F4A261'
    ]
    
    # Plot each topic
    for idx, (topic_id, pos) in enumerate(zip(topic_ids, positions)):
        
        # Get topic info
        topic_info = topics_df[topics_df['Topic_ID'] == topic_id].iloc[0]
        topic_num = topic_info['Topic_Number']
        keywords = topic_info['Keywords'].split(', ')[:3]
        
        # Plot big dot
        ax.scatter(pos[0], pos[1], 
                  s=800,  # Big size
                  color=colors[idx],
                  edgecolor='black',
                  linewidth=3,
                  alpha=0.9,
                  zorder=2)
        
        # Add topic NUMBER inside dot
        ax.text(pos[0], pos[1], 
               str(topic_num),
               fontsize=16, 
               fontweight='bold',
               ha='center', 
               va='center',
               color='white',
               zorder=3)
        
        # Add label NEXT TO dot (not overlapping)
        label_text = f"T{topic_num}: {', '.join(keywords)}"
        
        # Position label to the right of dot
        label_x = pos[0] + 0.02
        label_y = pos[1]
        
        ax.text(label_x, label_y,
               label_text,
               fontsize=11,
               ha='left',
               va='center',
               bbox=dict(boxstyle='round,pad=0.5', 
                        facecolor=colors[idx], 
                        alpha=0.3,
                        edgecolor='black',
                        linewidth=1),
               zorder=1)
    
    # Draw lines between close topics (optional - helps see connections)
    threshold = np.percentile(distance_matrix[np.triu_indices_from(distance_matrix, k=1)], 25)
    
    for i in range(len(topic_ids)):
        for j in range(i+1, len(topic_ids)):
            if distance_matrix[i, j] < threshold:
                ax.plot([positions[i, 0], positions[j, 0]], 
                       [positions[i, 1], positions[j, 1]],
                       'k-', alpha=0.1, linewidth=1, zorder=0)
    
    # Styling
    ax.set_xlabel('Dimension 1 →', fontsize=14, fontweight='bold')
    ax.set_ylabel('Dimension 2 →', fontsize=14, fontweight='bold')
    ax.set_title('Topic Distance Map\n(Closer = More Similar)', 
                fontsize=18, fontweight='bold', pad=20)
    
    ax.grid(True, alpha=0.2, linestyle='--')
    ax.axhline(y=0, color='gray', linestyle='-', alpha=0.3, linewidth=1.5)
    ax.axvline(x=0, color='gray', linestyle='-', alpha=0.3, linewidth=1.5)
    
    # Add text box explaining
    explanation = (
        "How to read this map:\n"
        "• Each numbered circle = 1 topic\n"
        "• Closer circles = topics discuss similar things\n"
        "• Far apart = topics are very different\n"
        "• Light gray lines = strong connections"
    )
    
    ax.text(0.02, 0.98, explanation,
           transform=ax.transAxes,
           fontsize=11,
           verticalalignment='top',
           bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8))
    
    plt.tight_layout()
    plt.savefig('final_clean_results/topic_map_SIMPLE.png', dpi=300, bbox_inches='tight')
    print("✅ Simple map saved: topic_map_SIMPLE.png")
    plt.close()
    
    # Print positions for reference
    print("\n" + "="*70)
    print("TOPIC POSITIONS (for your reference):")
    print("="*70)
    
    for idx, (topic_id, pos) in enumerate(zip(topic_ids, positions)):
        topic_num = topics_df[topics_df['Topic_ID'] == topic_id].iloc[0]['Topic_Number']
        keywords = topics_df[topics_df['Topic_ID'] == topic_id].iloc[0]['Keywords'].split(', ')[:3]
        print(f"Topic {topic_num}: {', '.join(keywords)}")
        print(f"   Position: X={pos[0]:.3f}, Y={pos[1]:.3f}")
        print()

if __name__ == '__main__':
    create_simple_clear_map()