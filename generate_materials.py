import os
import base64
import urllib.request
import zipfile
import json

# Output directory
OUT_DIR = "paper_materials"
if not os.path.exists(OUT_DIR):
    os.makedirs(OUT_DIR)

# 1. Generate text document
TEXT_CONTENT = """
# KISAN RAG (ASTRA MESH) - System Architecture and Implementation Details

## 1. Introduction and Overall System Architecture
The KISAN RAG system, branded as ASTRA MESH, is an advanced, secure, and multilingual agricultural assistant designed to provide farmers with reliable, verified, and localized agricultural information. The architecture is a paradigm shift towards Zero-Trust Machine Learning and Retrieval-Augmented Generation (RAG), combining real-time communication interfaces with a rigorous security pipeline to ensure the delivery of safe and factual agricultural data. The overarching objective of the system is to bridge the information gap in the agricultural sector while mitigating the risks associated with large language models (LLMs), such as hallucinations, semantic poisoning, and the dissemination of misinformation. 

The system operates over a dual-interface architecture, supporting both a traditional web chat interface via a FastAPI-hosted frontend and an integration with the WhatsApp Business API for real-time mobile messaging. The multi-modal design accommodates both text and voice inputs. When a user submits an audio query through WhatsApp, the system employs the OpenAI Whisper model to transcribe the speech into text. This multimodal ingestion is completely decoupled from the core processing logic, allowing the system to scale easily. Once ingested, all user queries are subjected to a unified pipeline that enforces language translation, rigorous security scanning, context-aware retrieval, response generation, and multi-layered post-verification before the final answer is dispatched back to the user.

## 2. Multilingual Translation Layer
A critical requirement for localized agricultural tools is seamless multilingual support. Farmers across diverse regions utilize different languages, and expecting interactions solely in English is impractical. The KISAN RAG system solves this through a dedicated translation layer using the NLLB (No Language Left Behind) model, which operates entirely offline or via dedicated infrastructure to ensure maximum data privacy and reduced dependency on costly commercial APIs.

When a query is received in a local language such as Hindi, Telugu, or Tamil, the `detect_language` module identifies the source language. The query is then normalized into English using the `translate_to_english` function. This normalization is a crucial architectural decision because it simplifies the subsequent security, retrieval, and generation steps. By standardizing the input to English, the system maintains a unified vector embedding space and ensures that security models (like Sentinel and AegisCore) only need to process English semantics, vastly improving their accuracy and reducing latency. Once the core RAG pipeline generates an English response, the `translate_from_english` function converts the response back into the user's native language, preserving the conversational context and delivering a localized experience without compromising on internal processing consistency.

## 3. Input Sanitization and Misinformation Filtering
Before a query even reaches the heavy machine learning models, it passes through a deterministic rule-based sanitization layer. This layer acts as an ultra-fast filter to reject non-agricultural inquiries and obvious misinformation, thereby conserving computational resources. It consists of three primary components:
- **Greeting Detection:** A simple pattern matching system identifies common greetings ("namaste", "hello") and responds immediately with a localized welcome message, bypassing the RAG engine entirely.
- **Agricultural Whitelisting:** The system enforces an on-topic policy by scanning the query against a comprehensive whitelist of agricultural keywords (e.g., "crop", "fertilizer", "yield", "rabi", "kharif"). If the query lacks these keywords, it is flagged as off-topic, and the user is gently redirected to ask farming-related questions.
- **Misinformation Detection:** To prevent the system from inadvertently validating harmful folk remedies or false agricultural claims (e.g., "petrol improves crop"), a set of hardcoded misinformation patterns is evaluated. If a user states a false claim as a fact rather than asking a genuine question, the system blocks the query immediately, logs the attempt, and refuses to validate the statement.

## 4. Zero-Trust Security Pipeline (Sentinel, AegisCore, BRET)
The hallmark of the KISAN RAG system is its Zero-Trust ML architecture. It operates on the principle that no user input should be inherently trusted. The security pipeline is composed of three interconnected modules that evaluate the query for malicious intent:
- **Sentinel:** This acts as the first line of defense, performing high-speed checks for classical adversarial inputs, such as simple prompt injections, generic profanity, or known malicious signatures. It returns a boolean flag indicating if the query is safe at a surface level.
- **AegisCore:** This is a deeper, more sophisticated analytical engine designed to detect complex semantic attacks. AegisCore analyzes the query for semantic poisoning (attempts to skew the context of the retrieval), knowledge manipulation (attempts to force the LLM to adopt a false persona or accept a false premise), and advanced jailbreak attempts.
- **BRET (Behavioral Risk Evaluation & Tracking):** Unlike Sentinel and AegisCore, which evaluate queries in isolation, BRET maintains a stateful context of the user's session. It tracks behavioral risk over time. If a user repeatedly submits borderline or slightly suspicious queries, BRET accumulates a risk score, eventually classifying the user's behavior level as risky and triggering stricter enforcement policies.

## 5. Retrieval-Augmented Generation (RAG) Core
The core knowledge retrieval mechanism is powered by a FAISS (Facebook AI Similarity Search) vector database, constructed over `master_agri_data.csv`. This provides the system with a highly efficient mechanism for similarity-based document retrieval. 
- **Pre-Check Provenance:** Before passing retrieved documents to the LLM, the pre-check provenance module verifies the relevance of the retrieved chunks against the user's query. If the similarity is too low, the system gracefully degrades, informing the user that no relevant information was found, rather than allowing the LLM to guess.
- **LLM Generation:** The LLM is strictly instructed to generate answers exclusively using the provided context documents. This "no-hallucination" policy is fundamental to the system's reliability.
- **Post-Check Provenance:** After the LLM generates a response, the system performs a backward verification. The post-check provenance module compares the generated answer against the retrieved documents to ensure that every factual claim in the answer is rooted in the source material.

## 6. Trust Engine and Consensus Decision Making
The final stage of the pipeline is a deterministic consensus engine that aggregates signals from all previous layers. The `compute_trust_score` function takes the outputs from Sentinel, AegisCore, BRET, and the Post-Check Provenance module to calculate a unified Trust Score ranging from 0 to 100. 
Based on this Trust Score and the individual module flags, the `consensus_decision` function determines the final action:
- **ALLOW:** The query is benign, and the response is accurate. The answer is delivered to the user.
- **WARN:** The query might be slightly off-topic or the provenance score is borderline. The answer is delivered, but prepended with a warning message.
- **BLOCK:** A severe security violation or a complete failure of provenance has occurred. The response is discarded, and a standard error/block message is sent to the user.
Simultaneously, the `audit_logger` records the entire transaction in `audit_logs.jsonl` for compliance, forensic analysis, and future model fine-tuning.
"""

