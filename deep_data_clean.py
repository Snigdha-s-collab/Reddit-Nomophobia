"""
Deep Data Cleaning for Nomophobia Research - FIXED VERSION
Removes spam, trolls, irrelevant posts - with SMART profanity detection
"""

import json
import re
from pathlib import Path
import pandas as pd
from collections import Counter

def is_spam_or_troll(title, text):
    """
    Detect spam, troll posts, and irrelevant content
    Returns: (is_spam, reason)
    """
    combined = (title + " " + text).lower()
    
    # EXPLICIT SPAM PATTERNS (promotional)
    spam_keywords = [
        'promo code', 'discount code', 'buy now', 'click here', 
        'limited offer', 'free download', 'app store link', 
        'download now', 'check out my app', 'visit my website',
        'affiliate link', 'limited time',
    ]
    
    for keyword in spam_keywords:
        if keyword in combined:
            return True, f"Spam keyword: {keyword}"
    
    # EXPLICIT SEXUAL/TROLL CONTENT (whole words only, not substrings)
    explicit_pattern = r'\b(jerked off|cumming|spunk|masturbat|porn addict)\b'
    if re.search(explicit_pattern, combined):
        return True, "Explicit sexual content"
    
    # EXCESSIVE PROFANITY (whole words, and multiple occurrences)
    profanity_words = re.findall(r'\b(fuck|shit|damn|hell)\b', combined)
    if len(profanity_words) > 3:  # More than 3 curse words = likely troll
        return True, f"Excessive profanity ({len(profanity_words)} instances)"
    
    # PROMOTIONAL POSTS ABOUT APPS
    if re.search(r'(built|created|made|developed|launched)\s+(an?\s+)?(app|tool|extension|website|platform|chrome extension)', combined):
        if any(word in combined for word in ['feedback', 'check out', 'try it', 'beta test', 'download', 'install']):
            # Exception: if they're genuinely discussing tools for nosurf
            if not any(word in combined for word in ['screenzen', 'cold turkey', 'brick', 'opal', 'freedom', 'one sec', 'minimalist phone']):
                return True, "Self-promotion of app/tool"
    
    # CELEBRITY GOSSIP (very specific)
    celebrity_patterns = [
        r'\bmade .+ marry\b',
        r'\bdave mccary\b',
        r'\bemma stone\b',
    ]
    
    for pattern in celebrity_patterns:
        if re.search(pattern, combined):
            return True, "Celebrity gossip"
    
    # EXTREMELY SHORT POSTS (likely low quality)
    if len(combined.strip()) < 20:
        return True, "Too short to be meaningful"
    
    return False, ""

def is_off_topic(title, text):
    """
    Detect posts that are completely off-topic for nomophobia research
    """
    combined = (title + " " + text).lower()
    
    # Check if it has ANY nomophobia-related content first
    nomophobia_keywords = [
        'phone', 'scroll', 'social media', 'instagram', 'tiktok', 'youtube',
        'reddit', 'addiction', 'screen', 'digital', 'internet', 'app',
        'gaming', 'video game', 'smartphone', 'online', 'surf', 'detox',
        'doomscroll', 'facebook', 'twitter', 'snapchat', 'discord',
        'browser', 'computer', 'laptop', 'tablet', 'ipad', 'ios', 'android',
        'technology', 'tech', 'website', 'feed', 'notification'
    ]
    
    has_nomophobia = any(keyword in combined for keyword in nomophobia_keywords)
    
    # If NO nomophobia keywords, check if it's random life stuff
    if not has_nomophobia:
        # These are ONLY off-topic if there's NO digital context
        random_topics = [
            r'\bcat\b.*\bhelp',  # "helped a cat"
            r'\bbirthday\b',
            r'\bconcert\b',
            r'\bcoffee\b.*\bmorning',
        ]
        
        for pattern in random_topics:
            if re.search(pattern, combined):
                return True, "Off-topic without digital context"
    
    # Research surveys (not discussions)
    if re.search(r'(help with|participating in|take my|fill out|complete my).*(survey|research|study|questionnaire)', combined):
        if 'results' not in combined:  # Sharing results is OK
            return True, "Research survey request"
    
    # Pure meta Reddit posts (not about usage)
    meta_pattern = r'\b(karma point|upvote ratio|moderator|subreddit rule)\b'
    if re.search(meta_pattern, combined):
        if not any(word in combined for word in ['addiction', 'quit', 'delete', 'stop']):
            return True, "Meta Reddit discussion"
    
    return False, ""

def is_duplicate_spam(title, all_titles):
    """
    Check if exact title appears multiple times (spam pattern)
    """
    if not title or len(title) < 10:
        return False
    
    count = sum(1 for t in all_titles if t.lower().strip() == title.lower().strip())
    if count > 2:  # Exact same title 3+ times = spam
        return True
    return False

