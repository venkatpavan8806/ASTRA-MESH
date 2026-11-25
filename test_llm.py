from rag_query_pipeline import handle_query_english

print('--- Test LLM Generation ---')
r1 = handle_query_english('session_test_llm', 'what is the best season for growing wheat?')
print('Response:', r1)
