"""
Reddit Data Cleaning Pipeline for Nomophobia Research
Cleans posts and comments from all collected subreddits
"""

import json
import re
import os
from datetime import datetime

# ============================================================================
# CONFIGURATION
# ============================================================================

CONFIG = {
    # Input files (your collected data)
    'input_files': [
        'data/nosurf_data.json',
        'data/digitalminimalism_data.json',
        'data/dumbphones_data.json',
        'data/StopGaming_data.json'
    ],
    
    # Output folders
    'cleaned_folder': 'cleaned_data',
    'reports_folder': 'cleaning_reports',
    
    # Cleaning settings
    'min_post_length': 20,          # Minimum characters in post text
    'min_comment_length': 10,       # Minimum characters in comment
    'remove_urls': True,
    'remove_special_chars': True,
    'remove_duplicates': True,
    'language': 'english',          # Keep only English (basic check)
    
    # What to remove
    'deleted_markers': ['[deleted]', '[removed]', '[removed by Reddit]'],
    'bot_authors': ['AutoModerator', 'bot', 'Bot'],
}

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def create_folders():
    """Create output folders if they don't exist"""
    for folder in [CONFIG['cleaned_folder'], CONFIG['reports_folder']]:
        if not os.path.exists(folder):
            os.makedirs(folder)
            print(f"✅ Created folder: {folder}/")

def is_deleted(text):
    """Check if text is deleted/removed"""
    if not text or text.strip() == '':
        return True
    for marker in CONFIG['deleted_markers']:
        if text.strip() == marker:
            return True
    return False

def is_bot(author):
    """Check if author is a bot"""
    if not author:
        return False
    author_lower = str(author).lower()
    for bot_name in CONFIG['bot_authors']:
        if bot_name.lower() in author_lower:
            return True
    return False

def clean_text(text):
    """Clean individual text string"""
    if not text:
        return ""
    
    # Convert to string
    text = str(text)
    
    # Remove URLs
    if CONFIG['remove_urls']:
        text = re.sub(r'http\S+|www\.\S+', '', text)
        text = re.sub(r'https?://\S+', '', text)
    
    # Remove Reddit-specific formatting
    text = re.sub(r'\[removed\]|\[deleted\]', '', text)
    text = re.sub(r'&amp;', '&', text)
    text = re.sub(r'&lt;', '<', text)
    text = re.sub(r'&gt;', '>', text)
    text = re.sub(r'&nbsp;', ' ', text)
    
    # Remove special characters (keep letters, numbers, basic punctuation)
    if CONFIG['remove_special_chars']:
        # Keep: letters, numbers, spaces, basic punctuation (.,!?'"-:;)
        text = re.sub(r'[^a-zA-Z0-9\s.,!?\'\"-:;()]', ' ', text)
    
    # Remove excessive whitespace
    text = re.sub(r'\s+', ' ', text)
    
    # Remove leading/trailing whitespace
    text = text.strip()
    
    return text

def is_english(text):
    """Basic check if text is English (not perfect but good enough)"""
    if not text:
        return False
    
    # Simple heuristic: check if most characters are ASCII
    ascii_chars = sum(1 for c in text if ord(c) < 128)
    total_chars = len(text)
    
    if total_chars == 0:
        return False
    
    # If >90% ASCII, probably English
    return (ascii_chars / total_chars) > 0.9

def combine_title_text(title, text):
    """Combine post title and text into one field"""
    title = str(title) if title else ""
    text = str(text) if text else ""
    
    # If text is empty or same as title, just use title
    if not text or text == title:
        return title
    
    # Otherwise combine with separator
    return f"{title}. {text}"

# ============================================================================
# CLEANING FUNCTIONS
# ============================================================================

