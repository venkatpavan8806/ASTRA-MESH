# ASTRA-MESH: Complete System Setup Guide

Welcome to AstraMesh! This guide will show you exactly how to set up and run the True Zero-Trust ML Generative Framework from scratch.

## Prerequisites
1. **Python 3.10+**: Ensure Python is installed on your computer.
2. **Git**: (Optional)

## Step 1: Install Local Dependencies
To run the local security pipeline, you need to install the required Python packages.

1. Open your terminal or command prompt in this project folder (KISAN_RAG_FINAL).
2. Create a virtual environment:
   `ash
   python -m venv venv
   `
3. Activate the virtual environment:
   - On Windows: .\venv\Scripts\activate
   - On Mac/Linux: source venv/bin/activate
4. Install all required dependencies:
   `ash
   pip install -r requirements.txt
   `

## Step 2: Start the Cloud AI Server (Google Colab)
Because the NLLB translation model and the Qwen2.5 LLM require a powerful GPU, we host them on Google Colab for free.

1. Go to [Google Colab](https://colab.research.google.com/).
2. Click **File -> Upload notebook** and upload the ASTRA_MESH_COLAB.ipynb file included in this folder.
3. Make sure you are using a GPU: **Runtime -> Change runtime type -> T4 GPU**.
4. Go to [Ngrok](https://dashboard.ngrok.com/get-started/your-authtoken) to get a free Auth Token.
5. Inside the Colab code block, paste your Ngrok token into NGROK_AUTH_TOKEN = "..."
6. Click the "Play" button to run the cell. 
7. Wait 2-3 minutes for the models to load. It will eventually print:
   🚀 YOUR ASTRA-MESH API IS RUNNING AT: https://<random-words>.ngrok-free.dev
8. **Copy that URL.**

## Step 3: Link the Backend
1. Open your local project folder and open **ag_query.py**.
2. Around line 145, find the NGROK_BASE_URL variable.
3. Replace the old link with your newly copied URL. It should look exactly like this:
   NGROK_BASE_URL = "https://<your-new-link>.ngrok-free.dev"
4. Save the file.

## Step 4: Start Your Local Server
1. Go back to your terminal (ensure your env is still activated).
2. Run the application:
   `ash
   python app.py
   `
3. You will see the local models (SentinelGuard, AegisCore, and Whisper) load locally on your CPU. 
4. Once it prints Uvicorn running on http://0.0.0.0:8000, the system is fully online!

## Step 5: Use the System
- **Web UI**: Open your browser and go to http://localhost:8000 to interact with the frontend.
