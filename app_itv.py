import datetime
import streamlit as st
from supabase import create_client

st.set_page_config(page_title="ITV Nº 2 Ferrol FAS", page_icon="🚗", layout="centered")

# --- CONEXIÓN A LA BASE DE DATOS EN LA NUBE ---
URL_SUPABASE = st.secrets["SUPABASE_URL"]
KEY_SUPABASE = st.secrets["SUPABASE_KEY"]
supabase = create_client(URL_SUPABASE, KEY_SUPABASE)

# --- CONTRASEÑAS (Se configuran en Streamlit Cloud para cambiarlas sin tocar código) ---
CLAVE_ACTUAL = st.secrets["CLAVE_USUARIO"]
CLAVE_ADMIN = st.secrets["CLAVE_ADMIN"]

# --- LISTAS DE DATOS ---
CUERPOS = [
    "Armada",
    "Ejército de Tierra",
    "Infantería de Marina",
    "Guardia Civil",
    "Guardia Civil de Tráfico",
    "Cuerpo Nacional de Policía",
    "Ejército del Aire",
]

# Generar tramos de 15 min de 09:00 a 13:45 (última cita acaba a las 14:00)
TRAMOS = []
hora_inicio = datetime.datetime(2000, 1, 1, 9, 0)
hora_fin = datetime.datetime(2000, 1, 1, 14, 0)
while hora_inicio < hora_fin:
    TRAMOS.append(hora_inicio.strftime("%H:%M"))
    hora_inicio += datetime.timedelta(minutes=15)

# --- CONTROL DE ACCESO ---
if "autenticado" not in st.session_state:
    st.session_state.autenticado = False
    st.session_state.es_admin = False

if not st.session_state.autenticado:
    st.title("🔐 Acceso Estación ITV Nº 2 - Ferrol (FAS)")
    clave = st.text_input("Introduce la contraseña facilitada:", type="password")
    if st.button("Entrar"):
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
st.title("📅 Cita Previa - ITV Nº 2 Ferrol (FAS)")

fecha_sel = st.date_input(
    "Selecciona el día de la cita:",
    min_value=datetime.date.today(),
    format="DD/MM/YYYY",
)

# Bloquear fines de semana (5 = Sábado, 6 = Domingo)
if fecha_sel.weekday() >= 5:
    st.warning("⚠️ La estación permanece cerrada los fines de semana. Selecciona un día laborable.")
    st.stop()

fecha_str = fecha_sel.strftime("%Y-%m-%d")

# Consultar citas ocupadas en Supabase
respuesta = supabase.table("citas").select("hora, cuerpo, matricula").eq("fecha", fecha_str).execute()
ocupadas = {fila["hora"]: (fila["cuerpo"], fila["matricula"]) for fila in respuesta.data}

st.subheader(f"Horarios disponibles para el {fecha_sel.strftime('%d/%m/%Y')}")

cols = st.columns(4)
if "hora_seleccionada" not in st.session_state:
    st.session_state.hora_seleccionada = None

for i, tramo in enumerate(TRAMOS):
    with cols[i % 4]:
        if tramo in ocupadas:
            st.button(f"⛔ {tramo}", key=tramo, disabled=True, use_container_width=True)
        else:
            if st.button(f"✅ {tramo}", key=tramo, use_container_width=True):
                st.session_state.hora_seleccionada = tramo

# --- FORMULARIO DE RESERVA ---
if st.session_state.hora_seleccionada and st.session_state.hora_seleccionada not in ocupadas:
    st.divider()
    st.subheader(f"Reservar cita a las {st.session_state.hora_seleccionada}")
    with st.form("form_reserva"):
        cuerpo = st.selectbox("Selecciona el Cuerpo:", CUERPOS)
        matricula = st.text_input("Matrícula Oficial (ej. ET-12345, FN-1234):").upper().strip()
        enviar = st.form_submit_button("Confirmar y Guardar Cita")

        if enviar:
            if not matricula:
                st.error("Debes introducir la matrícula oficial.")
            else:
                # Comprobar de nuevo justo antes de guardar por si otro usuario se adelantó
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
                    st.success(f"✅ Cita guardada para {matricula} ({cuerpo}) a las {st.session_state.hora_seleccionada}.")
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
