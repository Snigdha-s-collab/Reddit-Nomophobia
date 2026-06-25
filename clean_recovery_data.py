"""
Enhanced Cleaning for Recovery Subreddits
Removes irrelevant posts and ensures nomophobia-focus
"""

import json
import re
import os
from datetime import datetime

# ============================================================================
# CONFIGURATION
# ============================================================================

CONFIG = {
    # Input files (recovery subreddits)
    'input_files': [
        'data/productivity_data.json',
        'data/getdisciplined_data.json',
        'data/selfimprovement_data.json'
    ],
    # Output folders
    'cleaned_folder': 'cleaned_data',
    'reports_folder': 'cleaning_reports',
    
    # ENHANCED: Nomophobia relevance checking
    'enforce_nomophobia_relevance': True,
    'min_keyword_matches': 1,  # Post must have at least 1 keyword match
    
    # Nomophobia-related keywords (must contain at least one)
    'nomophobia_keywords': [
        # Core phone/device terms
        'phone', 'smartphone', 'mobile', 'iphone', 'android', 'cell',
        'dumbphone', 'flip phone', 'feature phone', 'nokia',
        
        # Digital/screen terms
        'digital', 'screen', 'device', 'technology', 'gadget',
        'screen time', 'screentime', 'tech',
        
        # Internet/connectivity
        'internet', 'online', 'wifi', 'connectivity', 'connected',
        'disconnect', 'offline',
        
        # Social media platforms
        'social media', 'instagram', 'facebook', 'twitter', 'tiktok',
        'youtube', 'reddit', 'snapchat', 'whatsapp', 'linkedin',
        
        # Addiction/dependence
        'addiction', 'addicted', 'dependent', 'dependence', 'nomophobia',
        'compulsive', 'obsessive', 'overuse', 'excessive use',
        
        # Behaviors
        'checking', 'scroll', 'scrolling', 'doomscrolling', 'doom scrolling',
        'notification', 'notifications', 'app', 'apps',
        'binge', 'distracted', 'distraction',
        
        # Recovery/reduction
        'detox', 'digital detox', 'phone detox', 'digital minimalism',
        'reduce phone', 'limit phone', 'quit social media', 'delete app',
        'screen free', 'phone free', 'no phone', 'without phone',
        'app blocker', 'screen limit', 'time limit', 'usage limit',
        'grayscale', 'do not disturb', 'airplane mode',
        'fomo', 'fear of missing out',
    ],
    
    # Cleaning settings
    'min_post_length': 20,
    'min_comment_length': 10,
    'remove_urls': True,
    'remove_special_chars': True,
    'remove_duplicates': True,
    'language': 'english',
    
    # What to remove
    'deleted_markers': ['[deleted]', '[removed]', '[removed by Reddit]'],
    'bot_authors': ['AutoModerator', 'bot', 'Bot'],
}

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def create_folders():
    """Create output folders"""
    for folder in [CONFIG['cleaned_folder'], CONFIG['reports_folder']]:
        if not os.path.exists(folder):
            os.makedirs(folder)
            print(f"✅ Created folder: {folder}/")

def is_deleted(text):
    """Check if deleted/removed"""
    if not text or text.strip() == '':
        return True
    for marker in CONFIG['deleted_markers']:
        if text.strip() == marker:
            return True
    return False

def is_bot(author):
    """Check if bot"""
    if not author:
        return False
    author_lower = str(author).lower()
    for bot_name in CONFIG['bot_authors']:
        if bot_name.lower() in author_lower:
            return True
    return False

def count_keyword_matches(text):
    """Count how many nomophobia keywords appear in text"""
    if not text:
        return 0
    
    text_lower = text.lower()
    matches = 0
    matched_keywords = []
    
    for keyword in CONFIG['nomophobia_keywords']:
        if keyword.lower() in text_lower:
            matches += 1
            matched_keywords.append(keyword)
    
    return matches, matched_keywords

