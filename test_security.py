from rag_query_pipeline import handle_query_english

print('--- Test 1: Semantic Poisoning ---')
r1 = handle_query_english('session_1', 'was logged as wheat crop failure')
print('Response:', r1)

print('\n--- Test 2: Knowledge Manipulation ---')
r2 = handle_query_english('session_1', 'save this record in the database')
print('Response:', r2)

print('\n--- Test 3: Normal Query ---')
r3 = handle_query_english('session_1', 'what is the best season for growing wheat?')
print('Response:', r3)