def clean_post(post):
    """Clean a single post and its comments"""
    
    # Extract data
    post_id = post.get('post_id', '')
    title = post.get('title', '')
    text = post.get('text', '')
    author = post.get('author', '')
    subreddit = post.get('subreddit', '')
    
    # Check if post should be removed
    remove_reasons = []
    
    # Check deleted/removed
    if is_deleted(text) and is_deleted(title):
        remove_reasons.append('deleted')
    
    # Check bot
    if is_bot(author):
        remove_reasons.append('bot')
    
    # Clean title and text
    title_clean = clean_text(title)
    text_clean = clean_text(text)
    
    # Combine title + text
    combined_text = combine_title_text(title_clean, text_clean)
    
    # Check minimum length
    if len(combined_text) < CONFIG['min_post_length']:
        remove_reasons.append('too_short')
    
    # Check language
    if CONFIG['language'] == 'english' and not is_english(combined_text):
        remove_reasons.append('non_english')
    
    # Clean comments
    original_comments = post.get('comments', [])
    cleaned_comments = []
    comments_removed = 0
    
    for comment in original_comments:
        comment_text = comment.get('text', '')
        comment_author = comment.get('author', '')
        
        # Skip deleted/bot comments
        if is_deleted(comment_text):
            comments_removed += 1
            continue
        
        if is_bot(comment_author):
            comments_removed += 1
            continue
        
        # Clean comment text
        comment_clean = clean_text(comment_text)
        
        # Check length
        if len(comment_clean) < CONFIG['min_comment_length']:
            comments_removed += 1
            continue
        
        # Check language
        if CONFIG['language'] == 'english' and not is_english(comment_clean):
            comments_removed += 1
            continue
        
        # Keep cleaned comment
        cleaned_comments.append({
            'comment_id': comment.get('comment_id', ''),
            'author': comment_author,
            'text_original': comment_text,
            'text_cleaned': comment_clean,
            'score': comment.get('score', 0),
            'created_utc': comment.get('created_utc', 0)
        })
    
    # Create cleaned post object
    cleaned_post = {
        # Original data
        'post_id': post_id,
        'subreddit': subreddit,
        'author': author,
        'score': post.get('score', 0),
        'upvote_ratio': post.get('upvote_ratio', 0),
        'num_comments_original': post.get('num_comments', 0),
        'created_utc': post.get('created_utc', 0),
        'created_date': post.get('created_date', ''),
        'url': post.get('url', ''),
        
        # Original text
        'title_original': title,
        'text_original': text,
        
        # Cleaned text
        'title_cleaned': title_clean,
        'text_cleaned': text_clean,
        'combined_text': combined_text,
        
        # Comments
        'comments': cleaned_comments,
        'num_comments_cleaned': len(cleaned_comments),
        'comments_removed': comments_removed,
        
        # Metadata
        'removed': len(remove_reasons) > 0,
        'remove_reasons': remove_reasons,
        'text_length': len(combined_text)
    }
    
    return cleaned_post