def main():
    print("=" * 70)
    print("DEEP DATA CLEANING - FIXED VERSION")
    print("=" * 70)
    
    DATA_FILES = [
        "cleaned_data/nosurf_cleaned.json",
        "cleaned_data/digitalminimalism_cleaned.json",
        "cleaned_data/dumbphones_cleaned.json",
        "cleaned_data/StopGaming_cleaned.json",
        "cleaned_data/productivity_cleaned.json",
        "cleaned_data/getdisciplined_cleaned.json",
        "cleaned_data/selfimprovement_cleaned.json"
    ]
    
    OUTPUT_DIR = Path("deeply_cleaned_data")
    OUTPUT_DIR.mkdir(exist_ok=True)
    
    all_titles = []
    all_data = []
    
    # First pass: collect all titles
    print("\n📊 STAGE 1: Loading all data...")
    for file_path in DATA_FILES:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        for item in data:
            title = item.get('title_original', '')
            all_titles.append(title)
            all_data.append((file_path, item))
    
    print(f"✅ Loaded {len(all_data)} total posts")
    
    # Second pass: filter
    print("\n🔍 STAGE 2: Detecting spam and irrelevant content...")
    
    removal_stats = {
        'spam': [],
        'off_topic': [],
        'duplicate': [],
        'kept': []
    }
    
    cleaned_data_by_file = {file: [] for file in DATA_FILES}
    
    for file_path, item in all_data:
        title = item.get('title_original', '')
        text = item.get('text_original', '')
        combined_text = item.get('combined_text', '')
        
        # Check if too short
        if len(combined_text) < 50:
            removal_stats['spam'].append({
                'title': title,
                'reason': 'Too short (<50 chars)',
                'file': Path(file_path).stem
            })
            continue
        
        # Check for spam/trolls
        is_spam, spam_reason = is_spam_or_troll(title, text)
        if is_spam:
            removal_stats['spam'].append({
                'title': title,
                'reason': spam_reason,
                'file': Path(file_path).stem
            })
            continue
        
        # Check for off-topic
        is_offtopic, offtopic_reason = is_off_topic(title, text)
        if is_offtopic:
            removal_stats['off_topic'].append({
                'title': title,
                'reason': offtopic_reason,
                'file': Path(file_path).stem
            })
            continue
        
        # Check for duplicates
        if is_duplicate_spam(title, all_titles):
            removal_stats['duplicate'].append({
                'title': title,
                'reason': 'Duplicate title (spam pattern)',
                'file': Path(file_path).stem
            })
            continue
        
        # KEEP THIS POST
        cleaned_data_by_file[file_path].append(item)
        removal_stats['kept'].append({
            'title': title,
            'file': Path(file_path).stem
        })
    
    # STAGE 3: Save cleaned data
    print("\n💾 STAGE 3: Saving cleaned data...")
    
    total_kept = 0
    for file_path, cleaned_items in cleaned_data_by_file.items():
        filename = Path(file_path).stem
        output_path = OUTPUT_DIR / f"{filename}_deep_cleaned.json"
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(cleaned_items, f, indent=2, ensure_ascii=False)
        
        total_kept += len(cleaned_items)
        print(f"   ✅ {filename}: {len(cleaned_items)} posts kept")
    
    # Generate report
    print("\n" + "=" * 70)
    print("CLEANING REPORT")
    print("=" * 70)
    
    print(f"\n📊 SUMMARY:")
    print(f"   Total posts processed: {len(all_data)}")
    print(f"   ✅ Posts kept: {len(removal_stats['kept'])}")
    print(f"   ❌ Spam removed: {len(removal_stats['spam'])}")
    print(f"   ❌ Off-topic removed: {len(removal_stats['off_topic'])}")
    print(f"   ❌ Duplicates removed: {len(removal_stats['duplicate'])}")
    
    total_removed = len(removal_stats['spam']) + len(removal_stats['off_topic']) + len(removal_stats['duplicate'])
    print(f"\n   Total removed: {total_removed}")
    print(f"   Kept percentage: {(len(removal_stats['kept'])/len(all_data)*100):.1f}%")
    
    # Save removal report
    report_path = OUTPUT_DIR / "removal_report.txt"
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write("=" * 70 + "\n")
        f.write("REMOVED POSTS - DETAILED REPORT\n")
        f.write("=" * 70 + "\n\n")
        
        f.write(f"SPAM POSTS REMOVED ({len(removal_stats['spam'])}):\n")
        f.write("-" * 70 + "\n")
        for item in removal_stats['spam']:
            f.write(f"\nTitle: {item['title']}\n")
            f.write(f"Reason: {item['reason']}\n")
            f.write(f"File: {item['file']}\n")
        
        f.write("\n" + "=" * 70 + "\n")
        f.write(f"OFF-TOPIC POSTS REMOVED ({len(removal_stats['off_topic'])}):\n")
        f.write("-" * 70 + "\n")
        for item in removal_stats['off_topic']:
            f.write(f"\nTitle: {item['title']}\n")
            f.write(f"Reason: {item['reason']}\n")
            f.write(f"File: {item['file']}\n")
        
        f.write("\n" + "=" * 70 + "\n")
        f.write(f"DUPLICATE POSTS REMOVED ({len(removal_stats['duplicate'])}):\n")
        f.write("-" * 70 + "\n")
        for item in removal_stats['duplicate']:
            f.write(f"\nTitle: {item['title']}\n")
            f.write(f"File: {item['file']}\n")
    
    print(f"\n✅ Detailed removal report saved: {report_path}")
    
    # Show examples
    print("\n" + "=" * 70)
    print("SAMPLE REMOVED POSTS:")
    print("=" * 70)
    
    print("\n🗑️  SPAM (First 10):")
    for i, item in enumerate(removal_stats['spam'][:10], 1):
        print(f"{i}. {item['title'][:80]}")
        print(f"   → {item['reason']}")
    
    if removal_stats['off_topic']:
        print("\n🗑️  OFF-TOPIC (First 10):")
        for i, item in enumerate(removal_stats['off_topic'][:10], 1):
            print(f"{i}. {item['title'][:80]}")
            print(f"   → {item['reason']}")
    
    print("\n" + "=" * 70)
    print("✅ DEEP CLEANING COMPLETE!")
    print("=" * 70)
    print(f"\n📁 Cleaned data: {OUTPUT_DIR}/")
    print(f"📊 {total_kept} posts ready for topic modeling")
    print(f"\n⏭️  Check removal_report.txt and confirm if filtering looks good!")

if __name__ == '__main__':
    main()