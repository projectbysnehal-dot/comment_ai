
import numpy as np
from sklearn.cluster import KMeans
from sklearn.preprocessing import normalize
import os
import random

# Try to import SentenceTransformer, handle if not installed (though we installed it)
try:
    from sentence_transformers import SentenceTransformer
except ImportError:
    SentenceTransformer = None

class TopicClusterer:
    _instance = None
    _model = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(TopicClusterer, cls).__new__(cls)
            cls._instance._initialize_model()
        return cls._instance

    def _initialize_model(self):
        if SentenceTransformer:
            print("Loading embedding model: all-MiniLM-L6-v2...")
            # Use CPU to avoid issues if CUDA is messy, and it's lightweight enough
            self._model = SentenceTransformer('all-MiniLM-L6-v2', device='cpu')
            print("Model loaded.")
        else:
            print("SentenceTransformer not found. Clustering will be disabled.")
            self._model = None

    def cluster_comments(self, comments: list[str], max_clusters=10) -> list[dict]:
        """
        Embeds comments and clusters them.
        Returns a list of clusters, sorted by size (largest first).
        """
        if not comments or not self._model:
            return []
        
        # Filter empty
        valid_comments = [(i, c) for i, c in enumerate(comments) if c.strip()]
        if not valid_comments:
            return []
        
        texts = [c for _, c in valid_comments]
        original_indices = [i for i, _ in valid_comments]
        
        # Step 1: Embeddings
        # encode returns numpy array by default if convert_to_tensor=False
        embeddings = self._model.encode(texts, show_progress_bar=False)
        
        # Step 2: Determine n_clusters
        n_comments = len(texts)
        
        # Heuristic: roughly 1 topic per 10 comments
        # But cap at max_clusters (e.g. 10)
        # And ensure at least 3 clusters if we have enough comments
        if n_comments < 5:
            n_clusters = 1
        else:
            n_clusters = min(max(3, n_comments // 10), max_clusters)
            
        if n_clusters >= n_comments:
            n_clusters = max(1, n_comments // 2)

        # Step 3: Clustering
        # Normalize for cosine similarity
        normalized_embeddings = normalize(embeddings)
        
        kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
        labels = kmeans.fit_predict(normalized_embeddings)
        
        # Step 4: Group
        clusters_map = {}
        for i, label in enumerate(labels):
            label = int(label)
            if label not in clusters_map:
                clusters_map[label] = []
            clusters_map[label].append(i) # Index in 'texts' list
            
        # Step 5: Format result
        result = []
        for label, indices in clusters_map.items():
            cluster_texts = [texts[i] for i in indices]
            # Pick representative comments (closest to center?)
            # For simplicity, we just take the first few or random ones, 
            # but ideally we should find the one closest to the centroid.
            # Let's find the one closest to centroid.
            
            # Get centroid
            centroid = kmeans.cluster_centers_[label]
            
            # Calculate distances of all points in this cluster to centroid
            cluster_embeddings = normalized_embeddings[indices]
            # Dot product with centroid (since normalized, this is cosine similarity)
            similarities = cluster_embeddings.dot(centroid)
            
            # Sort indices by similarity descending
            sorted_indices_local = np.argsort(similarities)[::-1]
            sorted_indices_global = [indices[i] for i in sorted_indices_local]
            
            # Top 5 representative comments
            top_representatives = [texts[i] for i in sorted_indices_global[:5]]
            
            result.append({
                "id": label,
                "count": len(indices),
                "representative_comments": top_representatives,
                "all_comments": cluster_texts
            })
            
        # Sort by count descending
        result.sort(key=lambda x: x["count"], reverse=True)
        
        return result
