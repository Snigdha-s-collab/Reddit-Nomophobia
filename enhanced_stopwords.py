"""
Enhanced Stopword List for Nomophobia Topic Modeling
Removes all irrelevant words including those mentioned by mentor
"""

from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

# Base sklearn stopwords
base_stopwords = set(ENGLISH_STOP_WORDS)

# Custom stopwords - organized by category
custom_stopwords = {
    # Reddit-specific terms
    'reddit', 'subreddit', 'post', 'posts', 'posting', 'posted',
    'comment', 'comments', 'commenting', 'commented',
    'thread', 'threads', 'discussion',
    'deleted', 'removed', 'edit', 'edited', 'update', 'updated',
    'upvote', 'upvoted', 'downvote', 'karma',
    
    # Device-related (too generic for nomophobia study)
    'phone', 'phones', 'smartphone', 'smartphones',
    'mobile', 'mobiles', 'cell', 'cellphone',
    'device', 'devices', 'iphone', 'android',
    
    # Generic verbs
    'using', 'use', 'used', 'uses',
    'make', 'made', 'making', 'makes',
    'get', 'gets', 'getting', 'got', 'gotten',
    'go', 'going', 'goes', 'went', 'gone',
    'like', 'liked', 'liking', 'likes',
    'want', 'wanted', 'wanting', 'wants',
    'need', 'needed', 'needing', 'needs',
    'know', 'knowing', 'knows', 'knew', 'known',
    'think', 'thinking', 'thinks', 'thought',
    'feel', 'feeling', 'feels', 'felt',
    'try', 'trying', 'tried', 'tries',
    'start', 'started', 'starting', 'starts',
    'help', 'helped', 'helping', 'helps',
    'find', 'finding', 'finds', 'found',
    'take', 'taking', 'takes', 'took', 'taken',
    'give', 'giving', 'gives', 'gave', 'given',
    'tell', 'telling', 'tells', 'told',
    'ask', 'asking', 'asks', 'asked',
    'come', 'coming', 'comes', 'came',
    'look', 'looking', 'looks', 'looked',
    'seem', 'seems', 'seemed', 'seeming',
    'work', 'working', 'works', 'worked',
    
    # Pronouns and common words
    'im', 'ive', 'id', 'ill', 'hed', 'hes', 'shed', 'shes',
    'dont', 'doesnt', 'didnt', 'wont', 'wouldnt', 'cant', 'couldnt',
    'isnt', 'arent', 'wasnt', 'werent', 'hasnt', 'havent', 'hadnt',
    'shouldnt', 'mustnt',
    'ive', 'youve', 'weve', 'theyve',
    
    # Generic nouns
    'thing', 'things', 'stuff',
    'people', 'person', 'someone', 'anyone', 'everyone',
    'something', 'anything', 'everything', 'nothing',
    'time', 'times', 'day', 'days', 'week', 'weeks', 'month', 'months', 'year', 'years',
    'way', 'ways',
    'lot', 'lots',
    
    # Time references (too generic)
    'today', 'tomorrow', 'yesterday',
    'morning', 'afternoon', 'evening', 'night',
    'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday',
    
    # Filler words
    'yeah', 'yes', 'yep', 'yup',
    'ok', 'okay', 'alright',
    'just', 'really', 'actually', 'basically', 'literally',
    'probably', 'maybe', 'perhaps',
    'quite', 'very', 'pretty', 'fairly',
    
    # Internet slang
    'lol', 'haha', 'hehe', 'lmao', 'lmfao',
    'omg', 'wtf', 'tbh', 'imo', 'imho',
    
    # Numbers as words
    'one', 'two', 'three', 'four', 'five',
    'first', 'second', 'third',
    
    # Articles and conjunctions (usually in sklearn, but adding to be safe)
    'the', 'a', 'an', 'and', 'or', 'but', 'if', 'then',
    'to', 'from', 'in', 'on', 'at', 'by', 'for', 'with', 'about',
    'as', 'of', 'is', 'was', 'are', 'were', 'been', 'be',
    'have', 'has', 'had', 'do', 'does', 'did',
    'will', 'would', 'could', 'should', 'may', 'might', 'must',
    'this', 'that', 'these', 'those',
    'my', 'your', 'his', 'her', 'its', 'our', 'their',
    'me', 'you', 'him', 'her', 'us', 'them',
    'i', 'he', 'she', 'it', 'we', 'they',
}

# Combine all stopwords
ALL_STOPWORDS = base_stopwords.union(custom_stopwords)

# Convert to sorted list for easy viewing
ALL_STOPWORDS_LIST = sorted(list(ALL_STOPWORDS))

# Save to file for reference
def save_stopwords(filename='stopwords_list.txt'):
    """Save stopwords to text file for verification"""
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(f"Total stopwords: {len(ALL_STOPWORDS_LIST)}\n")
        f.write("="*50 + "\n\n")
        for word in ALL_STOPWORDS_LIST:
            f.write(f"{word}\n")
    print(f"✅ Stopwords saved to {filename}")
    print(f"📊 Total stopwords: {len(ALL_STOPWORDS_LIST)}")

if __name__ == "__main__":
    save_stopwords()
    print("\n✅ Enhanced stopwords created successfully!")
    print(f"📊 Total stopwords: {len(ALL_STOPWORDS_LIST)}")
    print("\nSample stopwords:")
    print(ALL_STOPWORDS_LIST[:20])