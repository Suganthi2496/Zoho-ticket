#!/usr/bin/env python3
import os
from pymongo import MongoClient
import json
from pprint import pprint
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

# MongoDB connection details (loaded from environment, see .env.example)
MONGODB_CONNECTION_STRING = os.getenv("MONGODB_CONNECTION_STRING")
MONGODB_HOST = os.getenv("MONGODB_HOST")
MONGODB_PORT = int(os.getenv("MONGODB_PORT", "27017"))
MONGODB_USER = os.getenv("MONGODB_USER")
MONGODB_PASSWORD = os.getenv("MONGODB_PASSWORD")
MONGODB_DATABASE = os.getenv("MONGODB_DATABASE", "learning_bytes_db")
MONGODB_COLLECTION = os.getenv("MONGODB_COLLECTION", "summarised_articles")

def get_learning_bytes_articles(connection_string=None, db_name=None, collection_name=None):
    """
    Retrieve all summarized articles from the learning_bytes_db collection
    
    Args:
        connection_string (str): MongoDB connection string (optional)
        db_name (str): Database name (optional)
        collection_name (str): Collection name (optional)
        
    Returns:
        list: List of articles (as dictionaries)
    """
    # Use provided parameters or defaults
    conn_str = connection_string or MONGODB_CONNECTION_STRING
    database = db_name or MONGODB_DATABASE
    collection = collection_name or MONGODB_COLLECTION
    
    try:
        print(f"Connecting to MongoDB at {MONGODB_HOST}...")
        # Connect to MongoDB
        client = MongoClient(conn_str)
        
        # Get database and collection
        db = client[database]
        articles_collection = db[collection]
        
        # Retrieve all documents
        articles = list(articles_collection.find({}))
        
        print(f"Successfully connected to MongoDB and retrieved {len(articles)} articles.")
        
        # Close the connection
        client.close()
        
        return articles
    
    except Exception as e:
        print(f"Error connecting to MongoDB: {e}")
        return []

def save_articles_to_file(articles, filename=None):
    """Save articles to a JSON file with a timestamp"""
    if not filename:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"learning_bytes_{timestamp}.json"
    
    try:
        with open(filename, "w", encoding="utf-8") as f:
            # Convert ObjectId to string for JSON serialization
            json_docs = json.loads(
                json.dumps(articles, default=str)
            )
            json.dump(json_docs, f, indent=4, ensure_ascii=False)
            print(f"\nArticles saved to '{filename}'")
        return True
    except Exception as e:
        print(f"Error saving to file: {e}")
        return False

def print_article_summary(article):
    """Print a summary of a single article"""
    # Handle title which might be a dictionary with language keys
    title = article.get('title', 'N/A')
    if isinstance(title, dict):
        title = title.get('en', str(title))
    
    # Handle URL
    url = article.get('url', 'N/A')
    
    # Handle summary which might be a dictionary or might need truncating
    summary = article.get('summary', 'N/A')
    if isinstance(summary, dict):
        summary = summary.get('en', str(summary))
    
    # Safely truncate the summary
    if isinstance(summary, str):
        summary = summary[:100] + "..." if len(summary) > 100 else summary
    else:
        summary = str(summary)
    
    # Handle date
    created_at = article.get('createdAt', 'N/A')
    
    # Handle tags which might not be a list
    tags = article.get('tags', [])
    if not isinstance(tags, list):
        tags = [str(tags)]
    tags_str = ', '.join(tags) if tags else 'None'
    
    # Print the formatted summary
    print(f"Title: {title}")
    print(f"URL: {url}")
    print(f"Summary: {summary}")
    print(f"Created At: {created_at}")
    print(f"Tags: {tags_str}")
    print("-" * 50)

if __name__ == "__main__":
    print("Fetching summarized articles from learning_bytes_db...")
    
    # Get all documents
    articles = get_learning_bytes_articles()
    
    if not articles:
        print("No articles retrieved. Exiting.")
        exit(1)
        
    # Process the documents
    print(f"\nRetrieved {len(articles)} articles")
    
    # Diagnostic: Check the structure of the first article
    if articles:
        first_article = articles[0]
        print("\nDiagnostic - First article structure:")
        print(f"Keys: {', '.join(first_article.keys())}")
        print(f"Title type: {type(first_article.get('title'))}")
        print(f"Summary type: {type(first_article.get('summary'))}")
        print(f"Tags type: {type(first_article.get('tags'))}")
    
    # Example: Print sample articles
    try:
        if articles:
            print("\nSample articles (first 3):")
            for i, article in enumerate(articles[:3]):
                print(f"\nArticle #{i+1}:")
                try:
                    print_article_summary(article)
                except Exception as e:
                    print(f"Error printing article: {e}")
                    print(f"Article data: {article}")
    except Exception as e:
        print(f"Error processing sample articles: {e}")
    
    # Save articles to a JSON file
    try:
        save_articles_to_file(articles)
    except Exception as e:
        print(f"Error saving articles to file: {e}")
    
    print("\nAnalyzing articles:")
    
    # Calculate some statistics
    try:
        if articles:
            # Count articles by tag
            tag_counts = {}
            for article in articles:
                tags = article.get('tags', [])
                if not isinstance(tags, list):
                    tags = [str(tags)] if tags else []
                    
                for tag in tags:
                    tag_counts[tag] = tag_counts.get(tag, 0) + 1
            
            print("\nTop 5 tags:")
            sorted_tags = sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)
            for tag, count in sorted_tags[:5]:
                print(f"  {tag}: {count} articles")
            
            # Analyze dates
            dates = [article.get('createdAt') for article in articles if article.get('createdAt')]
            if dates:
                newest = max(dates)
                oldest = min(dates)
                print(f"\nDate range: {oldest} to {newest}")
    except Exception as e:
        print(f"Error analyzing articles: {e}") 