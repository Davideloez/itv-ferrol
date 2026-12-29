import datetime
import os
import streamlit as st
from supabase import create_client

st.set_page_config(page_title="ITV Nº 2 Ferrol FAS", page_icon="⚓", layout="centered")

# --- ESTILO PROFESIONAL (FONDO NAVAL, TARJETA BLANCA Y OCULTAR MENÚS) ---
st.markdown("""
    <style>
    /* Ocultar barra superior y pie de página de Streamlit */
    #MainMenu {visibility: hidden;}
    header {visibility: hidden;}
    footer {visibility: hidden;}
    
    /* Fondo degradado azul marino institucional */
    .stApp {
        background: linear-gradient(135deg, #001f3f 0%, #003366 100%);
    }
    
    /* Contenedor principal tipo tarjeta blanca */
    .block-container {
        background-color: #ffffff;
        padding: 2.5rem 2rem;
        border-radius: 15px;
        box-shadow: 0 10px 25px rgba(0, 0, 0, 0.35);
        margin-top: 2rem;
        margin-bottom: 2rem;
    }
    
    /* Títulos en azul marino */
    h1, h2, h3 {
        color: #002147 !important;
        text-align: center;
    }
    </style>
""", unsafe_allow_html=True)

# --- CONEXIÓN A SUPABASE ---
URL_SUPABASE = st.secrets["SUPABASE_URL"]
KEY_SUPABASE = st.secrets["SUPABASE_KEY"]
supabase = create_client(URL_SUPABASE, KEY_SUPABASE)

CLAVE_ACTUAL = st.secrets["CLAVE_USUARIO"]
CLAVE_ADMIN = st.secrets["CLAVE_ADMIN"]

CUERPOS = [
    "Armada",
    "Ejército de Tierra",
    "Infantería de Marina",
    "Guardia Civil",
    "Guardia Civil de Tráfico",
    "Cuerpo Nacional de Policía",
    "Ejército del Aire",
]

TRAMOS = []
hora_inicio = datetime.datetime(2000, 1, 1, 9, 0)
hora_fin = datetime.datetime(2000, 1, 1, 14, 0)
while hora_inicio < hora_fin:
    TRAMOS.append(hora_inicio.strftime("%H:%M"))
    hora_inicio += datetime.timedelta(minutes=15)

# --- FUNCIÓN PARA MOSTRAR CABECERA CON LOGO ---
def mostrar_cabecera():
    if os.path.exists("logo_armada.png"):
        col1, col2, col3 = st.columns([1.3, 1, 1.3])
        with col2:
            st.image("logo_armada.png", use_container_width=True)
    st.markdown("<p style='text-align: center; color: #555; font-weight: 600; margin-bottom: 0;'>MINISTERIO DE DEFENSA · ARMADA</p>", unsafe_allow_html=True)

# --- CONTROL DE ACCESO ---
if "autenticado" not in st.session_state:
    st.session_state.autenticado = False
    st.session_state.es_admin = False

if not st.session_state.autenticado:
    mostrar_cabecera()
    st.title("Estación ITV Nº 2 - Ferrol (FAS)")
    st.markdown("<p style='text-align: center; color: #666;'>Sistema de Gestión de Cita Previa</p>", unsafe_allow_html=True)
    
    clave = st.text_input("Introduce la contraseña facilitada:", type="password")
    if st.button("Acceder al sistema", use_container_width=True, type="primary"):
        if clave == CLAVE_ACTUAL:
            st.session_state.autenticado = True
            st.rerun()
        elif clave == CLAVE_ADMIN:
            st.session_state.autenticado = True
            st.session_state.es_admin = True
            st.rerun()
        else:
            st.error("Contraseña incorrecta.")
    st.stop()

# --- APLICACIÓN PRINCIPAL ---
mostrar_cabecera()
st.title("Cita Previa - ITV Nº 2 Ferrol")

fecha_sel = st.date_input(
    "Selecciona el día de la cita:",
    min_value=datetime.date.today(),
    format="DD/MM/YYYY",
)

if fecha_sel.weekday() >= 5:
    st.warning("⚠️ La estación permanece cerrada los fines de semana. Selecciona un día laborable.")
    st.stop()

fecha_str = fecha_sel.strftime("%Y-%m-%d")

respuesta = supabase.table("citas").select("hora, cuerpo, matricula").eq("fecha", fecha_str).execute()
ocupadas = {fila["hora"]: (fila["cuerpo"], fila["matricula"]) for fila in respuesta.data}

st.subheader(f"Horarios disponibles — {fecha_sel.strftime('%d/%m/%Y')}")

cols = st.columns(4)
if "hora_seleccionada" not in st.session_state:
    st.session_state.hora_seleccionada = None

for i, tramo in enumerate(TRAMOS):
    with cols[i % 4]:
        if tramo in ocupadas:
            st.button(f"⛔ {tramo}", key=tramo, disabled=True, use_container_width=True)
        else:
            if st.button(f"🕒 {tramo}", key=tramo, use_container_width=True):
                st.session_state.hora_seleccionada = tramo

# --- FORMULARIO DE RESERVA ---
if st.session_state.hora_seleccionada and st.session_state.hora_seleccionada not in ocupadas:
    st.divider()
    st.subheader(f"Confirmar reserva a las {st.session_state.hora_seleccionada}")
    with st.form("form_reserva"):
        cuerpo = st.selectbox("Selecciona el Cuerpo:", CUERPOS)
        matricula = st.text_input("Matrícula Oficial (ej. FN-1234, ET-12345):").upper().strip()
        enviar = st.form_submit_button("Guardar Cita", type="primary", use_container_width=True)

        if enviar:
            if not matricula:
                st.error("Debes introducir la matrícula oficial.")
            else:
                check = (
                    supabase.table("citas")
                    .select("id")
                    .eq("fecha", fecha_str)
                    .eq("hora", st.session_state.hora_seleccionada)
                    .execute()
                )
                if check.data:
                    st.error("❌ Ese horario acaba de ser reservado por otro usuario. Elige otro.")
                else:
                    supabase.table("citas").insert({
                        "fecha": fecha_str,
                        "hora": st.session_state.hora_seleccionada,
                        "cuerpo": cuerpo,
                        "matricula": matricula,
                    }).execute()
                    st.success(f"✅ Cita confirmada para {matricula} ({cuerpo}) a las {st.session_state.hora_seleccionada}.")
                    st.session_state.hora_seleccionada = None
                    st.rerun()

# --- PANEL DE ADMINISTRADOR ---
if st.session_state.es_admin:
    st.divider()
    st.subheader("🛠️ Panel de Administración (Citas del día)")
    if ocupadas:
        for h, (cp, mat) in sorted(ocupadas.items()):
            col1, col2 = st.columns([4, 1])
            col1.write(f"**{h}** — {cp} | Matrícula: `{mat}`")
            if col2.button("Borrar", key=f"del_{h}"):
                supabase.table("citas").delete().eq("fecha", fecha_str).eq("hora", h).execute()
                st.rerun()
    else:
        st.info("No hay citas registradas para este día.")
