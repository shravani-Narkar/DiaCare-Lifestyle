
import streamlit as st
import sys
import tempfile
from pathlib import Path

SRC_PATH = Path(__file__).parent / "src"
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

from predict import analyze_retina

UI_TEXT = {
    "English": {
        "title": "DiaRetina",
        "caption": "AI-assisted diabetic retinal screening | Academic prototype",
        "eye": "Select Eye",
        "right": "Right Eye",
        "left": "Left Eye",
        "language": "Report Language",
        "upload": "Upload Retinal Image",
        "uploaded": "Uploaded retinal image",
        "analyze": "Analyze Retina",
        "analyzing": "Analyzing retinal image...",
        "success": "Analysis completed successfully!",
        "result": "Retinal Screening Result",
        "grade": "Predicted DR Grade",
        "report": "Your Screening Report",
        "actions": "Recommended Next Steps",
        "limitation": "Important Screening Information",
        "disclaimer": "Medical Disclaimer",
        "upload_hint": "Please upload a retinal image to begin.",
        "error": "Analysis failed"
    },
    "Hindi": {
        "title": "डायरेटिना",
        "caption": "डायबिटिक रेटिनोपैथी की AI-सहायता प्राप्त जाँच | शैक्षणिक प्रोटोटाइप",
        "eye": "आँख चुनें",
        "right": "दाईं आँख",
        "left": "बाईं आँख",
        "language": "रिपोर्ट की भाषा",
        "upload": "रेटिना की तस्वीर अपलोड करें",
        "uploaded": "अपलोड की गई रेटिना की तस्वीर",
        "analyze": "रेटिना की जाँच करें",
        "analyzing": "रेटिना की तस्वीर की जाँच हो रही है...",
        "success": "जाँच सफलतापूर्वक पूरी हुई!",
        "result": "रेटिना जाँच का परिणाम",
        "grade": "डायबिटिक रेटिनोपैथी का अनुमानित स्तर",
        "report": "आपकी जाँच रिपोर्ट",
        "actions": "आगे क्या करें",
        "limitation": "जाँच से जुड़ी महत्वपूर्ण जानकारी",
        "disclaimer": "चिकित्सकीय अस्वीकरण",
        "upload_hint": "शुरू करने के लिए रेटिना की तस्वीर अपलोड करें।",
        "error": "जाँच पूरी नहीं हो सकी"
    },
    "Marathi": {
        "title": "डायरेटिना",
        "caption": "डायबेटिक रेटिनोपॅथीसाठी AI-सहाय्यित तपासणी | शैक्षणिक प्रोटोटाइप",
        "eye": "डोळा निवडा",
        "right": "उजवा डोळा",
        "left": "डावा डोळा",
        "language": "अहवालाची भाषा",
        "upload": "रेटिनाचा फोटो अपलोड करा",
        "uploaded": "अपलोड केलेला रेटिनाचा फोटो",
        "analyze": "रेटिनाची तपासणी करा",
        "analyzing": "रेटिनाच्या फोटोची तपासणी सुरू आहे...",
        "success": "तपासणी यशस्वीरीत्या पूर्ण झाली!",
        "result": "रेटिना तपासणीचा निकाल",
        "grade": "डायबेटिक रेटिनोपॅथीचा अंदाजित स्तर",
        "report": "तुमचा तपासणी अहवाल",
        "actions": "पुढे काय करावे",
        "limitation": "तपासणीविषयी महत्त्वाची माहिती",
        "disclaimer": "वैद्यकीय अस्वीकरण",
        "upload_hint": "सुरू करण्यासाठी रेटिनाचा फोटो अपलोड करा.",
        "error": "तपासणी पूर्ण होऊ शकली नाही"
    }
}

LANGUAGE_CODES = {
    "English": "en",
    "Hindi": "hi",
    "Marathi": "mr"
}


def render():
    language = st.selectbox(
        "Report Language / रिपोर्ट की भाषा / अहवालाची भाषा",
        ["English", "Hindi", "Marathi"],
        key="retina_language"
    )

    labels = UI_TEXT[language]

    st.title(f"💜 {labels['title']}")
    st.caption(labels["caption"])
    st.divider()

    eye = st.selectbox(
        labels["eye"],
        ["right", "left"],
        format_func=lambda x: labels[x],
        key="retina_eye"
    )

    uploaded_file = st.file_uploader(
        labels["upload"],
        type=["png"],
        key="retina_upload"
    )

    if uploaded_file:
        st.image(
            uploaded_file,
            caption=labels["uploaded"],
            width=350
        )

        if st.button(labels["analyze"], type="primary"):
            temp_path = None

            try:
                with tempfile.NamedTemporaryFile(
                    suffix=".png", delete=False
                ) as temp:
                    temp.write(uploaded_file.getvalue())
                    temp_path = Path(temp.name)

                with st.spinner(labels["analyzing"]):
                    result = analyze_retina(
                        temp_path,
                        LANGUAGE_CODES[language],
                        eye
                    )

                prediction = result["prediction"]
                report = result["report"]

                st.success(labels["success"])
                st.subheader(labels["result"])

                st.metric(
                    labels["grade"],
                    f"{report['grade_name']} "
                    f"(Grade {prediction['grade']})"
                )

                st.subheader(labels["report"])
                st.write(report["comment"])

                st.subheader(labels["actions"])
                for action in report["what_to_do"]:
                    st.write(f"• {action}")

                st.info(report["screening_limitation"])
                st.warning(report["disclaimer"])

            except Exception as e:
                st.error(f"{labels['error']}: {e}")

            finally:
                if temp_path and temp_path.exists():
                    temp_path.unlink()

    else:
        st.info(labels["upload_hint"])
