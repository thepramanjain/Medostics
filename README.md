# Medostics — AI Symptom Checker & Medical Bay

Medostics is a high-performance diagnostic engine designed for the AeroSpace-G Medical Bay. It leverages machine learning to analyze symptoms and provide potential medical diagnoses with confidence scores, complemented by an AI-powered medical assistant.

## 🚀 Features

- **Advanced Diagnostics**: Trained on extensive medical datasets to identify 40+ unique conditions.
- **AI Medical Assistant**: Integrated with OpenAI's GPT-4o-mini for real-time health inquiries.
- **Interactive Frontend**: Modern, responsive UI built with React, Vite, and Framer Motion.
- **Secure Authentication**: JWT-based authentication for crew member data privacy.
- **Visualization**: Diagnostic history and confidence metrics visualization.

## 🛠️ Tech Stack

- **Backend**: FastAPI (Python)
- **Frontend**: React, Tailwind CSS, Framer Motion
- **Machine Learning**: Scikit-learn, Pandas, Joblib
- **Database**: SQLite
- **AI**: OpenAI API

## 📦 Installation

### Prerequisites
- Python 3.10+
- Node.js & npm

### Backend Setup
1. Clone the repository:
   ```bash
   git clone https://github.com/thepramanjain/Medostics.git
   cd Medostics
   ```
2. Create and activate a virtual environment:
   ```bash
   python -m venv .venv
   source .venv/bin/activate # Windows: .venv\Scripts\activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Configure environment variables in a `.env` file:
   ```env
   OPENAI_API_KEY=your_key_here
   SECRET_KEY=your_secret_key
   ```
5. Run the server:
   ```bash
   uvicorn app:app --reload
   ```

### Frontend Setup
1. Navigate to the frontend directory:
   ```bash
   cd vitalcore-frontend
   ```
2. Install dependencies:
   ```bash
   npm install
   ```
3. Start the development server:
   ```bash
   npm run dev
   ```

## 📖 Usage

1. Register or Log in to your crew account.
2. Select your symptoms from the comprehensive list.
3. Review the top diagnostic predictions and confidence levels.
4. Use the AI Assistant for further clarification or general medical advice.

## ⚖️ Disclaimer

Medostics is an AI-driven tool and not a replacement for professional medical judgment. Always consult a qualified healthcare provider for serious medical concerns.

---
*Built for the future of aerospace medical diagnostics.*












































































































































































































































































































