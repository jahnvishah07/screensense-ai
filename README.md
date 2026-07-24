# ScreenSense AI

ScreenSense AI is an AI-powered visual troubleshooting assistant that analyzes screenshots, identifies technical problems, extracts relevant screen text, and provides beginner-friendly troubleshooting guidance.

Instead of manually searching error messages, users can upload one or multiple screenshots and let ScreenSense analyze the visual context of the problem.

##  Features

-  Upload one or multiple screenshots
-  Extract text from screenshots using OCR
-  Analyze screenshots using Google Gemini
-  Detect common technical errors locally
-  Generate step-by-step troubleshooting solutions
-  Continue troubleshooting with follow-up messages
-  Upload additional screenshots during follow-up troubleshooting
-  Retry AI analysis when the Gemini API is temporarily unavailable
-  Secure API key handling using environment variables

##  How It Works

ScreenSense AI uses a multi-stage troubleshooting pipeline:

1. The user uploads one or more screenshots.
2. ScreenSense processes the images.
3. OCR extracts visible text from the screenshots.
4. Local analysis searches for recognizable technical errors.
5. Google Gemini analyzes the screenshots and extracted context.
6. ScreenSense generates a structured troubleshooting report.
7. The user can continue the troubleshooting conversation with new information or screenshots.

## Tech Stack

- Python
- Streamlit
- Google Gemini API
- Google GenAI SDK
- Tesseract OCR
- OpenCV
- Pillow
- NumPy
- python-dotenv

## Installation

### 1. Clone the repository

```bash
git clone YOUR_REPOSITORY_URL
cd screensense-ai
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

### 3. Activate the virtual environment

Windows:

```bash
.venv\Scripts\activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure the Gemini API key

Create a `.env` file in the root directory:

```env
GEMINI_API_KEY=your_actual_gemini_api_key
```

Never commit your real `.env` file or API key to GitHub.

The repository contains `.env.example` as a template.

### 6. Run ScreenSense AI

```bash
streamlit run app.py
```

Then open the local Streamlit application in your browser.

## Environment Variables

ScreenSense AI requires:

```env
GEMINI_API_KEY=your_gemini_api_key_here
```

Your real API key should only be stored inside `.env`.

## 🚀 Future Improvements

- Support additional AI providers
- Improve local error classification
- Add troubleshooting history
- Export troubleshooting reports
- Add more advanced screenshot comparison
- Improve OCR accuracy
- Deploy ScreenSense AI online
