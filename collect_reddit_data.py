"""
Nomophobia Research - Reddit Data Collection Script
Collects posts and comments from multiple subreddits using PullPush API
Author: Research Team
"""

import requests
import json
import time
import os
from datetime import datetime

# ============================================================================
# CONFIGURATION - Easily modify these settings
# ============================================================================

CONFIG = {
    # Subreddits and number of posts to collect
    'subreddits': {
        'nosurf': 800,
        'digitalminimalism': 600,
        'dumbphones': 600
    },
    
    # Collection settings
    'collect_comments': True,           # Set False to skip comments
    'max_comments_per_post': 100,       # Limit comments per post
    'min_post_comments': 1,             # Skip posts with fewer comments than this
    
    # Quality filters
    'min_score': 0,                     # Minimum post score (upvotes)
    'skip_deleted': True,               # Skip deleted/removed posts
    
    # Safety settings
    'save_interval': 100,               # Save progress every N posts
    'request_delay': 0.5,               # Seconds between requests
    'retry_attempts': 3,                # Retry failed requests
    
    # File paths
    'data_folder': 'data',
    'backup_folder': 'backups',
    'log_folder': 'logs',
    
    # Testing
    'test_mode': False,                 # Set True to collect only 5 posts per subreddit
}

# PullPush API endpoints
SUBMISSION_URL = "https://api.pullpush.io/reddit/search/submission/"
COMMENT_URL = "https://api.pullpush.io/reddit/search/comment/"

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def create_folders():
    """Create necessary folders if they don't exist"""
    for folder in [CONFIG['data_folder'], CONFIG['backup_folder'], CONFIG['log_folder']]:
        if not os.path.exists(folder):
            os.makedirs(folder)
            print(f"✅ Created folder: {folder}/")

