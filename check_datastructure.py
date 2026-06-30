"""
Quick script to check the structure of your cleaned JSON files
"""

import json

# Check one file to see its structure
file_path = "cleaned_data/nosurf_cleaned.json"

print("=" * 70)
print("CHECKING DATA STRUCTURE")
print("=" * 70)

try:
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    print(f"\n✅ File loaded: {file_path}")
    print(f"📊 Total items: {len(data)}")
    
    if len(data) > 0:
        print("\n📋 FIRST ITEM STRUCTURE:")
        print("=" * 70)
        
        first_item = data[0]
        
        # Show all keys
        print("\n🔑 Available keys:")
        for key in first_item.keys():
            print(f"   - {key}")
        
        # Show sample values
        print("\n📄 Sample values:")
        for key, value in first_item.items():
            if isinstance(value, str):
                preview = value[:100] + "..." if len(value) > 100 else value
                print(f"\n   {key}: {preview}")
            else:
                print(f"\n   {key}: {value}")
        
        print("\n" + "=" * 70)
        
        # Try to find text field
        print("\n🔍 Looking for text fields...")
        possible_text_fields = ['cleaned_text', 'text', 'body', 'content', 'combined_text', 'cleaned_body']
        
        for field in possible_text_fields:
            if field in first_item:
                text_length = len(first_item[field]) if isinstance(first_item[field], str) else 0
                print(f"   ✅ Found '{field}' - length: {text_length}")
        
    else:
        print("⚠️ File is empty!")
        
except Exception as e:
    print(f"❌ Error: {e}")