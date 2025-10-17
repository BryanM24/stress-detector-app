# Incremental training placeholder. In production, implement real fine-tuning using PyTorch.
import os

def incremental_train_for_user(user_id, data_folder, out_path):
    # data_folder should contain images and labels.csv provided by the user or collected with feedback
    print('Pretend training for user', user_id)
    # write a marker file to indicate per-user model
    with open(out_path, 'wb') as f:
        f.write(b'USERMODEL'+str(user_id).encode())
    return out_path

def update_with_feedback(db, user_id, feedback):
    # Save feedback in DB and decide when to trigger incremental training
    from models import Feedback
    fb = Feedback(user_id=user_id, stress_feedback=feedback.get('stress'), depression_feedback=feedback.get('depression'), comment=feedback.get('comment'))
    db.add(fb); db.commit(); db.refresh(fb)
    return fb
