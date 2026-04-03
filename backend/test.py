import base64
import requests
import json

# 1. Configuration
API_URL = "http://localhost:8000/api/document-analyze"
API_KEY = "sk_track2_987654321"

# Put the name of a real file you have on your computer here
FILE_PATH = "sample1-Technology Industry Analysis.pdf" 
FILE_TYPE = "pdf" # change to "image" or "docx" if testing those

def test_extraction():
    print(f"Reading {FILE_PATH}...")
    
    # 2. Read the file and encode to Base64
    try:
        with open(FILE_PATH, "rb") as f:
            encoded_string = base64.b64encode(f.read()).decode('utf-8')
    except FileNotFoundError:
        print(f"Error: Could not find {FILE_PATH}. Please put a test file in the folder.")
        return

    # 3. Prepare the JSON payload
    payload = {
        "fileName": FILE_PATH,
        "fileType": FILE_TYPE,
        "fileBase64": encoded_string
    }

    # 4. Set the strict security headers
    headers = {
        "Content-Type": "application/json",
        "x-api-key": API_KEY
    }

    print("Sending to API... (Waiting for AI analysis)")
    
    # 5. Make the request
    response = requests.post(API_URL, json=payload, headers=headers)

    # 6. Print the results!
    if response.status_code == 200:
        print("\nSUCCESS! Here is the AI Output:\n")
        print(json.dumps(response.json(), indent=2))
    else:
        print(f"\n❌ FAILED! Status Code: {response.status_code}")
        print(response.text)

if __name__ == "__main__":
    test_extraction()