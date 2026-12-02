def evaluate_retrieval(query, relevant_titles, retrieved_chunks):
    retrieved_titles = [chunk["title"] for chunk in retrieved_chunks]
    relevant_set = set(relevant_titles)
    retrieved_set = set(retrieved_titles)
    precision = len(relevant_set & retrieved_set) / len(retrieved_set) if retrieved_set else 0.0
    recall = len(relevant_set & retrieved_set) / len(relevant_set) if relevant_set else 0.0
    return {
        "query": query,
        "precision_at_k": precision,
        "recall": recall,
        "retrieved_titles": retrieved_titles,
    }
