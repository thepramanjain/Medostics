import base64
import zlib
import urllib.request
import urllib.error

diagram = """
graph TD
    U[User or Patient] -->|Enters Symptoms| UI[VitalCore Dashboard UI]
    UI -->|POST /diagnose| API[FastAPI Router]
    
    subgraph Backend
        API --> Map[Symptom Mapping]
        Map -. Reads .- F[(features.json)]
        Map --> Vec[Binary Vectorization]
        Vec --> Model[ML Model Prediction]
        Model -. Reads .- M[(medical_model.joblib)]
        Model --> Rank[Probability Ranking]
        Rank --> Top[Extract Top 3 Results]
    end
    
    Top -- JSON Response --> UI
    UI -- Displays Insights --> U
""".strip()

# Compress and encode for Kroki API
compressed = zlib.compress(diagram.encode('utf-8'), 9)
encoded = base64.urlsafe_b64encode(compressed).decode('ascii')
url = f"https://kroki.io/mermaid/jpeg/{encoded}"

print(f"URL: {url}")
try:
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req) as response:
        with open("Medostics_Workflow.jpg", "wb") as f:
            f.write(response.read())
    print("Successfully saved workflow diagram to Medostics_Workflow.jpg")
except urllib.error.HTTPError as e:
    print(f"HTTP Error: {e.code} - {e.reason}")
    if e.code == 400:
        print(e.read().decode())
except Exception as e:
    print(f"Error occurred: {e}")
