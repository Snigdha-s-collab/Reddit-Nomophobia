"""
Find Optimal Number of Topics for BERTopic
Nomophobia Research

This script tests multiple topic numbers and compares:
1. Coherence Score
2. Topic Diversity

Outputs:
- topic_selection_results.csv
- coherence_vs_topics.png
- diversity_vs_topics.png
"""

import os
import json
import warnings
from xml.parsers.expat import model
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

from bertopic import BERTopic
from sentence_transformers import SentenceTransformer

from sklearn.feature_extraction.text import (
    CountVectorizer,
    ENGLISH_STOP_WORDS
)

from gensim.corpora import Dictionary
from gensim.models.coherencemodel import CoherenceModel

import matplotlib.pyplot as plt
# =============================================================================
# CONFIGURATION
# =============================================================================

CONFIG = {

    "cleaned_files": [

        "cleaned_data/nosurf_cleaned.json",
        "cleaned_data/digitalminimalism_cleaned.json",
        "cleaned_data/dumbphones_cleaned.json",
        "cleaned_data/StopGaming_cleaned.json",
        "cleaned_data/productivity_cleaned.json",
        "cleaned_data/getdisciplined_cleaned.json",
        "cleaned_data/selfimprovement_cleaned.json"

    ],

    # Topic numbers to test
    "topic_numbers": [8,10,12,14,16,18,20],

    "min_topic_size":50,

    "top_n_words":10,

    "min_text_length":50,

    "output_folder":"topic_selection_results"

}


# =============================================================================
# STOPWORDS
# =============================================================================

CUSTOM_STOPWORDS = {

    "reddit","subreddit","post","posts","comment","comments",
    "thread","threads","deleted","remove","removed","edit","edited",

    "phone","phones","smartphone","smartphones",
    "mobile","mobiles","device","devices",

    "using","use","used",

    "like","just","really","know","think","want",

    "im","ive","id","ill","dont","cant","didnt",
    "doesnt","isnt","wasnt",

    "make","made","making",

    "get","gets","getting","got",

    "go","going",

    "need","needs","needed",

    "feel","felt",

    "thing","things","people","person",

    "someone","something",

    "today","tomorrow","yesterday",

    "yeah","ok","okay","yes",

    "lol","haha"

}

STOPWORDS = list(
    ENGLISH_STOP_WORDS.union(CUSTOM_STOPWORDS)
)
# =============================================================================
# CREATE OUTPUT FOLDER
# =============================================================================

def create_folder():

    if not os.path.exists(CONFIG["output_folder"]):
        os.makedirs(CONFIG["output_folder"])


# =============================================================================
# LOAD DATA
# =============================================================================

def load_all_data():

    all_texts = []

    for filepath in CONFIG["cleaned_files"]:

        if not os.path.exists(filepath):
            print(f"Skipping {filepath}")
            continue

        with open(filepath, "r", encoding="utf-8") as f:
            posts = json.load(f)

        for post in posts:

            text = post.get("combined_text","")

            if len(text) >= CONFIG["min_text_length"]:
                all_texts.append(text)

            for comment in post.get("comments",[]):

                comment_text = comment.get("text_cleaned","")

                if len(comment_text) >= CONFIG["min_text_length"]:
                    all_texts.append(comment_text)

    print(f"\nTotal texts loaded : {len(all_texts)}")

    return all_texts


# =============================================================================
# CREATE BERTOPIC MODEL
# =============================================================================

def create_model(n_topics, embedding_model):

    vectorizer = CountVectorizer(
        stop_words=STOPWORDS,
        ngram_range=(1, 2),
        min_df=2
    )

    model = BERTopic(
        embedding_model=embedding_model,
        vectorizer_model=vectorizer,
        min_topic_size=CONFIG["min_topic_size"],
        nr_topics=n_topics,
        top_n_words=CONFIG["top_n_words"],
        language="english",
        calculate_probabilities=False,
        verbose=False
    )

    return model

# =============================================================================
# TOPIC DIVERSITY
# =============================================================================

def topic_diversity(topic_words):

    words = []

    for topic in topic_words:
        words.extend(topic)

    if len(words) == 0:
        return 0

    return len(set(words)) / len(words)


# =============================================================================
# EVALUATE A MODEL
# =============================================================================

