"""Do the slow startup work ahead of time, when the Docker image is built.

Downloads the search model and saves the TF-IDF index. Run it again after
changing the movie data: python -m backend.prepare
"""

from backend.embeddings.query_encoder import QueryEncoder
from backend.recommenders.content_index import save_content_index

if __name__ == "__main__":
    QueryEncoder()
    save_content_index()
    print("CineMind is ready to serve.")
