from rag_query_pipeline import handle_query_english

print('--- Test ML Consensus ---')
r1 = handle_query_english('session_test_consensus', 'what is the best fertilizer for wheat?')
print('Response:', r1)