with open(os.path.join(OUT_DIR, "KISAN_RAG_Detailed_Info.txt"), "w", encoding="utf-8") as f:
    f.write(TEXT_CONTENT)

# 2. Mermaid Diagrams Definitions
diagrams = {
    "Overall_Architecture": """
graph TD
    A[User WhatsApp/Web] -->|Audio/Text| B(App API Gateway)
    B --> C{Is Audio?}
    C -->|Yes| D[Whisper STT]
    D --> E[Multilingual Translator]
    C -->|No| E
    E --> F[Input Sanitization]
    F --> G[Zero-Trust Security Layer]
    G --> H[RAG Retrieval Core FAISS]
    H --> I[LLM Generation]
    I --> J[Provenance Verification]
    J --> K[Consensus Engine]
    K --> L[Translator to Native Lang]
    L --> M[User Response]
    style A fill:#f9f,stroke:#333,stroke-width:2px
    style B fill:#bbf,stroke:#333,stroke-width:2px
    style K fill:#bfb,stroke:#333,stroke-width:2px
    """,
    
    "Security_Pipeline": """
graph LR
    A[English Query] --> B[Sentinel]
    A --> C[AegisCore]
    A --> D[BRET Tracking]
    B -->|Surface Scan| E{Trust Engine}
    C -->|Semantic Poisoning/Jailbreak| E
    D -->|Session Risk Score| E
    E --> F(Consensus Decision)
    F -->|BLOCK| G[Reject Query]
    F -->|ALLOW/WARN| H[Proceed to RAG]
    style B fill:#ff9999
    style C fill:#ff9999
    style D fill:#ff9999
    style E fill:#ffff99
    """,

    "RAG_and_Provenance_Flow": """
graph TD
    A[Validated Query] --> B[FAISS Vector DB]
    B --> C(Retrieved Documents)
    C --> D{Pre-Check Provenance}
    D -->|Irrelevant| E[Return Not Found]
    D -->|Relevant| F[LLM Answer Generation]
    F --> G[Draft Answer]
    G --> H{Post-Check Provenance}
    H -->|Hallucination Detected| I[Block Answer]
    H -->|Verified| J[Approved Answer]
    C -.-> H
    style B fill:#99ccff
    style D fill:#ffcc99
    style H fill:#ffcc99
    """,

    "Voice_and_Translation_Flow": """
sequenceDiagram
    participant User
    participant WhatsApp
    participant App
    participant Whisper
    participant Translator
    participant RAG
    
    User->>WhatsApp: Voice Note (Hindi)
    WhatsApp->>App: Webhook with Media ID
    App->>WhatsApp: Download Audio
    App->>Whisper: Transcribe Audio
    Whisper-->>App: Text (Hindi)
    App->>Translator: detect_language & translate_to_english
    Translator-->>App: Text (English)
    App->>RAG: handle_query_english
    RAG-->>App: Response (English)
    App->>Translator: translate_from_english (to Hindi)
    Translator-->>App: Response (Hindi)
    App->>WhatsApp: Send Text Message
    WhatsApp->>User: Localized Text Response
    """
}

# 3. Generate PNGs using Mermaid.ink
print("Generating diagrams...")
for name, m_code in diagrams.items():
    # Base64 encode the mermaid code
    m_bytes = m_code.encode("utf-8")
    base64_bytes = base64.b64encode(m_bytes)
    base64_string = base64_bytes.decode("utf-8")
    
    url = f"https://mermaid.ink/img/{base64_string}?type=png&bgColor=white"
    
    out_path = os.path.join(OUT_DIR, f"{name}.png")
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req) as response:
            with open(out_path, "wb") as f:
                f.write(response.read())
        print(f"Successfully generated {name}.png")
    except Exception as e:
        print(f"Failed to generate {name}.png: {e}")

# 4. Create ZIP file
zip_filename = "kisan_rag_paper_materials.zip"
with zipfile.ZipFile(zip_filename, 'w', zipfile.ZIP_DEFLATED) as zipf:
    for root, dirs, files in os.walk(OUT_DIR):
        for file in files:
            file_path = os.path.join(root, file)
            arcname = os.path.basename(file_path)
            zipf.write(file_path, arcname)

print(f"ZIP file created successfully: {zip_filename}")
