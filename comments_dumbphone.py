"""
Fix script to add comments to dumbphones posts
"""

import json
import requests
import time

# Your existing dumbphones posts
INPUT_FILE = "data/dumbphones_data.json"
OUTPUT_FILE = "data/dumbphones_data_fixed.json"

COMMENT_URL = "https://api.pullpush.io/reddit/search/comment/"

def get_comments_for_post(post_id, max_comments=50):
    """Get comments for a post"""
    
    params = {
        'link_id': post_id,
        'size': max_comments,
        'sort': 'desc'
    }
    
    try:
        response = requests.get(COMMENT_URL, params=params, timeout=30)
        
        if response.status_code != 200:
            print(f"   ⚠️ API status {response.status_code}")
            return []
        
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
        print(f"   ❌ Error: {e}")
        return []

def main():
    print("\n" + "="*70)
    print("FIXING DUMBPHONES COMMENTS")
    print("="*70)
    
    # Load existing posts
    print(f"\nLoading: {INPUT_FILE}")
    
    try:
        with open(INPUT_FILE, 'r', encoding='utf-8') as f:
            posts = json.load(f)
    except Exception as e:
        print(f"❌ Error loading file: {e}")
        return
    
    print(f"✅ Loaded {len(posts)} posts")
    
    # Check if comments already exist
    has_comments = any(len(p.get('comments', [])) > 0 for p in posts)
    
    if has_comments:
        print("\n⚠️ Some posts already have comments!")
        print("This script will ADD/UPDATE comments for all posts.")
        response = input("Continue? (y/n): ")
        if response.lower() != 'y':
            print("Cancelled.")
            return
    
    print("\n🔍 Collecting comments for posts...")
    print("This will take ~10 minutes for 600 posts")
    print("-" * 70)
    
    total_comments = 0
    posts_with_comments = 0
    
    for i, post in enumerate(posts):
        post_id = post.get('post_id', '')
        num_comments = post.get('num_comments', 0)
        
        # Skip if post has no comments
        if num_comments == 0:
            post['comments'] = []
            continue
        
        # Get comments
        comments = get_comments_for_post(post_id, max_comments=50)
        post['comments'] = comments
        
        if comments:
            total_comments += len(comments)
            posts_with_comments += 1
        
        # Progress
        if (i + 1) % 50 == 0:
            print(f"   [{i+1}/{len(posts)}] Comments collected: {total_comments}")
        
        # Save progress every 100 posts
        if (i + 1) % 100 == 0:
            with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
                json.dump(posts, f, ensure_ascii=False, indent=2)
            print(f"   💾 Progress saved")
        
        time.sleep(0.5)  # Be nice to API
    
    # Final save
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(posts, f, ensure_ascii=False, indent=2)
    
    print("\n" + "="*70)
    print("✅ COMPLETE!")
    print("="*70)
    print(f"Posts processed: {len(posts)}")
    print(f"Posts with comments: {posts_with_comments}")
    print(f"Total comments collected: {total_comments}")
    print(f"Avg comments/post: {total_comments/posts_with_comments if posts_with_comments > 0 else 0:.1f}")
    print(f"\n💾 Saved to: {OUTPUT_FILE}")
    print("="*70)
    
    # Backup instruction
    print("\nNext steps:")
    print("1. Check the output file")
    print("2. If it looks good, replace original:")
    print(f"   Rename {OUTPUT_FILE} to {INPUT_FILE}")
    print("3. Re-run cleaning script")

if __name__ == "__main__":
    main()