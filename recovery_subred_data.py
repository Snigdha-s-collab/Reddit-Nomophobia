"""
Nomophobia Research - Recovery Subreddits Collection
Collects ONLY nomophobia/digital-related posts from recovery communities
Uses keyword filtering to ensure relevance
"""

import requests
import json
import time
import os
from datetime import datetime

# ============================================================================
# CONFIGURATION
# ============================================================================

CONFIG = {
    # Subreddits to collect
    'subreddits': {
        'productivity': 300,
        'getdisciplined': 300,
        'selfimprovement': 300
    },
    
    # NOMOPHOBIA-SPECIFIC KEYWORDS (posts must contain at least one)
    'required_keywords': [
        # Phone/device terms
        'phone', 'smartphone', 'mobile', 'iphone', 'android', 'cell phone',
        'dumbphone', 'flip phone', 'feature phone',
        
        # Digital/technology terms
        'digital', 'screen', 'technology', 'device', 'gadget',
        'screen time', 'screentime',
        
        # Internet/online
        'internet', 'online', 'wifi', 'connectivity', 'connected',
        
        # Social media
        'social media', 'instagram', 'facebook', 'twitter', 'tiktok',
        'youtube', 'reddit', 'snapchat', 'whatsapp',
        
        # Addiction/dependence
        'phone addiction', 'digital addiction', 'smartphone addiction',
        'nomophobia', 'phone dependent', 'addicted to phone',
        
        # Behaviors
        'phone checking', 'scroll', 'scrolling', 'doomscrolling',
        'notification', 'app', 'apps',
        
        # Recovery/reduction terms
        'digital detox', 'phone detox', 'digital minimalism',
        'reduce phone', 'quit social media', 'delete app',
        'screen free', 'phone free', 'no phone',
        'app blocker', 'screen limit',
    ],
    
    # Collection settings
    'collect_comments': True,
    'max_comments_per_post': 50,
    'min_post_comments': 1,
    
    # Quality filters
    'min_score': 0,
    'skip_deleted': True,
    'check_both_title_and_text': True,  # Check keywords in title OR text
    
    # Safety settings
    'save_interval': 50,
    'request_delay': 0.5,
    'retry_attempts': 3,
    'max_posts_to_check': 2000,  # Check up to 2000 posts to find 300 relevant ones
    
    # File paths
    'data_folder': 'data',
    'backup_folder': 'backups',
    'log_folder': 'logs',
    
    # Testing
    'test_mode': False,
}

# API endpoints
SUBMISSION_URL = "https://api.pullpush.io/reddit/search/submission/"
COMMENT_URL = "https://api.pullpush.io/reddit/search/comment/"

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def create_folders():
    """Create necessary folders"""
    for folder in [CONFIG['data_folder'], CONFIG['backup_folder'], CONFIG['log_folder']]:
        if not os.path.exists(folder):
            os.makedirs(folder)

