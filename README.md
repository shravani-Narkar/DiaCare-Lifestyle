# DiaCare Lifestyle 🩺

**An AI-powered diabetes lifestyle management and retinal health monitoring platform.**

## 📌 Overview

DiaCare Lifestyle is a patient-centric healthcare application designed to support individuals in managing their everyday diabetes-related routines while maintaining a history of retinal health screenings.

The platform combines deep learning, nutrition analysis, lifestyle tracking, medication reminders and health-record visualization into one centralized system.

The goal is to make everyday health management more accessible, understandable and consistent for patients and their caregivers.

## 🎯 Key Features

### 1. DiaRetina – AI Retinal Screening
- Retinal image classification using Convolutional Neural Networks (CNN).
- Transfer learning using pretrained MobileNetV2.
- Five-level diabetic retinopathy severity classification using the APTOS 2019 dataset.
- Simple retinal screening report explanations.
- Multilingual report support.

### 2. Smart Nutrition Analyzer
- Approximate calorie, protein, carbohydrate and fat estimation.
- Parses an Indian meal description, looks up nutrition values from a dataset and reports Glycemic Index
- Balanced meal recommendations.

### 3. Daily Routine & Medication Manager
- Medication reminders based strictly on user-provided prescriptions.
- HbA1c and retinal screening appointment reminders.
- Appointment and medication history.

### 4. Lifestyle & Stress Companion
- Exercise and yoga education.
- Food-planning guidance.
- Relaxation activities and interactive games.

### 5. Health History & Progress Dashboard
- Glucose monitoring and historical trend visualization.
- Retinal screening history.
- Nutrition and lifestyle records.
- Personalized educational suggestions based on recorded information.

## 🧠 AI/ML Approach

**Primary model:** MobileNetV2

**Dataset:** APTOS 2019 Blindness Detection

**Classification labels:**
- Grade 0 – No DR
- Grade 1 – Mild
- Grade 2 – Moderate
- Grade 3 – Severe
- Grade 4 – Proliferative DR

The project uses transfer learning to adapt pretrained CNN architectures to retinal image classification.

## 🛠️ Technology Stack

| Component | Technology |
|---|---|
| Programming | Python |
| Deep Learning | TensorFlow / Keras, MobileNetV2 (transfer learning) |
| Image Processing | OpenCV, Pillow |
| Data Processing | Pandas, NumPy, Rapidfuzz |
| Visualization | Matplotlib, Seaborn |
| OCR | Tesseract, pytesseract, Pillow, pypdfium2 |
| Model Evaluation | Scikit-learn |
| Meal Parsing | Google Gemini API (food parsing and suggestions only; nutrition maths is done in Python from the dataset) |
| Frontend | Streamlit |
| Notifications | Web Push (VAPID, service worker), SMTP email |
| PWA server | Flask |
| Games | JavaScript inside Streamlit components |
| Hosting target | Render |

## Setup (Windows)
 
### 1. Prerequisites
- Python 3.10 or newer
- [Tesseract OCR](https://github.com/UB-Mannheim/tesseract/wiki). The default install location `C:\Program Files\Tesseract-OCR` is detected automatically. Otherwise set `TESSERACT_CMD` in `.env`.
 
### 2. Install
```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```
 
### 3. Configure
Copy `.env.example` to `.env` and fill it in. Never commit `.env`.
 
Generate your Web Push keys once and paste the output into `.env`:
```
python generate_vapid.py
```
 
### 4. Run (three separate terminals, each with the venv activated)
 
| Terminal | Command | Purpose |
|---|---|---|
| 1 | `streamlit run app.py` | The application |
| 2 | `python worker.py` | Sends reminders, even when the site is closed |
| 3 | `python -m pwa_server.app` | Phone notification setup page (http://localhost:5001) |
 
### 5. Run the tests
```
python -m tests.test_routine
```
 
---
 
## Environment variables
 
See `.env.example`. Summary:
 
| Variable | Used for |
|---|---|
| `GEMINI_API_KEY`, `GEMINI_MODEL` | Smart Nutrition meal parsing |
| `DATABASE_URL` | Leave empty for local SQLite; set a Postgres URL in production |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM` | Email reminders |
| `VAPID_PRIVATE_KEY`, `VAPID_PUBLIC_KEY`, `VAPID_SUBJECT` | Web Push |
| `PWA_URL`, `PWA_SETUP_CODE` | Phone setup page and its access code |
| `TESSERACT_CMD` | Only if Tesseract is not found automatically |
 
---

## 🔮 Planned Integrations

The following technologies are planned for future development:

- **Grok API:** Alternate LLM provider for fallback support when the primary API is unavailable, overloaded or has exhausted its usage quota.
- **LangGraph:** Workflow orchestration for coordinating multi-step AI tasks where necessary.

These integrations will be introduced incrementally based on actual application requirements.

## 📂 Project Structure

```text
DiaCare-Lifestyle/
├── DiaRetina/
├── Smart_Nutrition/
├── Routine_Manager/
├── Lifestyle_Companion/
├── Health_Dashboard/
├── database/
└── README.md
```

## 🚧 Development Status

The project is being developed incrementally.

- [x] APTOS dataset exploration
- [x] Retinal image preprocessing
- [x] MobileNetV2 implementation
- [x] Model training and evaluation
- [x] Multilingual retinal report generation
- [x] Smart nutrition analyzer
- [ ] Medication and routine manager
- [x] Lifestyle companion
- [ ] Database integration
- [ ] Health history dashboard

## Disclaimer
 
DiaCare Lifestyle provides general educational information and reminder tools only. It does not replace professional medical advice, diagnosis or treatment.

## 👩‍💻 Project Development

This project is being developed as part of an Artificial Intelligence and Data Science learning journey, with an emphasis on practical CNN implementation, transfer learning, data management and healthcare-focused AI applications.

**Project Name:** DiaCare Lifestyle

**Primary Focus:** AI-based retinal screening and diabetes lifestyle management.