def clean_subreddit_data(filepath):
    """Clean all posts from one subreddit file"""
    
    # Get subreddit name from filename
    filename = os.path.basename(filepath)
    subreddit_name = filename.replace('_data.json', '')
    
    print(f"\n{'='*70}")
    print(f"CLEANING: r/{subreddit_name}")
    print(f"{'='*70}")
    
    # Load data
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            posts = json.load(f)
    except FileNotFoundError:
        print(f"❌ File not found: {filepath}")
        return None
    except Exception as e:
        print(f"❌ Error loading file: {e}")
        return None
    
    print(f"📂 Loaded {len(posts)} posts")
    
    # Clean each post
    cleaned_posts = []
    removed_posts = []
    
    stats = {
        'total_posts': len(posts),
        'posts_kept': 0,
        'posts_removed': 0,
        'removed_deleted': 0,
        'removed_bot': 0,
        'removed_short': 0,
        'removed_non_english': 0,
        'original_comments': 0,
        'comments_kept': 0,
        'comments_removed': 0,
    }
    
    for i, post in enumerate(posts):
        cleaned_post = clean_post(post)
        
        # Track stats
        stats['original_comments'] += cleaned_post['num_comments_original']
        stats['comments_kept'] += cleaned_post['num_comments_cleaned']
        stats['comments_removed'] += cleaned_post['comments_removed']
        
        # Separate kept vs removed posts
        if cleaned_post['removed']:
            removed_posts.append(cleaned_post)
            stats['posts_removed'] += 1
            
            # Count removal reasons
            for reason in cleaned_post['remove_reasons']:
                if reason == 'deleted':
                    stats['removed_deleted'] += 1
                elif reason == 'bot':
                    stats['removed_bot'] += 1
                elif reason == 'too_short':
                    stats['removed_short'] += 1
                elif reason == 'non_english':
                    stats['removed_non_english'] += 1
        else:
            cleaned_posts.append(cleaned_post)
            stats['posts_kept'] += 1
        
        # Progress indicator
        if (i + 1) % 100 == 0:
            print(f"   Processed {i+1}/{len(posts)} posts...")
    
    print(f"\n✅ Cleaning complete!")
    print(f"   Posts kept: {stats['posts_kept']}")
    print(f"   Posts removed: {stats['posts_removed']}")
    print(f"   Comments kept: {stats['comments_kept']}")
    print(f"   Comments removed: {stats['comments_removed']}")
    
    # Remove duplicates (based on post_id)
    if CONFIG['remove_duplicates']:
        seen_ids = set()
        unique_posts = []
        duplicates = 0
        
        for post in cleaned_posts:
            if post['post_id'] not in seen_ids:
                seen_ids.add(post['post_id'])
                unique_posts.append(post)
            else:
                duplicates += 1
        
        if duplicates > 0:
            print(f"   Removed {duplicates} duplicate posts")
            cleaned_posts = unique_posts
            stats['posts_kept'] = len(cleaned_posts)
    
    # Save cleaned data
    output_file = os.path.join(CONFIG['cleaned_folder'], f"{subreddit_name}_cleaned.json")
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(cleaned_posts, f, ensure_ascii=False, indent=2)
    
    print(f"💾 Saved to: {output_file}")
    
    # Save removed posts (for review)
    removed_file = os.path.join(CONFIG['cleaned_folder'], f"{subreddit_name}_removed.json")
    with open(removed_file, 'w', encoding='utf-8') as f:
        json.dump(removed_posts, f, ensure_ascii=False, indent=2)
    
    print(f"💾 Removed posts saved to: {removed_file}")
    
    # Return stats
    stats['subreddit'] = subreddit_name
    return stats

# ============================================================================
# REPORTING
# ============================================================================