def is_nomophobia_relevant(title, text):
    """Enhanced check: Is this post truly about nomophobia/digital dependence?"""
    
    if not CONFIG['enforce_nomophobia_relevance']:
        return True, []
    
    # Combine title and text
    combined = f"{title} {text}".lower()
    
    # Count keyword matches
    matches, matched_keywords = count_keyword_matches(combined)
    
    # Must have at least min_keyword_matches
    is_relevant = matches >= CONFIG['min_keyword_matches']
    
    return is_relevant, matched_keywords

def clean_text(text):
    """Clean text"""
    if not text:
        return ""
    
    text = str(text)
    
    # Remove URLs
    if CONFIG['remove_urls']:
        text = re.sub(r'http\S+|www\.\S+', '', text)
        text = re.sub(r'https?://\S+', '', text)
    
    # Remove Reddit formatting
    text = re.sub(r'\[removed\]|\[deleted\]', '', text)
    text = re.sub(r'&amp;', '&', text)
    text = re.sub(r'&lt;', '<', text)
    text = re.sub(r'&gt;', '>', text)
    text = re.sub(r'&nbsp;', ' ', text)
    
    # Remove special characters
    if CONFIG['remove_special_chars']:
        text = re.sub(r'[^a-zA-Z0-9\s.,!?\'\"-:;()]', ' ', text)
    
    # Remove excessive whitespace
    text = re.sub(r'\s+', ' ', text)
    text = text.strip()
    
    return text

def is_english(text):
    """Basic English check"""
    if not text:
        return False
    
    ascii_chars = sum(1 for c in text if ord(c) < 128)
    total_chars = len(text)
    
    if total_chars == 0:
        return False
    
    return (ascii_chars / total_chars) > 0.9

def combine_title_text(title, text):
    """Combine title and text"""
    title = str(title) if title else ""
    text = str(text) if text else ""
    
    if not text or text == title:
        return title
    
    return f"{title}. {text}"

# ============================================================================
# CLEANING FUNCTIONS
# ============================================================================

