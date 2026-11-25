from modules.translator import translate_to_english, translate_from_english
from rag_query_pipeline import handle_query

print('--- Test Multilingual NLLB Pipeline ---')
telugu_query = 'గోధుమలకు ఉత్తమ ఎరువులు ఏమిటి?'  # What is the best fertilizer for wheat?

print('1. Original Query (Telugu):', telugu_query)

# Test full pipeline wrapper (which does the translation automatically)
print('\nRunning through full RAG Pipeline...')
response = handle_query('test_session', telugu_query)

print('\nFinal AI Response (Translated to Telugu):')
print(response)