def evaluate_model(model, texts, topics):

    

    topic_info = model.get_topic_info()

    if len(topic_info) <= 1:
        raise ValueError("No valid topics were generated.")

    # Outlier calculation
    outliers = topic_info.loc[
        topic_info["Topic"] == -1,
        "Count"
    ].values

    if len(outliers) > 0:
        outlier_count = int(outliers[0])
    else:
        outlier_count = 0

    outlier_percentage = (outlier_count / len(texts)) * 100

    valid_topics = []
    topic_word_lists = []

    for topic_id in topic_info.Topic:

        if topic_id == -1:
            continue

        words = model.get_topic(topic_id)

        if words is None:
            continue

        word_list = [w for w, s in words]

        if len(word_list) >= 5:
            valid_topics.append(topic_id)
            topic_word_lists.append(word_list)

    tokenized_docs = [doc.split() for doc in texts]

    dictionary = Dictionary(tokenized_docs)

    coherence_model = CoherenceModel(
        topics=topic_word_lists,
        texts=tokenized_docs,
        dictionary=dictionary,
        coherence="c_v"
    )

    coherence = coherence_model.get_coherence()

    diversity = topic_diversity(topic_word_lists)

    return coherence, diversity, len(valid_topics), outlier_percentage

# =============================================================================
# TEST DIFFERENT NUMBERS OF TOPICS
# =============================================================================

def run_experiments(texts):

    print("=" * 70)
    print("TESTING DIFFERENT TOPIC NUMBERS")
    print("=" * 70)

    results = []

    print("\nLoading SentenceTransformer once...")

    embedding_model = SentenceTransformer("all-MiniLM-L6-v2")

    print("Creating embeddings... (this will happen ONLY ONCE)")

    embeddings = embedding_model.encode(
    texts,
    show_progress_bar=True
)

    for n in CONFIG["topic_numbers"]:

        print(f"\nTesting {n} topics...")

        model = create_model(n, embedding_model)

        topics, _ = model.fit_transform(
        texts,
        embeddings=embeddings
)

        coherence, diversity, actual_topics, outlier_percentage = evaluate_model(
        model,
        texts,topics
)

        print(f"Coherence : {coherence:.4f}")
        print(f"Diversity : {diversity:.4f}")

        results.append({

                "Requested Topics": n,
                "Actual Topics": actual_topics,
                "Coherence": coherence,
                "Topic Diversity": diversity,
                "Outlier %": round(outlier_percentage, 2)

        })

    return pd.DataFrame(results)

# =============================================================================
# SAVE RESULTS
# =============================================================================

def save_results(results):

    csv_path = os.path.join(
        CONFIG["output_folder"],
        "topic_selection_results.csv"
    )

    results.to_csv(csv_path, index=False)

    print(f"\nSaved : {csv_path}")


# =============================================================================
# COHERENCE GRAPH
# =============================================================================

def plot_coherence(results):

    plt.figure(figsize=(8,5))

    plt.plot(
        results["Requested Topics"],
        results["Coherence"],
        marker="o",
        linewidth=2
    )

    plt.xlabel("Number of Topics")

    plt.ylabel("Coherence (c_v)")

    plt.title("Coherence vs Number of Topics")

    plt.grid(True)

    plt.savefig(
        os.path.join(
            CONFIG["output_folder"],
            "coherence_vs_topics.png"
        ),
        dpi=300,
        bbox_inches="tight"
    )

    plt.close()


# =============================================================================
# DIVERSITY GRAPH
# =============================================================================

def plot_diversity(results):

    plt.figure(figsize=(8,5))

    plt.plot(
        results["Requested Topics"],
        results["Topic Diversity"],
        marker="o",
        linewidth=2
    )

    plt.xlabel("Number of Topics")

    plt.ylabel("Topic Diversity")

    plt.title("Topic Diversity vs Number of Topics")

    plt.grid(True)

    plt.savefig(
        os.path.join(
            CONFIG["output_folder"],
            "diversity_vs_topics.png"
        ),
        dpi=300,
        bbox_inches="tight"
    )

    plt.close()


# =============================================================================
# BEST MODEL
# =============================================================================

def print_best(results):

    results["Score"] = (
        results["Coherence"] +
        results["Topic Diversity"]
    ) / 2

    best = results.loc[
        results["Score"].idxmax()
    ]

    print("\n" + "="*70)
    print("BEST TOPIC NUMBER")
    print("="*70)

    print(best)

    print("\nRecommended number of topics :",
          int(best["Requested Topics"]))


# =============================================================================
# MAIN
# =============================================================================

def main():

    print("="*70)
    print("FIND BEST NUMBER OF TOPICS")
    print("="*70)

    create_folder()

    texts = load_all_data()

    results = run_experiments(texts)

    save_results(results)

    plot_coherence(results)

    plot_diversity(results)

    print_best(results)

    print("\nDone!")



if __name__ == "__main__":
    main()