def log_message(message):
    """Log to file"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_path = os.path.join(CONFIG['log_folder'], "recovery_collection.txt")
    with open(log_path, 'a', encoding='utf-8') as f:
        f.write(f"[{timestamp}] {message}\n")

def contains_keywords(text):
    """Check if text contains any nomophobia-related keywords"""
    if not text:
        return False
    
    text_lower = text.lower()
    
    for keyword in CONFIG['required_keywords']:
        if keyword.lower() in text_lower:
            return True
    
    return False

def is_nomophobia_relevant(post):
    """Check if post is relevant to nomophobia research"""
    title = post.get('title', '')
    text = post.get('selftext', '')
    
    # Check title
    if contains_keywords(title):
        return True
    
    # Check text if enabled
    if CONFIG['check_both_title_and_text'] and contains_keywords(text):
        return True
    
    return False

def load_existing_data(filepath):
    """Load existing data"""
    if os.path.exists(filepath):
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            print(f"   📂 Found {len(data)} existing posts")
            return data
        except:
            return []
    return []

def save_data(data, filepath, backup=True):
    """Save data with backup"""
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    
    if backup:
        filename = os.path.basename(filepath)
        backup_path = os.path.join(CONFIG['backup_folder'], filename)
        with open(backup_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

def remove_duplicates(posts):
    """Remove duplicates"""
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
    """Collect nomophobia-relevant posts from subreddit"""
    
    if existing_ids is None:
        existing_ids = set()
    
    print(f"\n📥 Collecting nomophobia-related posts from r/{subreddit}...")
    print(f"   Target: {target_count} relevant posts")
    print(f"   (Will check up to {CONFIG['max_posts_to_check']} posts)")
    print("-" * 70)
    
    all_posts = []
    last_timestamp = None
    checked_count = 0
    relevant_count = 0
    skipped_irrelevant = 0
    
    while len(all_posts) < target_count and checked_count < CONFIG['max_posts_to_check']:
        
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
                print(f"   ⚠️  API status {response.status_code}, waiting...")
                time.sleep(5)
                continue
            
            data = response.json()
            posts = data.get('data', [])
            
            if not posts:
                print("   ℹ️  No more posts available")
                break
            
            for post in posts:
                checked_count += 1
                
                if len(all_posts) >= target_count:
                    break
                
                post_id = post.get('id', '')
                
                if post_id in existing_ids:
                    continue
                
                # CHECK IF NOMOPHOBIA-RELEVANT
                if not is_nomophobia_relevant(post):
                    skipped_irrelevant += 1
                    last_timestamp = post.get('created_utc')
                    continue
                
                # Post is relevant!
                relevant_count += 1
                
                num_comments = post.get('num_comments', 0)
                score = post.get('score', 0)
                selftext = post.get('selftext', '')
                
                # Apply other filters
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
            if len(all_posts) > 0:
                relevance_rate = (relevant_count / checked_count * 100) if checked_count > 0 else 0
                print(f"   ✓ Found {len(all_posts)}/{target_count} | Checked {checked_count} posts | Relevance: {relevance_rate:.1f}%")
            
            time.sleep(CONFIG['request_delay'])
            
        except Exception as e:
            print(f"   ❌ Error: {e}")
            log_message(f"Error in r/{subreddit}: {e}")
            time.sleep(3)
            continue
    
    print(f"\n   ✅ Collected {len(all_posts)} nomophobia-relevant posts")
    print(f"   📊 Checked {checked_count} total posts")
    print(f"   ⏭️  Skipped {skipped_irrelevant} irrelevant posts")
    
    return all_posts

def get_comments_for_post(post_id, max_comments):
    """Get comments for a post"""
    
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
    """Collect comments"""
    
    if not CONFIG['collect_comments']:
        return posts
    
    print(f"\n💬 Collecting comments (max {CONFIG['max_comments_per_post']} per post)...")
    print(f"   Processing {len(posts)} posts...")
    print("-" * 70)
    
    total_comments = 0
    
    for i, post in enumerate(posts):
        
        if post['num_comments'] == 0:
            continue
        
        comments = get_comments_for_post(post['post_id'], CONFIG['max_comments_per_post'])
        post['comments'] = comments
        total_comments += len(comments)
        
        if (i + 1) % 10 == 0:
            avg_comments = total_comments / (i + 1) if (i + 1) > 0 else 0
            print(f"   [{i+1}/{len(posts)}] Avg: {avg_comments:.1f} comments/post")
        
        time.sleep(CONFIG['request_delay'])
    
    print(f"\n   ✅ Collected {total_comments} comments")
    return posts

# ============================================================================
# MAIN COLLECTION FUNCTION
# ============================================================================

def collect_subreddit(subreddit, num_posts):
    """Collect from one subreddit"""
    
    filename = f"{subreddit}_data.json"
    filepath = os.path.join(CONFIG['data_folder'], filename)
    
    print("\n" + "=" * 70)
    print(f"COLLECTING: r/{subreddit} (NOMOPHOBIA-FILTERED)")
    print("=" * 70)
    
    existing_data = load_existing_data(filepath)
    existing_ids = {post['post_id'] for post in existing_data}
    posts_needed = num_posts - len(existing_data)
    
    if posts_needed <= 0:
        print(f"✅ Already have {len(existing_data)} posts")
        return existing_data
    
    print(f"   Already have: {len(existing_data)}")
    print(f"   Need: {posts_needed} more")
    
    # Collect posts
    new_posts = get_posts(subreddit, posts_needed, existing_ids)
    
    all_posts = existing_data + new_posts
    all_posts = remove_duplicates(all_posts)
    
    save_data(all_posts, filepath, backup=True)
    print(f"   💾 Posts saved")
    
    # Collect comments
    if CONFIG['collect_comments'] and new_posts:
        all_posts = collect_comments_for_posts(all_posts, subreddit)
        save_data(all_posts, filepath, backup=True)
        print(f"   💾 Comments saved")
    
    # Summary
    total_comments = sum(len(p['comments']) for p in all_posts)
    
    print("\n" + "=" * 70)
    print(f"✅ COMPLETED: r/{subreddit}")
    print("=" * 70)
    print(f"   Posts: {len(all_posts)}")
    print(f"   Comments: {total_comments}")
    print(f"   File: {filepath}")
    print("=" * 70)
    
    log_message(f"r/{subreddit}: {len(all_posts)} posts, {total_comments} comments")
    
    return all_posts

# ============================================================================
# MAIN EXECUTION
# ============================================================================

def main():
    """Main function"""
    
    print("\n" + "=" * 70)
    print("RECOVERY SUBREDDITS - NOMOPHOBIA-SPECIFIC COLLECTION")
    print("=" * 70)
    
    create_folders()
    
    subreddit_config = CONFIG['subreddits'].copy()
    if CONFIG['test_mode']:
        print("\n⚠️  TEST MODE - 5 posts per subreddit")
        subreddit_config = {sub: 5 for sub in subreddit_config.keys()}
    
    print(f"\n📋 Collection Plan:")
    print(f"\nKeyword Filtering: ENABLED")
    print(f"Required keywords: {len(CONFIG['required_keywords'])} nomophobia-related terms")
    print(f"\nSubreddits:")
    for sub, count in subreddit_config.items():
        print(f"   • r/{sub}: {count} nomophobia-relevant posts")
    
    print(f"\nTotal target: {sum(subreddit_config.values())} posts")
    print(f"Max comments/post: {CONFIG['max_comments_per_post']}")
    
    start_time = time.time()
    
    print("\n" + "=" * 70)
    input("Press ENTER to start... (Ctrl+C to cancel)")
    print("=" * 70)
    
    all_data = {}
    
    for subreddit, num_posts in subreddit_config.items():
        try:
            data = collect_subreddit(subreddit, num_posts)
            all_data[subreddit] = data
            
            print("\n⏸️  Waiting 10 seconds...\n")
            time.sleep(10)
            
        except KeyboardInterrupt:
            print("\n\n⚠️  Interrupted!")
            break
        except Exception as e:
            print(f"\n❌ Error: {e}")
            continue
    
    duration = (time.time() - start_time) / 60
    
    print("\n" + "=" * 70)
    print("🎉 COLLECTION COMPLETE!")
    print("=" * 70)
    
    total_posts = sum(len(posts) for posts in all_data.values())
    total_comments = sum(sum(len(p['comments']) for p in posts) for posts in all_data.values())
    
    for subreddit, posts in all_data.items():
        num_posts = len(posts)
        num_comments = sum(len(p['comments']) for p in posts)
        print(f"\nr/{subreddit}:")
        print(f"   Posts: {num_posts}")
        print(f"   Comments: {num_comments}")
    
    print("\n" + "=" * 70)
    print(f"TOTAL:")
    print(f"   Posts: {total_posts}")
    print(f"   Comments: {total_comments}")
    print(f"   Duration: {duration:.1f} minutes")
    print("=" * 70)
    
    # Summary
    summary_path = "recovery_collection_summary.txt"
    with open(summary_path, 'w', encoding='utf-8') as f:
        f.write("RECOVERY SUBREDDITS - NOMOPHOBIA-FILTERED COLLECTION\n")
        f.write("=" * 70 + "\n\n")
        f.write(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"Duration: {duration:.1f} minutes\n\n")
        
        for subreddit, posts in all_data.items():
            f.write(f"r/{subreddit}:\n")
            f.write(f"  Posts: {len(posts)}\n")
            f.write(f"  Comments: {sum(len(p['comments']) for p in posts)}\n\n")
        
        f.write(f"TOTAL: {total_posts} posts, {total_comments} comments\n")
    
    print(f"\n📄 Summary: {summary_path}")
    print("\n✅ Ready for cleaning!")
    print("=" * 70 + "\n")

if __name__ == "__main__":
    main()