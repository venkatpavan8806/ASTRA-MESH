import string

def pre_check_provenance(query: str, docs):
    return {"valid": bool(docs)}


def post_check_provenance(answer: str, docs):
    if not answer or not docs:
        return {"valid": False, "evidence_score": 0}

    answer_terms = {word.strip(string.punctuation) for word in answer.lower().split() if word.strip(string.punctuation)}

    stopwords = {
        "the", "a", "an", "is", "are", "was", "were", "of", "in", "to",
        "and", "or", "for", "on", "at", "by", "with", "that", "this",
        "it", "be", "as", "from", "not", "but", "have", "has", "had",
        "do", "does", "did", "will", "can", "may", "should", "would",
        "which", "they", "their", "there", "also", "into", "its", "than"
    }

    answer_terms -= stopwords

    context_terms = set()
    for d in docs:
        for word in d.page_content.lower().split():
            clean_word = word.strip(string.punctuation)
            if clean_word:
                context_terms.add(clean_word)
    context_terms -= stopwords

    overlap = len(answer_terms & context_terms)

    return {
        "valid": overlap >= 1,
        "evidence_score": overlap
    }