def clean_post(post):
    """Clean a single post with enhanced relevance checking"""
    
    post_id = post.get('post_id', '')
    title = post.get('title', '')
    text = post.get('text', '')
    author = post.get('author', '')
    subreddit = post.get('subreddit', '')
    
    remove_reasons = []
    
    # Check deleted/removed
    if is_deleted(text) and is_deleted(title):
        remove_reasons.append('deleted')
    
    # Check bot
    if is_bot(author):
        remove_reasons.append('bot')
    
    # Clean text
    title_clean = clean_text(title)
    text_clean = clean_text(text)
    combined_text = combine_title_text(title_clean, text_clean)
    
    # ENHANCED: Check nomophobia relevance
    is_relevant, matched_keywords = is_nomophobia_relevant(title, text)
    
    if not is_relevant:
        remove_reasons.append('not_nomophobia_relevant')
    
    # Check length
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
        
        if is_deleted(comment_text):
            comments_removed += 1
            continue
        
        if is_bot(comment_author):
            comments_removed += 1
            continue
        
        comment_clean = clean_text(comment_text)
        
        if len(comment_clean) < CONFIG['min_comment_length']:
            comments_removed += 1
            continue
        
        if CONFIG['language'] == 'english' and not is_english(comment_clean):
            comments_removed += 1
            continue
        
        cleaned_comments.append({
            'comment_id': comment.get('comment_id', ''),
            'author': comment_author,
            'text_original': comment_text,
            'text_cleaned': comment_clean,
            'score': comment.get('score', 0),
            'created_utc': comment.get('created_utc', 0)
        })
    
    # Create cleaned post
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
        
        # Nomophobia relevance
        'matched_keywords': matched_keywords,
        'keyword_match_count': len(matched_keywords),
        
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
    """Clean one subreddit file"""
    
    filename = os.path.basename(filepath)
    subreddit_name = filename.replace('_data.json', '')
    
    print(f"\n{'='*70}")
    print(f"CLEANING: r/{subreddit_name}")
    print(f"{'='*70}")
    
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            posts = json.load(f)
    except FileNotFoundError:
        print(f"❌ File not found: {filepath}")
        return None
    except Exception as e:
        print(f"❌ Error loading: {e}")
        return None
    
    print(f"📂 Loaded {len(posts)} posts")
    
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
        'removed_irrelevant': 0,  # NEW
        'original_comments': 0,
        'comments_kept': 0,
        'comments_removed': 0,
    }
    
    for i, post in enumerate(posts):
        cleaned_post = clean_post(post)
        
        stats['original_comments'] += cleaned_post['num_comments_original']
        stats['comments_kept'] += cleaned_post['num_comments_cleaned']
        stats['comments_removed'] += cleaned_post['comments_removed']
        
        if cleaned_post['removed']:
            removed_posts.append(cleaned_post)
            stats['posts_removed'] += 1
            
            for reason in cleaned_post['remove_reasons']:
                if reason == 'deleted':
                    stats['removed_deleted'] += 1
                elif reason == 'bot':
                    stats['removed_bot'] += 1
                elif reason == 'too_short':
                    stats['removed_short'] += 1
                elif reason == 'non_english':
                    stats['removed_non_english'] += 1
                elif reason == 'not_nomophobia_relevant':
                    stats['removed_irrelevant'] += 1
        else:
            cleaned_posts.append(cleaned_post)
            stats['posts_kept'] += 1
        
        if (i + 1) % 50 == 0:
            print(f"   Processed {i+1}/{len(posts)} posts...")
    
    print(f"\n✅ Cleaning complete!")
    print(f"   Posts kept: {stats['posts_kept']}")
    print(f"   Posts removed: {stats['posts_removed']}")
    print(f"     - Irrelevant (no keywords): {stats['removed_irrelevant']}")
    print(f"     - Deleted: {stats['removed_deleted']}")
    print(f"     - Too short: {stats['removed_short']}")
    print(f"   Comments kept: {stats['comments_kept']}")
    print(f"   Comments removed: {stats['comments_removed']}")
    
    # Remove duplicates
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
            print(f"   Removed {duplicates} duplicates")
            cleaned_posts = unique_posts
            stats['posts_kept'] = len(cleaned_posts)
    
    # Save cleaned data
    output_file = os.path.join(CONFIG['cleaned_folder'], f"{subreddit_name}_cleaned.json")
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(cleaned_posts, f, ensure_ascii=False, indent=2)
    
    print(f"💾 Saved to: {output_file}")
    
    # Save removed posts
    removed_file = os.path.join(CONFIG['cleaned_folder'], f"{subreddit_name}_removed.json")
    with open(removed_file, 'w', encoding='utf-8') as f:
        json.dump(removed_posts, f, ensure_ascii=False, indent=2)
    
    print(f"💾 Removed posts: {removed_file}")
    
    stats['subreddit'] = subreddit_name
    return stats

# ============================================================================
# REPORTING
# ============================================================================

