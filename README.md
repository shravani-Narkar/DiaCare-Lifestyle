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
- ResNet50 model comparison.
- Five-level diabetic retinopathy severity classification using the APTOS 2019 dataset.
- Simple retinal screening report explanations.
- Multilingual report support.

### 2. Home Eye Check
- Optional basic vision self-assessment.
- Simple home-based visual checks.

### 3. Smart Nutrition Analyzer
- Voice-based food logging.
- Approximate calorie, protein, carbohydrate and fat estimation.
- Glycemic Index (GI) awareness and food suggestions.
- Approximate portion-size estimation.
- Balanced meal recommendations.

### 4. Daily Routine & Medication Manager
- Medication reminders based strictly on user-provided prescriptions.
- Meal, sleep and exercise scheduling.
- HbA1c and retinal screening appointment reminders.
- Appointment and medication history.

### 5. Lifestyle & Stress Companion
- Exercise and yoga education.
- Food-planning guidance.
- Relaxation activities and interactive games.
- Healthy lifestyle habit tracking.

### 6. Health History & Progress Dashboard
- Glucose monitoring and historical trend visualization.
- Retinal screening history.
- Nutrition and lifestyle records.
- Personalized educational suggestions based on recorded information.

## 🧠 AI/ML Approach

**Primary model:** MobileNetV2

**Comparison model:** ResNet50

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
| Deep Learning | TensorFlow, Keras |
| Image Processing | OpenCV, Pillow |
| Data Processing | Pandas, NumPy |
| Visualization | Matplotlib, Seaborn |
| Model Evaluation | Scikit-learn |
| Frontend | Streamlit |
| Database | MySQL |
| Backend | Flask / FastAPI |

## 🔮 Planned Integrations

The following technologies are planned for future development:

- **Google Gemini API:** Primary LLM provider for natural-language interaction, food logging assistance and prescription information extraction, subject to user verification.
- **Grok API:** Alternate LLM provider for fallback support when the primary API is unavailable, overloaded or has exhausted its usage quota.
- **LangGraph:** Workflow orchestration for coordinating multi-step AI tasks where necessary.

These integrations will be introduced incrementally based on actual application requirements.

## 📂 Project Structure

```text
DiaCare-Lifestyle/
├── DiaRetina/
├── Home_Eye_Check/
├── Smart_Nutrition/
├── Routine_Manager/
├── Lifestyle_Companion/
├── Health_Dashboard/
├── database/
├── docs/
└── README.md
```

## 🚧 Development Status

The project is being developed incrementally.

- [x] APTOS dataset exploration
- [x] Retinal image preprocessing
- [x] MobileNetV2 implementation
- [x] Model training and evaluation
- [ ] ResNet50 comparison
- [x] Multilingual retinal report generation
- [ ] Home eye-check module
- [x] Smart nutrition analyzer
- [ ] Medication and routine manager
- [x] Lifestyle companion
- [ ] Database integration
- [x] Health history dashboard

## 🔒 Healthcare & Safety Considerations

DiaCare Lifestyle is an educational and health-management project, not a replacement for professional medical diagnosis or treatment.

- AI-generated retinal screening results are not definitive diagnoses.
- Medication schedules must follow the user's prescription.
- Nutrition values and GI estimates are approximate.
- Home eye checks cannot rule out diabetic retinopathy.
- Patient health records must be handled with appropriate privacy and security protections.

## 👩‍💻 Project Development

This project is being developed as part of an Artificial Intelligence and Data Science learning journey, with an emphasis on practical CNN implementation, transfer learning, data management and healthcare-focused AI applications.

**Project Name:** DiaCare Lifestyle

**Primary Focus:** AI-based retinal screening and diabetes lifestyle management.
