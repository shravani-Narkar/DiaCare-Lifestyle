import tensorflow as tf
import numpy as np
from pathlib import Path

MODEL_PATH = Path("DiaRetina/models/diaretina_mobilenetv2.h5")


def load_model():
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"Model not found: {MODEL_PATH}")

    model = tf.keras.models.load_model(
        MODEL_PATH,
        compile=False
    )

    return model

def preprocess_image(image_path):

    image_path = Path(image_path)

    if not image_path.exists():
        raise FileNotFoundError(f"Image not found: {image_path}")

    image = tf.io.read_file(str(image_path))
    image = tf.image.decode_png(image, channels=3)
    image = tf.image.resize(image, [224, 224])

    image = tf.keras.applications.mobilenet_v2.preprocess_input(image)

    image = tf.expand_dims(image, axis=0)

    return image

def predict_image(image_path):

    model = load_model()

    image = preprocess_image(image_path)

    predictions = model.predict(image, verbose=0)

    predicted_grade = int(np.argmax(predictions[0]))

    confidence = float(np.max(predictions[0])) * 100

    return {
        "grade": predicted_grade,
        "confidence": round(confidence, 2),
        "probabilities": predictions[0].tolist()
    }

def analyze_retina(image_path, language="en", eye="right"):

    from translation import get_translation

    prediction = predict_image(image_path)

    report = get_translation(
        prediction["grade"],
        language,
        eye
    )

    return {
        "prediction": prediction,
        "report": report
    }