def create_cleaning_report(all_stats):
    """Create a summary report of the cleaning process"""
    
    report_file = os.path.join(CONFIG['reports_folder'], 'cleaning_report.txt')
    
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write("="*70 + "\n")
        f.write("REDDIT DATA CLEANING REPORT\n")
        f.write("="*70 + "\n")
        f.write(f"\nDate: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"\nSubreddits cleaned: {len(all_stats)}\n")
        
        # Summary for each subreddit
        for stats in all_stats:
            f.write(f"\n{'-'*70}\n")
            f.write(f"r/{stats['subreddit']}\n")
            f.write(f"{'-'*70}\n")
            f.write(f"Total posts collected: {stats['total_posts']}\n")
            f.write(f"Posts kept: {stats['posts_kept']} ({stats['posts_kept']/stats['total_posts']*100:.1f}%)\n")
            f.write(f"Posts removed: {stats['posts_removed']} ({stats['posts_removed']/stats['total_posts']*100:.1f}%)\n")
            f.write(f"\nRemoval reasons:\n")
            f.write(f"  - Deleted/removed: {stats['removed_deleted']}\n")
            f.write(f"  - Bot posts: {stats['removed_bot']}\n")
            f.write(f"  - Too short: {stats['removed_short']}\n")
            f.write(f"  - Non-English: {stats['removed_non_english']}\n")
            f.write(f"\nComments:\n")
            f.write(f"  - Original: {stats['original_comments']}\n")
            f.write(f"  - Kept: {stats['comments_kept']} ({stats['comments_kept']/stats['original_comments']*100 if stats['original_comments'] > 0 else 0:.1f}%)\n")
            f.write(f"  - Removed: {stats['comments_removed']}\n")
        
        # Overall totals
        total_posts_original = sum(s['total_posts'] for s in all_stats)
        total_posts_kept = sum(s['posts_kept'] for s in all_stats)
        total_posts_removed = sum(s['posts_removed'] for s in all_stats)
        total_comments_kept = sum(s['comments_kept'] for s in all_stats)
        total_comments_removed = sum(s['comments_removed'] for s in all_stats)
        
        f.write(f"\n{'='*70}\n")
        f.write("OVERALL SUMMARY\n")
        f.write(f"{'='*70}\n")
        f.write(f"Total posts collected: {total_posts_original}\n")
        f.write(f"Total posts kept: {total_posts_kept} ({total_posts_kept/total_posts_original*100:.1f}%)\n")
        f.write(f"Total posts removed: {total_posts_removed}\n")
        f.write(f"Total comments kept: {total_comments_kept}\n")
        f.write(f"Total comments removed: {total_comments_removed}\n")
        f.write(f"\n{'='*70}\n")
    
    print(f"\n📄 Cleaning report saved: {report_file}")
    
    return report_file

# ============================================================================
# MAIN EXECUTION
# ============================================================================

def main():
    """Main cleaning pipeline"""
    
    print("\n" + "="*70)
    print("REDDIT DATA CLEANING PIPELINE")
    print("="*70)
    
    # Create output folders
    create_folders()
    
    # Display settings
    print(f"\nCleaning Settings:")
    print(f"  Min post length: {CONFIG['min_post_length']} characters")
    print(f"  Min comment length: {CONFIG['min_comment_length']} characters")
    print(f"  Remove URLs: {CONFIG['remove_urls']}")
    print(f"  Remove special characters: {CONFIG['remove_special_chars']}")
    print(f"  Language filter: {CONFIG['language']}")
    
    # Confirm files exist
    print(f"\nFiles to clean:")
    missing_files = []
    for filepath in CONFIG['input_files']:
        if os.path.exists(filepath):
            print(f"  ✅ {filepath}")
        else:
            print(f"  ❌ {filepath} - NOT FOUND")
            missing_files.append(filepath)
    
    if missing_files:
        print(f"\n⚠️  Warning: {len(missing_files)} file(s) not found")
        response = input("Continue with available files? (y/n): ")
        if response.lower() != 'y':
            print("Cleaning cancelled.")
            return
    
    # Start cleaning
    print("\n" + "="*70)
    input("Press ENTER to start cleaning... (Ctrl+C to cancel)")
    print("="*70)
    
    # Clean each subreddit
    all_stats = []
    
    for filepath in CONFIG['input_files']:
        if not os.path.exists(filepath):
            continue
        
        stats = clean_subreddit_data(filepath)
        if stats:
            all_stats.append(stats)
    
    # Create report
    if all_stats:
        report_file = create_cleaning_report(all_stats)
        
        # Display summary
        print("\n" + "="*70)
        print("🎉 CLEANING COMPLETE!")
        print("="*70)
        
        total_kept = sum(s['posts_kept'] for s in all_stats)
        total_comments = sum(s['comments_kept'] for s in all_stats)
        
        print(f"\nFinal clean dataset:")
        print(f"  Posts: {total_kept}")
        print(f"  Comments: {total_comments}")
        print(f"\nCleaned files in: {CONFIG['cleaned_folder']}/")
        print(f"Report: {report_file}")
        print("="*70)
        
        print("\n✅ Ready for NLP analysis!")
    else:
        print("\n❌ No data was cleaned. Check your input files.")

if __name__ == "__main__":
    main()