import os
import time
import gradio as gr
import google.generativeai as genai

# --- CONFIGURATION (Keep this at the top) ---
# 1. PASTE YOUR API KEY HERE, inside the quotation marks

# --- Helper Functions for File Upload ---
def upload_to_gemini(path, mime_type=None):
  """Uploads the given file to Gemini."""
  file = genai.upload_file(path, mime_type=mime_type)
  print(f"Uploaded file '{file.display_name}' as: {file.uri}")
  return file

def wait_for_files_active(files):
  """Waits for the uploaded files to be processed and ready."""
  print("Waiting for file processing...")
  # Simple loop to wait for all files to be ready
  for name in (file.name for file in files):
    file = genai.get_file(name)
    while file.state.name == "PROCESSING":
      print(".", end="", flush=True)
      time.sleep(10)
      file = genai.get_file(name)
    if file.state.name != "ACTIVE":
      raise Exception(f"File {file.name} failed to process")
  print("...all files ready")

# --- 2. IDENTIFY AND UPLOAD YOUR DOCS ---
# REPLACE THESE NAMES with the exact filenames you uploaded in Colab
doc_filenames = [
    "PTO 1.pdf", 
    "PTO 2.pdf",
    "PTO 3.pdf", 
    "PTO 4.pdf", 
    "PTO 5.pdf", 
    "PTO 6.pdf",
    "PTO 7.pdf",
    # Add your remaining filenames here
]

uploaded_files = []
for filename in doc_filenames:
    if os.path.exists(filename):
        # Rough MIME type detection for file API
        mime_type = "application/pdf" if filename.endswith(".pdf") else "text/plain"
        if filename.endswith(".docx"):
            mime_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            
        uploaded_files.append(upload_to_gemini(filename, mime_type=mime_type))
    else:
        print(f"Error: Could not find {filename}. Did you upload it?")

wait_for_files_active(uploaded_files)

# --- 3. GLOBAL MODEL & CHAT INITIALIZATION ---
# This runs only once when the script starts
MODEL = genai.GenerativeModel(
  model_name="gemini-2.5-flash", 
  system_instruction="You are a friendly, helpful assistant. Answer all questions based ONLY on the documents provided. Be concise and direct.", # Added concise instruction
)

# Start a base chat session with the files as initial context
# This session will be reset for each new user in a proper deployment, 
# but for a simple Colab share link, we use this global instance for simplicity.
chat = MODEL.start_chat(
    history=[
        {
            "role": "user",
            "parts": uploaded_files + [{"text": "Please analyze these guidelines and policies. I will be asking follow-up questions about them."}]
        }
    ]
)

# --- 4. THE GRADIO RESPONSE FUNCTION (Simpler, Safer Version) ---
def gemini_response_generator(message, history):
    # Gradio history is [ [user1, bot1], [user2, bot2], ... ]
    
    # We build the prompt history directly from the Gradio history
    full_history = []
    
    # 1. Add the initial file context (must be a user message)
    # This is needed to remind the model about the documents on every turn.
    full_history.append({
            "role": "user",
            "parts": uploaded_files + [{"text": "Analyze these documents."}]
        })
    
    # 2. Add the user/bot conversation history
    for human, bot in history:
        full_history.append({"parts": [{"text": human}], "role": "user"})
        full_history.append({"parts": [{"text": bot}], "role": "model"})
        
    # 3. Add the current user message (the one being processed)
    full_history.append({"parts": [{"text": message}], "role": "user"})
    
    # Send the full conversation history to the model
    response = MODEL.generate_content(
        contents=full_history,
        stream=True
    )
    
    full_response = ""
    for chunk in response:
        if chunk.text:
            full_response += chunk.text
            yield full_response

# --- 5. LAUNCH THE GRADIO INTERFACE ---

print("\n--- Files Processed! Launching Web Interface... ---\n")

gr.ChatInterface(
    fn=gemini_response_generator,
    title="🏢 Corporate Guidelines Chatbot (Powered by Gemini 2.5 Flash)",
    description="Ask me any question about the 7 documents you uploaded. Responses stream instantly!",
   
).launch(share=True) # Use tunnel=True for the most reliable connection in Colab