def log_message(message, filename="collection_log.txt"):
    """Log messages to file with timestamp"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_path = os.path.join(CONFIG['log_folder'], filename)
    with open(log_path, 'a', encoding='utf-8') as f:
        f.write(f"[{timestamp}] {message}\n")

def load_existing_data(filepath):
    """Load existing data from file if it exists"""
    if os.path.exists(filepath):
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            print(f"   📂 Found existing file with {len(data)} posts")
            return data
        except:
            print(f"   ⚠️  Could not read existing file, starting fresh")
            return []
    return []

def save_data(data, filepath, backup=True):
    """Save data to JSON file with optional backup"""
    # Save main file
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    
    # Save backup
    if backup:
        filename = os.path.basename(filepath)
        backup_path = os.path.join(CONFIG['backup_folder'], filename)
        with open(backup_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

def remove_duplicates(posts):
    """Remove duplicate posts based on post_id"""
    seen_ids = set()
    unique_posts = []
    
    for post in posts:
        if post['post_id'] not in seen_ids:
            seen_ids.add(post['post_id'])
            unique_posts.append(post)
    
    return unique_posts

# ============================================================================
# DATA COLLECTION FUNCTIONS
# ============================================================================

def get_posts(subreddit, target_count, existing_ids=None):
    """Collect posts from a subreddit"""
    
    if existing_ids is None:
        existing_ids = set()
    
    print(f"\n📥 Collecting posts from r/{subreddit}...")
    print(f"   Target: {target_count} posts")
    print("-" * 70)
    
    all_posts = []
    last_timestamp = None
    attempts = 0
    max_attempts = target_count * 3  # Safety limit
    
    while len(all_posts) < target_count and attempts < max_attempts:
        
        params = {
            'subreddit': subreddit,
            'size': 100,
            'sort': 'desc',
        }
        
        if last_timestamp:
            params['before'] = last_timestamp
        
        try:
            response = requests.get(SUBMISSION_URL, params=params, timeout=30)
            
            if response.status_code != 200:
                print(f"   ⚠️  API returned status {response.status_code}, waiting...")
                time.sleep(5)
                continue
            
            data = response.json()
            posts = data.get('data', [])
            
            if not posts:
                print("   ℹ️  No more posts available from API")
                break
            
            for post in posts:
                if len(all_posts) >= target_count:
                    break
                
                post_id = post.get('id', '')
                
                # Skip if already collected
                if post_id in existing_ids:
                    continue
                
                # Apply filters
                num_comments = post.get('num_comments', 0)
                score = post.get('score', 0)
                selftext = post.get('selftext', '')
                
                # Skip if doesn't meet criteria
                if num_comments < CONFIG['min_post_comments']:
                    continue
                if score < CONFIG['min_score']:
                    continue
                if CONFIG['skip_deleted'] and selftext in ['[deleted]', '[removed]']:
                    continue
                
                # Collect post data
                post_info = {
                    'post_id': post_id,
                    'subreddit': subreddit,
                    'title': post.get('title', ''),
                    'author': post.get('author', ''),
                    'text': selftext,
                    'score': score,
                    'upvote_ratio': post.get('upvote_ratio', 0),
                    'num_comments': num_comments,
                    'created_utc': post.get('created_utc', 0),
                    'created_date': datetime.fromtimestamp(
                        post.get('created_utc', 0)
                    ).strftime('%Y-%m-%d %H:%M:%S'),
                    'url': post.get('url', ''),
                    'comments': []
                }
                
                all_posts.append(post_info)
                existing_ids.add(post_id)
                last_timestamp = post.get('created_utc')
            
            # Progress update
            print(f"   ✓ Progress: {len(all_posts)}/{target_count} posts collected")
            
            time.sleep(CONFIG['request_delay'])
            attempts += 1
            
        except requests.exceptions.RequestException as e:
            print(f"   ❌ Network error: {e}")
            log_message(f"Error collecting posts from r/{subreddit}: {e}")
            time.sleep(3)
            attempts += 1
            continue
        
        except Exception as e:
            print(f"   ❌ Unexpected error: {e}")
            log_message(f"Unexpected error in r/{subreddit}: {e}")
            time.sleep(3)
            attempts += 1
            continue
    
    print(f"\n   ✅ Collected {len(all_posts)} posts from r/{subreddit}")
    return all_posts

def get_comments_for_post(post_id, max_comments):
    """Get comments for a specific post"""
    
    params = {
        'link_id': post_id,
        'size': max_comments,
        'sort': 'desc'
    }
    
    for attempt in range(CONFIG['retry_attempts']):
        try:
            response = requests.get(COMMENT_URL, params=params, timeout=30)
            
            if response.status_code != 200:
                time.sleep(2)
                continue
            
            data = response.json()
            comments = data.get('data', [])
            
            comment_list = []
            for comment in comments:
                body = comment.get('body', '')
                
                # Skip deleted/removed comments
                if body in ['[deleted]', '[removed]', '']:
                    continue
                
                comment_list.append({
                    'comment_id': comment.get('id', ''),
                    'author': comment.get('author', ''),
                    'text': body,
                    'score': comment.get('score', 0),
                    'created_utc': comment.get('created_utc', 0),
                })
            
            return comment_list
        
        except Exception as e:
            if attempt < CONFIG['retry_attempts'] - 1:
                time.sleep(2)
                continue
            else:
                return []
    
    return []

def collect_comments_for_posts(posts, subreddit):
    """Collect comments for all posts"""
    
    if not CONFIG['collect_comments']:
        print("   ⏭️  Skipping comments (disabled in config)")
        return posts
    
    print(f"\n💬 Collecting comments for r/{subreddit}...")
    print(f"   Processing {len(posts)} posts...")
    print("-" * 70)
    
    total_comments = 0
    
    for i, post in enumerate(posts):
        
        # Skip if post has no comments
        if post['num_comments'] == 0:
            continue
        
        # Get comments
        comments = get_comments_for_post(post['post_id'], CONFIG['max_comments_per_post'])
        post['comments'] = comments
        total_comments += len(comments)
        
        # Progress display
        if (i + 1) % 10 == 0:
            avg_comments = total_comments / (i + 1)
            print(f"   [{i+1}/{len(posts)}] Avg comments/post: {avg_comments:.1f}")
        
        time.sleep(CONFIG['request_delay'])
    
    print(f"\n   ✅ Collected {total_comments} total comments")
    return posts

# ============================================================================
# MAIN COLLECTION FUNCTION
# ============================================================================

def collect_subreddit(subreddit, num_posts):
    """Main function to collect data from one subreddit"""
    
    # File paths
    filename = f"{subreddit}_data.json"
    filepath = os.path.join(CONFIG['data_folder'], filename)
    
    print("\n" + "=" * 70)
    print(f"COLLECTING: r/{subreddit}")
    print("=" * 70)
    
    # Load existing data (resume capability)
    existing_data = load_existing_data(filepath)
    existing_ids = {post['post_id'] for post in existing_data}
    posts_needed = num_posts - len(existing_data)
    
    if posts_needed <= 0:
        print(f"✅ Already have {len(existing_data)} posts. Skipping.")
        return existing_data
    
    print(f"   Already have: {len(existing_data)} posts")
    print(f"   Still need: {posts_needed} posts")
    
    # Collect posts
    new_posts = get_posts(subreddit, posts_needed, existing_ids)
    
    # Combine with existing
    all_posts = existing_data + new_posts
    
    # Remove duplicates (safety check)
    all_posts = remove_duplicates(all_posts)
    
    # Save posts (backup)
    save_data(all_posts, filepath, backup=True)
    print(f"   💾 Posts saved (backup created)")
    
    # Collect comments
    if CONFIG['collect_comments'] and new_posts:
        all_posts = collect_comments_for_posts(all_posts, subreddit)
        save_data(all_posts, filepath, backup=True)
        print(f"   💾 Comments saved (backup created)")
    
    # Summary
    total_comments = sum(len(post['comments']) for post in all_posts)
    
    print("\n" + "=" * 70)
    print(f"✅ COMPLETED: r/{subreddit}")
    print("=" * 70)
    print(f"   Posts: {len(all_posts)}")
    print(f"   Comments: {total_comments}")
    print(f"   File: {filepath}")
    print("=" * 70)
    
    log_message(f"Completed r/{subreddit}: {len(all_posts)} posts, {total_comments} comments")
    
    return all_posts

# ============================================================================
# MAIN EXECUTION
# ============================================================================

def main():
    """Main execution function"""
    
    print("\n" + "=" * 70)
    print("NOMOPHOBIA RESEARCH - DATA COLLECTION")
    print("=" * 70)
    
    # Create folders
    create_folders()
    
    # Test mode check
    subreddit_config = CONFIG['subreddits'].copy()
    if CONFIG['test_mode']:
        print("\n⚠️  TEST MODE ENABLED - Collecting only 5 posts per subreddit")
        subreddit_config = {sub: 5 for sub in subreddit_config.keys()}
    
    # Display plan
    print(f"\n📋 Collection Plan:")
    total_posts = sum(subreddit_config.values())
    for sub, count in subreddit_config.items():
        print(f"   • r/{sub}: {count} posts")
    print(f"\n   Total target: {total_posts} posts")
    print(f"   Comments: {'Enabled' if CONFIG['collect_comments'] else 'Disabled'}")
    print(f"   Min comments filter: {CONFIG['min_post_comments']}")
    
    # Start time
    start_time = time.time()
    
    print("\n" + "=" * 70)
    input("Press ENTER to start collection... (Ctrl+C to cancel)")
    print("=" * 70)
    
    # Collect each subreddit
    all_data = {}
    
    for subreddit, num_posts in subreddit_config.items():
        try:
            data = collect_subreddit(subreddit, num_posts)
            all_data[subreddit] = data
            
            # Pause between subreddits
            print("\n⏸️  Waiting 10 seconds before next subreddit...\n")
            time.sleep(10)
            
        except KeyboardInterrupt:
            print("\n\n⚠️  Collection interrupted by user!")
            break
        except Exception as e:
            print(f"\n❌ Error collecting r/{subreddit}: {e}")
            log_message(f"Failed to collect r/{subreddit}: {e}")
            continue
    
    # Final summary
    end_time = time.time()
    duration = end_time - start_time
    
    print("\n" + "=" * 70)
    print("🎉 COLLECTION COMPLETE!")
    print("=" * 70)
    
    total_posts_collected = 0
    total_comments_collected = 0
    
    for subreddit, posts in all_data.items():
        num_posts = len(posts)
        num_comments = sum(len(p['comments']) for p in posts)
        
        print(f"\nr/{subreddit}:")
        print(f"   Posts: {num_posts}")
        print(f"   Comments: {num_comments}")
        
        total_posts_collected += num_posts
        total_comments_collected += num_comments
    
    print("\n" + "=" * 70)
    print(f"GRAND TOTAL:")
    print(f"   Posts: {total_posts_collected}")
    print(f"   Comments: {total_comments_collected}")
    print(f"   Duration: {duration/60:.1f} minutes")
    print("=" * 70)
    print(f"\n📁 Data saved in: {CONFIG['data_folder']}/")
    print(f"📁 Backups saved in: {CONFIG['backup_folder']}/")
    print(f"📁 Logs saved in: {CONFIG['log_folder']}/")
    print("=" * 70)
    
    # Save summary report
    summary_path = "collection_summary.txt"
    with open(summary_path, 'w', encoding='utf-8') as f:
        f.write("NOMOPHOBIA RESEARCH - COLLECTION SUMMARY\n")
        f.write("=" * 70 + "\n\n")
        f.write(f"Collection Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"Duration: {duration/60:.1f} minutes\n\n")
        
        for subreddit, posts in all_data.items():
            f.write(f"\nr/{subreddit}:\n")
            f.write(f"  Posts: {len(posts)}\n")
            f.write(f"  Comments: {sum(len(p['comments']) for p in posts)}\n")
        
        f.write(f"\nTOTAL:\n")
        f.write(f"  Posts: {total_posts_collected}\n")
        f.write(f"  Comments: {total_comments_collected}\n")
    
    print(f"\n📄 Summary saved to: {summary_path}")
    print("\n✅ All done! You can now proceed to data analysis.")
    print("=" * 70 + "\n")

if __name__ == "__main__":
    main()