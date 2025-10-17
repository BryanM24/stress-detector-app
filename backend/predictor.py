# Replace this with real PyTorch inference in cloud. This is a placeholder that returns heuristic scores.
from PIL import Image
import io, numpy as np

def preprocess_image(img_bytes):
    img = Image.open(io.BytesIO(img_bytes)).convert('RGB')
    img = img.resize((224,224))
    arr = np.array(img).astype(float)/255.0
    return arr

def predict_from_image_bytes(img_bytes: bytes):
    try:
        arr = preprocess_image(img_bytes)
    except Exception:
        return 0.0, 0.0
    mean = arr.mean()
    # dummy mapping
    stress = float(max(0.0, min(1.0, 1.0 - mean)))
    depression = float(max(0.0, min(1.0, 1.0 - mean*0.9)))
    return stress, depression

def save_prediction_record(db, user_id: int, stress: float, depression: float):
    from models import Prediction, Session as UserSession
    sess = UserSession(user_id=user_id)
    db.add(sess); db.commit(); db.refresh(sess)
    pred = Prediction(session_id=sess.id, user_id=user_id, stress_score=stress, depression_score=depression)
    db.add(pred); db.commit(); db.refresh(pred)
    return pred
