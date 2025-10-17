from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
import os
from models import Base, engine
from auth import get_db, create_user, authenticate_user, create_access_token, get_current_user
from predictor import predict_from_image_bytes, save_prediction_record
from trainer import update_with_feedback

Base.metadata.create_all(bind=engine)
app = FastAPI(title='Stress-Depression Detection API')
app.add_middleware(CORSMiddleware, allow_origins=['*'], allow_methods=['*'], allow_headers=['*'])
app.mount('/static', StaticFiles(directory='static'), name='static')

@app.get('/')
def root():
    return FileResponse('static/index.html')

@app.post('/register')
async def register(username: str = Form(...), password: str = Form(...), alias: str = Form(None), db: Session = Depends(get_db)):
    try:
        user = create_user(db, username=username, password=password, alias=alias)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {'msg':'registered', 'user_id': user.id}

@app.post('/token')
async def login(username: str = Form(...), password: str = Form(...), db: Session = Depends(get_db)):
    user = authenticate_user(db, username, password)
    if not user:
        raise HTTPException(status_code=401, detail='Invalid credentials')
    token = create_access_token({'sub': str(user.id)})
    return {'access_token': token, 'token_type': 'bearer'}

@app.post('/predict')
async def predict(file: UploadFile = File(...), db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    img_bytes = await file.read()
    stress, depression = predict_from_image_bytes(img_bytes)
    user_id = getattr(current_user, 'id', None)
    save_prediction_record(db, user_id=user_id, stress=stress, depression=depression)
    return JSONResponse({'stress': float(stress), 'depression': float(depression)})

@app.get('/user/history')
def user_history(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    if not current_user:
        raise HTTPException(status_code=401, detail='Authentication required')
    from models import Prediction
    preds = db.query(Prediction).filter(Prediction.user_id==current_user.id).order_by(Prediction.timestamp.desc()).limit(500).all()
    return [{'timestamp': p.timestamp.isoformat(), 'stress': p.stress_score, 'depression': p.depression_score} for p in preds]

@app.get('/user/stats')
def user_stats(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    if not current_user:
        raise HTTPException(status_code=401, detail='Authentication required')
    from models import Prediction
    q = db.query(Prediction).filter(Prediction.user_id==current_user.id)
    vals = [ (p.stress_score, p.depression_score) for p in q ]
    if not vals:
        return {'count':0}
    import numpy as np
    arr = np.array(vals)
    return {'count': int(arr.shape[0]), 'stress_mean': float(arr[:,0].mean()), 'depression_mean': float(arr[:,1].mean()), 'stress_max': float(arr[:,0].max()), 'depression_max': float(arr[:,1].max())}

@app.post('/feedback')
async def feedback(stress: float = Form(None), depression: float = Form(None), comment: str = Form(None), db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    if not current_user:
        raise HTTPException(status_code=401, detail='Authentication required')
    fb = update_with_feedback(db, current_user.id, {'stress':stress, 'depression':depression, 'comment':comment})
    return {'msg':'feedback_received'}
