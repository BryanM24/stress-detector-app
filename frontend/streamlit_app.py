import streamlit as st
import requests, io, os
from PIL import Image
import base64
import pandas as pd
import matplotlib.pyplot as plt

API_URL = os.getenv('API_URL', 'http://localhost:8000')

st.set_page_config(page_title='Stress Dashboard', layout='wide')

if 'token' not in st.session_state:
    st.session_state['token'] = None

st.title('Stress & Depression Dashboard (Privado)')

with st.sidebar:
    st.header('Cuenta')
    col1, col2 = st.columns([2,1])
    username = col1.text_input('Usuario')
    password = col2.text_input('Contraseña', type='password')
    if st.button('Iniciar sesión'):
        r = requests.post(f'{API_URL}/token', data={'username':username,'password':password})
        if r.status_code==200:
            st.session_state['token'] = r.json().get('access_token')
            st.success('Conectado')
        else:
            st.error('Credenciales inválidas')
    if st.button('Registrarse'):
        alias = st.text_input('Alias (opcional)')
        r = requests.post(f'{API_URL}/register', data={'username':username,'password':password,'alias':alias})
        if r.status_code==200:
            st.success('Registrado. Ahora inicia sesión')
        else:
            st.error('Error registro: '+str(r.text))
    if st.button('Modo anónimo'):
        st.session_state['token'] = None
        st.info('Modo anónimo activado')

st.header('Captura en vivo')
col1, col2 = st.columns([2,1])
with col1:
    st.subheader('Webcam')
    # simple upload or paste image
    img_file = st.file_uploader('Sube un frame (o usa la cámara desde el navegador)', type=['jpg','jpeg','png'])
    if img_file is not None:
        img = Image.open(img_file).convert('RGB')
        st.image(img, width=320)
        buf = io.BytesIO(); img.save(buf, format='JPEG'); buf.seek(0)
        headers = {}
        if st.session_state['token']:
            headers['Authorization'] = 'Bearer ' + st.session_state['token']
        resp = requests.post(f'{API_URL}/predict', files={'file':('frame.jpg', buf, 'image/jpeg')}, headers=headers)
        if resp.status_code==200:
            data = resp.json()
            st.metric('Stress', f"{data['stress']:.2f}")
            st.metric('Depression', f"{data['depression']:.2f}")
        else:
            st.error('Error al predecir')
with col2:
    st.subheader('Últimas predicciones')
    if st.session_state['token']:
        headers = {'Authorization':'Bearer '+st.session_state['token']}
        r = requests.get(f'{API_URL}/user/history', headers=headers)
        if r.status_code==200:
            df = pd.DataFrame(r.json())
            if not df.empty:
                st.line_chart(df.set_index('timestamp')[['stress','depression']])
                st.table(df.head(10))
            else:
                st.info('Sin historial aún')
    else:
        st.info('Inicia sesión para ver historial privado')

st.header('Dashboard de usuario')
if st.session_state['token']:
    headers = {'Authorization':'Bearer '+st.session_state['token']}
    r = requests.get(f'{API_URL}/user/stats', headers=headers)
    if r.status_code==200:
        stats = r.json()
        st.write('Estadísticas personales')
        st.metric('Promedio Stress', f"{stats.get('stress_mean',0):.2f}")
        st.metric('Promedio Depresión', f"{stats.get('depression_mean',0):.2f}")
        st.write(stats)
    else:
        st.error('No se pudo obtener estadísticas')

st.header('Enviar feedback (mejora el modelo)')
if st.session_state['token']:
    st.write('Califica cómo te sientes (0-1)')
    s = st.slider('Stress (0-1)', 0.0, 1.0, 0.5)
    d = st.slider('Depression (0-1)', 0.0, 1.0, 0.5)
    c = st.text_area('Comentario (opcional)')
    if st.button('Enviar feedback'):
        headers = {'Authorization':'Bearer '+st.session_state['token']}
        r = requests.post(f'{API_URL}/feedback', data={'stress':s,'depression':d,'comment':c}, headers=headers)
        if r.status_code==200:
            st.success('Feedback guardado. Se usará para mejorar tu modelo')
        else:
            st.error('Error al enviar feedback')
else:
    st.info('Inicia sesión para enviar feedback')