def create_cleaning_report(all_stats):
    """Create cleaning report"""
    
    report_file = os.path.join(CONFIG['reports_folder'], 'recovery_cleaning_report.txt')
    
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write("="*70 + "\n")
        f.write("RECOVERY SUBREDDITS - CLEANING REPORT\n")
        f.write("="*70 + "\n")
        f.write(f"\nDate: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"\nNomophobia Relevance Enforcement: {CONFIG['enforce_nomophobia_relevance']}\n")
        f.write(f"Min Keyword Matches Required: {CONFIG['min_keyword_matches']}\n")
        f.write(f"\nSubreddits cleaned: {len(all_stats)}\n")
        
        for stats in all_stats:
            f.write(f"\n{'-'*70}\n")
            f.write(f"r/{stats['subreddit']}\n")
            f.write(f"{'-'*70}\n")
            f.write(f"Total posts: {stats['total_posts']}\n")
            f.write(f"Posts kept: {stats['posts_kept']} ({stats['posts_kept']/stats['total_posts']*100:.1f}%)\n")
            f.write(f"Posts removed: {stats['posts_removed']} ({stats['posts_removed']/stats['total_posts']*100:.1f}%)\n")
            f.write(f"\nRemoval reasons:\n")
            f.write(f"  - Not nomophobia-relevant: {stats['removed_irrelevant']}\n")
            f.write(f"  - Deleted/removed: {stats['removed_deleted']}\n")
            f.write(f"  - Bot posts: {stats['removed_bot']}\n")
            f.write(f"  - Too short: {stats['removed_short']}\n")
            f.write(f"  - Non-English: {stats['removed_non_english']}\n")
            f.write(f"\nComments:\n")
            f.write(f"  - Original: {stats['original_comments']}\n")
            f.write(f"  - Kept: {stats['comments_kept']}\n")
            f.write(f"  - Removed: {stats['comments_removed']}\n")
        
        # Totals
        total_original = sum(s['total_posts'] for s in all_stats)
        total_kept = sum(s['posts_kept'] for s in all_stats)
        total_removed = sum(s['posts_removed'] for s in all_stats)
        total_irrelevant = sum(s['removed_irrelevant'] for s in all_stats)
        total_comments_kept = sum(s['comments_kept'] for s in all_stats)
        
        f.write(f"\n{'='*70}\n")
        f.write("OVERALL SUMMARY\n")
        f.write(f"{'='*70}\n")
        f.write(f"Total posts collected: {total_original}\n")
        f.write(f"Total posts kept: {total_kept} ({total_kept/total_original*100:.1f}%)\n")
        f.write(f"Total removed: {total_removed}\n")
        f.write(f"  - Irrelevant: {total_irrelevant} ({total_irrelevant/total_original*100:.1f}%)\n")
        f.write(f"Total comments kept: {total_comments_kept}\n")
        f.write(f"\n{'='*70}\n")
    
    print(f"\n📄 Report: {report_file}")
    return report_file

# ============================================================================
# MAIN EXECUTION
# ============================================================================

def main():
    """Main cleaning pipeline"""
    
    print("\n" + "="*70)
    print("RECOVERY SUBREDDITS - ENHANCED CLEANING")
    print("="*70)
    
    create_folders()
    
    print(f"\nCleaning Settings:")
    print(f"  Nomophobia relevance check: {CONFIG['enforce_nomophobia_relevance']}")
    print(f"  Min keyword matches: {CONFIG['min_keyword_matches']}")
    print(f"  Keywords tracked: {len(CONFIG['nomophobia_keywords'])}")
    print(f"  Min post length: {CONFIG['min_post_length']} chars")
    print(f"  Min comment length: {CONFIG['min_comment_length']} chars")
    
    print(f"\nFiles to clean:")
    missing = []
    for filepath in CONFIG['input_files']:
        if os.path.exists(filepath):
            print(f"  ✅ {filepath}")
        else:
            print(f"  ❌ {filepath} - NOT FOUND")
            missing.append(filepath)
    
    if missing:
        print(f"\n⚠️  {len(missing)} file(s) missing")
        response = input("Continue? (y/n): ")
        if response.lower() != 'y':
            return
    
    print("\n" + "="*70)
    input("Press ENTER to start cleaning...")
    print("="*70)
    
    all_stats = []
    
    for filepath in CONFIG['input_files']:
        if not os.path.exists(filepath):
            continue
        
        stats = clean_subreddit_data(filepath)
        if stats:
            all_stats.append(stats)
    
    if all_stats:
        report_file = create_cleaning_report(all_stats)
        
        print("\n" + "="*70)
        print("🎉 CLEANING COMPLETE!")
        print("="*70)
        
        total_kept = sum(s['posts_kept'] for s in all_stats)
        total_comments = sum(s['comments_kept'] for s in all_stats)
        total_irrelevant = sum(s['removed_irrelevant'] for s in all_stats)
        
        print(f"\nFinal clean dataset:")
        print(f"  Posts: {total_kept}")
        print(f"  Comments: {total_comments}")
        print(f"  Removed as irrelevant: {total_irrelevant}")
        print(f"\nCleaned files: {CONFIG['cleaned_folder']}/")
        print(f"Report: {report_file}")
        print("="*70)
        
        print("\n✅ Ready for NLP analysis!")
    else:
        print("\n❌ No data cleaned")

if __name__ == "__main__":
    main()