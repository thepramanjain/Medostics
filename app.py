from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from passlib.context import CryptContext
from pydantic import BaseModel
import joblib
import json
import os
import numpy as np
import pandas as pd
import sqlite3
import jwt
from datetime import datetime, timedelta
from openai import OpenAI
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

app = FastAPI(title="AeroSpace-G Medical Bay API", description="Antigravity Crew Diagnostics")

# CORS setup for the frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load resources globally on startup
MODEL_PATH = "medical_model.joblib"
FEATURES_PATH = "features.json"
DB_FILE = "users.db"

# Auth configuration
SECRET_KEY = os.getenv("SECRET_KEY", "super-secret-key-for-medostics")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

model = None
valid_features = []

# Configure OpenAI API
openai_api_key = os.getenv("OPENAI_API_KEY")
if not openai_api_key:
    print("Warning: OPENAI_API_KEY not found in .env file. Chatbot functionality will be disabled.")
    client = None
else:
    client = OpenAI(api_key=openai_api_key)

def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            hashed_password TEXT NOT NULL
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS diagnostics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            symptoms TEXT NOT NULL,
            disease TEXT NOT NULL,
            confidence REAL NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (username) REFERENCES users(username)
        )
    ''')
    conn.commit()
    conn.close()

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def normalize_password(password: str) -> str:
    # Keep compatibility with previous max length logic, but enforce by bytes, not chars.
    return password.encode("utf-8")[:72].decode("utf-8", errors="ignore")

def create_access_token(data: dict, expires_delta: timedelta = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def get_current_user(token: str = Depends(oauth2_scheme)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except jwt.PyJWTError:
        raise credentials_exception
    return username

@app.on_event("startup")
def load_resources():
    global model, valid_features
    init_db()
    if os.path.exists(MODEL_PATH):
        model = joblib.load(MODEL_PATH)
        print("Model loaded successfully.")
    else:
        print(f"Warning: {MODEL_PATH} not found. Please run model_pipeline.py first.")

    if os.path.exists(FEATURES_PATH):
        with open(FEATURES_PATH, "r") as f:
            valid_features = json.load(f)
        print(f"Loaded {len(valid_features)} features.")
    else:
        print(f"Warning: {FEATURES_PATH} not found. Please run model_pipeline.py first.")

class SymptomsRequest(BaseModel):
    symptoms: list[str]

class ChatMessage(BaseModel):
    message: str
    disease_context: str = None

class UserCreate(BaseModel):
    username: str
    password: str

class DiagnosticSaveRequest(BaseModel):
    symptoms: list[str]
    disease: str
    confidence: float

app.mount("/frontend", StaticFiles(directory="frontend"), name="frontend")
app.mount("/static", StaticFiles(directory="."), name="static") # For features.json fallback if needed

@app.get("/")
def read_root():
    return RedirectResponse(url="/frontend/index.html")

@app.post("/register")
def register(user: UserCreate):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE username = ?", (user.username,))
    if c.fetchone():
        conn.close()
        raise HTTPException(status_code=400, detail="Username already registered")
    
    password_to_hash = normalize_password(user.password)
    hashed_password = get_password_hash(password_to_hash)
    c.execute("INSERT INTO users (username, hashed_password) VALUES (?, ?)", (user.username, hashed_password))
    conn.commit()
    conn.close()
    return {"message": "User created successfully"}

@app.post("/token")
def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends()):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT hashed_password FROM users WHERE username = ?", (form_data.username,))
    row = c.fetchone()
    conn.close()
    
    password_to_verify = normalize_password(form_data.password)
    
    if not row or not verify_password(password_to_verify, row[0]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": form_data.username}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

@app.post("/diagnose")
def diagnose(request: SymptomsRequest, current_user: str = Depends(get_current_user)):
    if not model or not valid_features:
        raise HTTPException(status_code=500, detail="Diagnostic model or feature list is missing. Initialization failed.")
    
    reported_symptoms = request.symptoms
    
    # Initialize a binary array of zeros
    input_vector = np.zeros(len(valid_features))
    
    # Set the corresponding index to 1 if the symptom is reported
    for symptom in reported_symptoms:
        if symptom in valid_features:
            index = valid_features.index(symptom)
            input_vector[index] = 1
        else:
            print(f"Unknown symptom reported: {symptom}")
    
    # Predict probabilities for all classes
    # We convert to a pandas DataFrame to suppress the scikit-learn "X does not have valid feature names" warning
    input_df = pd.DataFrame([input_vector], columns=valid_features)
    proba = model.predict_proba(input_df)[0]
    
    # Get the class names (diseases)
    classes = model.classes_
    
    # Pair diseases with their probabilities and sort by probability (descending)
    predictions = []
    for i, disease in enumerate(classes):
        if proba[i] > 0:
            predictions.append(
                {"disease": disease, "confidence": round(proba[i] * 100, 2)}
            )
            
    predictions = sorted(predictions, key=lambda x: x["confidence"], reverse=True)
    
    top_3 = predictions[:3]
    return {"predictions": top_3}

@app.post("/chat")
def chat(request: ChatMessage, current_user: str = Depends(get_current_user)):
    context = request.disease_context
    user_msg = request.message
    
    try:
        # Construct the prompt with medical context if available
        if context:
            system_prompt = f"You are a helpful and knowledgeable AI medical assistant named Medostics. The user is a patient whose recent diagnostic analysis flagged '{context}' as a potential condition. Provide a helpful, clear, and reassuring response. Remember to always include a disclaimer that you are an AI and they should consult a human doctor for formal medical advice. Do not output markdown, just plain text."
        else:
            system_prompt = f"You are a helpful and knowledgeable AI medical assistant named Medostics. Provide a helpful and clear response. Remember to always include a disclaimer that you are an AI and they should consult a human doctor for formal medical advice. Do not output markdown, just plain text."
            
        # Generate the response using OpenAI
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_msg},
            ],
            temperature=0.7,
            max_tokens=150,
            top_p=1.0,
            frequency_penalty=0.0,
            presence_penalty=0.0,
        )
        
        # Extract the response text
        ai_response = response.choices[0].message.content.strip()
        
        return {"response": ai_response}
    
    except Exception as e:
        print(f"An error occurred during chat processing: {e}")
        # Check if the client is None, which means the API key is missing
        if client is None:
            raise HTTPException(
                status_code=503,
                detail="Chatbot is currently unavailable. The API key is not configured."
            )
        # For any other exception, return a generic server error
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred with the chatbot."
        )

@app.post("/api/diagnostics")
def save_diagnostic(request: DiagnosticSaveRequest, current_user: str = Depends(get_current_user)):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute(
        "INSERT INTO diagnostics (username, symptoms, disease, confidence) VALUES (?, ?, ?, ?)",
        (current_user, json.dumps(request.symptoms), request.disease, request.confidence)
    )
    conn.commit()
    conn.close()
    return {"message": "Diagnostic saved successfully"}

@app.get("/api/diagnostics")
def get_diagnostics_history(current_user: str = Depends(get_current_user)):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute(
        "SELECT symptoms, disease, confidence, timestamp FROM diagnostics WHERE username = ? ORDER BY timestamp DESC",
        (current_user,)
    )
    rows = c.fetchall()
    conn.close()
    
    history = []
    for row in rows:
        history.append({
            "symptoms": json.loads(row[0]),
            "disease": row[1],
            "confidence": row[2],
            "timestamp": row[3]
        })
    return {"history": history}

if __name__ == "__main__":
    import uvicorn
    import os
    # Bind to PORT if defined, otherwise default to 8000
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run("app:app", host="0.0.0.0", port=port)
