import flet as ft
import os
import sqlite3
import hashlib
import requests
import datetime
import random
import calendar  # <-- Agrega esto aquí
# --- 1. BASE DE DATOS ---
# --- 1. BASE DE DATOS ---
CARPETA_ACTUAL = os.path.dirname(os.path.abspath(__file__))
RUTA_BD = os.path.join(CARPETA_ACTUAL, "peregrinos_biblia.db")

def iniciar_bd():
    con = sqlite3.connect(RUTA_BD, timeout=15)
    # ... deja el resto igual, pero cambia RUTA_BD por RUTA_BD en todas las funciones
    con.execute("CREATE TABLE IF NOT EXISTS usuarios (id INTEGER PRIMARY KEY AUTOINCREMENT, nombre TEXT, usuario TEXT UNIQUE, contrasena TEXT)")
    con.execute("CREATE TABLE IF NOT EXISTS sesion (id INTEGER PRIMARY KEY, usuario TEXT, clave TEXT)")
    con.execute("CREATE TABLE IF NOT EXISTS asistencia (id INTEGER PRIMARY KEY AUTOINCREMENT, usuario TEXT, fecha TEXT, culto TEXT, UNIQUE(usuario, fecha, culto))")
    con.execute("CREATE TABLE IF NOT EXISTS progreso (usuario TEXT, item_id TEXT, PRIMARY KEY(usuario, item_id))")
    con.execute("CREATE TABLE IF NOT EXISTS lecturas (usuario TEXT, libro TEXT, capitulo INTEGER, PRIMARY KEY(usuario, libro, capitulo))")
    con.execute("CREATE TABLE IF NOT EXISTS resultados_quiz (id INTEGER PRIMARY KEY AUTOINCREMENT, usuario TEXT, fecha TEXT, nivel TEXT, aciertos INTEGER, total INTEGER)")
    con.execute("CREATE TABLE IF NOT EXISTS notas_calendario (id INTEGER PRIMARY KEY AUTOINCREMENT, usuario TEXT, fecha TEXT, nota TEXT)")
    con.commit()
    con.close()
def guardar_nota_cal_bd(usuario, fecha_str, nota):
    con = sqlite3.connect(RUTA_BD, timeout=15)
    con.execute("INSERT INTO notas_calendario (usuario, fecha, nota) VALUES (?, ?, ?)", (usuario, fecha_str, nota.strip()))
    con.commit()
    con.close()

def obtener_notas_mes_bd(usuario, mes_anio):
    # mes_anio tiene formato "/12/2026"
    con = sqlite3.connect(RUTA_BD, timeout=15)
    filas = con.execute("SELECT id, fecha, nota FROM notas_calendario WHERE usuario = ? AND fecha LIKE ?", (usuario, f"%{mes_anio}")).fetchall()
    con.close()
    return filas

def registrar_lectura_bd(usuario, libro, capitulo):
    con = sqlite3.connect(RUTA_BD, timeout=15)
    con.execute("INSERT OR IGNORE INTO lecturas (usuario, libro, capitulo) VALUES (?, ?, ?)", (usuario, libro, int(capitulo)))
    con.commit()
    con.close()

def obtener_lecturas_bd(usuario):
    con = sqlite3.connect(RUTA_BD, timeout=15)
    filas = con.execute("SELECT libro, capitulo FROM lecturas WHERE usuario = ?", (usuario,)).fetchall()
    con.close()
    return filas

def guardar_quiz_bd(usuario, nivel, aciertos, total):
    hoy = datetime.date.today().strftime("%d/%m/%Y")
    con = sqlite3.connect(RUTA_BD, timeout=15)
    con.execute("INSERT INTO resultados_quiz (usuario, fecha, nivel, aciertos, total) VALUES (?, ?, ?, ?, ?)", (usuario, hoy, nivel, aciertos, total))
    con.commit()
    con.close()

def obtener_historial_quiz_bd(usuario):
    con = sqlite3.connect(RUTA_BD, timeout=15)
    filas = con.execute("SELECT fecha, nivel, aciertos, total FROM resultados_quiz WHERE usuario = ? ORDER BY id DESC LIMIT 10", (usuario,)).fetchall()
    con.close()
    return filas


def guardar_sesion_bd(usuario, clave):
    con = sqlite3.connect(RUTA_BD)
    con.execute("DELETE FROM sesion")
    if usuario and clave:
        con.execute("INSERT INTO sesion (id, usuario, clave) VALUES (1, ?, ?)", (usuario.strip(), clave))
    con.commit()
    con.close()

def obtener_sesion_bd():
    con = sqlite3.connect(RUTA_BD)
    res = con.execute("SELECT usuario, clave FROM sesion WHERE id = 1").fetchone()
    con.close()
    return res if res else ("", "")

def marcar_progreso_bd(usuario, item_id, activo):
    con = sqlite3.connect(RUTA_BD)
    if activo:
        con.execute("INSERT OR IGNORE INTO progreso (usuario, item_id) VALUES (?, ?)", (usuario, item_id))
    else:
        con.execute("DELETE FROM progreso WHERE usuario = ? AND item_id = ?", (usuario, item_id))
    con.commit()
    con.close()

def obtener_progreso_bd(usuario):
    con = sqlite3.connect(RUTA_BD)
    filas = con.execute("SELECT item_id FROM progreso WHERE usuario = ?", (usuario,)).fetchall()
    con.close()
    return {f[0] for f in filas}

def registrar_asistencia_bd(usuario, culto):
    hoy = datetime.date.today().strftime("%d/%m/%Y")
    try:
        con = sqlite3.connect(RUTA_BD)
        con.execute("INSERT INTO asistencia (usuario, fecha, culto) VALUES (?, ?, ?)", (usuario, hoy, culto))
        con.commit()
        con.close()
        return True, f"¡Asistencia registrada ({hoy})!"
    except sqlite3.IntegrityError:
        return False, "Ya registraste tu asistencia a este culto hoy."

def obtener_asistencias_bd(usuario):
    con = sqlite3.connect(RUTA_BD)
    filas = con.execute("SELECT fecha, culto FROM asistencia WHERE usuario = ? ORDER BY id DESC LIMIT 15", (usuario,)).fetchall()
    con.close()
    return filas
def encriptar(clave):
    return hashlib.sha256(clave.encode()).hexdigest()

def registrar_bd(nombre, usuario, clave):
    try:
        con = sqlite3.connect(RUTA_BD)
        con.execute("INSERT INTO usuarios (nombre, usuario, contrasena) VALUES (?, ?, ?)", (nombre.strip(), usuario.strip().lower(), encriptar(clave)))
        con.commit()
        con.close()
        return True, "¡Registro exitoso! Ya puedes ingresar."
    except sqlite3.IntegrityError:
        return False, "Ese usuario ya existe."
    except Exception as e:
        return False, f"Error: {e}"

def login_bd(usuario, clave):
    con = sqlite3.connect(RUTA_BD)
    res = con.execute("SELECT nombre FROM usuarios WHERE usuario = ? AND contrasena = ?", (usuario.strip().lower(), encriptar(clave))).fetchone()
    con.close()
    return res[0] if res else None





# --- 2. LOS 66 LIBROS ---
LIBROS = {
    "Génesis": (1, 50), "Éxodo": (2, 40), "Levítico": (3, 27), "Números": (4, 36),
    "Deuteronomio": (5, 34), "Josué": (6, 24), "Jueces": (7, 21), "Rut": (8, 4),
    "1 Samuel": (9, 31), "2 Samuel": (10, 24), "1 Reyes": (11, 22), "2 Reyes": (12, 25),
    "1 Crónicas": (13, 29), "2 Crónicas": (14, 36), "Esdras": (15, 10), "Nehemías": (16, 13),
    "Ester": (17, 10), "Job": (18, 42), "Salmos": (19, 150), "Proverbios": (20, 31),
    "Eclesiastés": (21, 12), "Cantares": (22, 8), "Isaías": (23, 66), "Jeremías": (24, 52),
    "Lamentaciones": (25, 5), "Ezequiel": (26, 48), "Daniel": (27, 12), "Oseas": (28, 14),
    "Joel": (29, 3), "Amós": (30, 9), "Abdías": (31, 1), "Jonás": (32, 4),
    "Miqueas": (33, 7), "Nahúm": (34, 3), "Habacuc": (35, 3), "Sofonías": (36, 3),
    "Hageo": (37, 2), "Zacarías": (38, 14), "Malaquías": (39, 4), "Mateo": (40, 28),
    "Marcos": (41, 16), "Lucas": (42, 24), "Juan": (43, 21), "Hechos": (44, 28),
    "Romanos": (45, 16), "1 Corintios": (46, 16), "2 Corintios": (47, 13), "Gálatas": (48, 6),
    "Efesios": (49, 6), "Filipenses": (50, 4), "Colosenses": (51, 4), "1 Tesalonicenses": (52, 5),
    "2 Tesalonicenses": (53, 3), "1 Timoteo": (54, 6), "2 Timoteo": (55, 4), "Tito": (56, 3),
    "Filemón": (57, 1), "Hebreos": (58, 13), "Santiago": (59, 5), "1 Pedro": (60, 5),
    "2 Pedro": (61, 3), "1 Juan": (62, 5), "2 Juan": (63, 1), "3 Juan": (64, 1),
        "Judas": (65, 1), "Apocalipsis": (66, 22)
}

# --- AQUÍ VA LA PARTE 2 ---
TEMATICAS_MES = {
    1:  {"titulo": "Enero: Primicias y Ayuno",       "color": ft.Colors.INDIGO_700,      "icono": ft.Icons.WB_SUNNY},
    2:  {"titulo": "Febrero: Amor y Comunión",       "color": ft.Colors.PINK_700,        "icono": ft.Icons.FAVORITE},
    3:  {"titulo": "Marzo: Vida de Oración",         "color": ft.Colors.TEAL_700,        "icono": ft.Icons.SELF_IMPROVEMENT},
    4:  {"titulo": "Abril: Semana Santa y Cruz",     "color": ft.Colors.DEEP_PURPLE_700, "icono": ft.Icons.CHURCH},
    5:  {"titulo": "Mayo: Mes de la Familia",        "color": ft.Colors.BLUE_700,        "icono": ft.Icons.FAMILY_RESTROOM},
    6:  {"titulo": "Junio: Fruto del Espíritu",      "color": ft.Colors.GREEN_700,       "icono": ft.Icons.ECO},
    7:  {"titulo": "Julio: Orando por el Perú",      "color": ft.Colors.RED_700,         "icono": ft.Icons.FLAG},
    8:  {"titulo": "Agosto: Misiones y Evangelismo", "color": ft.Colors.ORANGE_800,      "icono": ft.Icons.PUBLIC},
    9:  {"titulo": "Septiembre: Mes de la Biblia",   "color": ft.Colors.AMBER_800,       "icono": ft.Icons.MENU_BOOK},
    10: {"titulo": "Octubre: Reforma y Fe",          "color": ft.Colors.BROWN_700,       "icono": ft.Icons.AUTO_STORIES},
    11: {"titulo": "Noviembre: Acción de Gracias",   "color": ft.Colors.DEEP_ORANGE_700, "icono": ft.Icons.VOLUNTEER_ACTIVISM},
    12: {"titulo": "Diciembre: Navidad y Esperanza", "color": ft.Colors.RED_800,         "icono": ft.Icons.CELEBRATION},
}

FECHAS_ESPECIALES = {
    "01/01": "Culto de Primicias",
    "28/07": "Culto de Acción de Gracias por el Perú",
    "29/07": "Vigilia Nacional",
    "31/10": "Día de la Reforma Protestante",
    "25/12": "Culto Especial de Navidad",
}


def main(page: ft.Page):

    iniciar_bd()
    page.title = "Iglesia de los Peregrinos del Perú"
    page.window.icon = "logo.png"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.INDIGO)
    page.window.width = 480
    page.window.height = 780
    page.padding = 20

    def mostrar_login():
        page.clean()
        page.vertical_alignment = ft.MainAxisAlignment.CENTER
        page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

        usr_guardado, clv_guardada = obtener_sesion_bd()

        txt_nombre = ft.TextField(label="Nombre completo", width=320, visible=False)
        txt_usuario = ft.TextField(label="Usuario", value=usr_guardado, width=320)
        txt_clave = ft.TextField(label="Contraseña", value=clv_guardada, password=True, can_reveal_password=True, width=320)
        chk_recordar = ft.Checkbox(label="Recordar mi usuario", value=bool(usr_guardado))
        lbl_msg = ft.Text(size=13, text_align=ft.TextAlign.CENTER)
        registro = {"activo": False}

        def accion(e):
            if registro["activo"]:
                if not txt_nombre.value or not txt_usuario.value or not txt_clave.value:
                    lbl_msg.value, lbl_msg.color = "Completa todos los campos.", ft.Colors.RED_700
                else:
                    ok, msg = registrar_bd(txt_nombre.value, txt_usuario.value, txt_clave.value)
                    lbl_msg.value, lbl_msg.color = msg, (ft.Colors.GREEN_700 if ok else ft.Colors.RED_700)
                    if ok:
                        cambiar_modo(None)
            else:
                nombre = login_bd(txt_usuario.value, txt_clave.value)
                if nombre:
                    if chk_recordar.value:
                        guardar_sesion_bd(txt_usuario.value, txt_clave.value)
                    else:
                        guardar_sesion_bd("", "")
                    try:
                        mostrar_panel_general(nombre, txt_usuario.value.strip().lower())
                        return
                    except Exception as err:
                        import traceback
                        traceback.print_exc()
                        lbl_msg.value = f"Error al abrir panel: {err}"
                        lbl_msg.color = ft.Colors.RED_700
                        page.update()
                        return

                lbl_msg.value, lbl_msg.color = "Usuario o clave incorrectos.", ft.Colors.RED_700
            page.update()

        def cambiar_modo(e):
            registro["activo"] = not registro["activo"]
            txt_nombre.visible = registro["activo"]
            chk_recordar.visible = not registro["activo"]
            btn_ok.content = ft.Text("Crear Cuenta" if registro["activo"] else "Ingresar")
            btn_sw.content = ft.Text("¿Ya tienes cuenta? Inicia sesión" if registro["activo"] else "¿Eres nuevo? Regístrate aquí")
            lbl_msg.value = ""
            page.update()

        btn_ok = ft.Button(content=ft.Text("Ingresar"), width=320, height=45, bgcolor=ft.Colors.BLUE_800, color=ft.Colors.WHITE, on_click=accion)
        btn_sw = ft.TextButton(content=ft.Text("¿Eres nuevo? Regístrate aquí"), on_click=cambiar_modo)

        page.add(
            ft.Image(src="logo.png", width=110, height=110, error_content=ft.Icon(ft.Icons.MENU_BOOK_ROUNDED, size=70, color=ft.Colors.BLUE_800)),
            ft.Text("Iglesia Evangélica de los\nPeregrinos del Perú", size=22, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER, color=ft.Colors.BLUE_900),
            ft.Text("Ministerio de Jóvenes", size=14, color=ft.Colors.GREY_700),
            ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
            txt_nombre, txt_usuario, txt_clave, ft.Row([chk_recordar], width=320), lbl_msg, btn_ok, btn_sw
        )
        page.update()

    def mostrar_panel_general(nombre_joven, usuario_id):
        page.clean()
        page.vertical_alignment = ft.MainAxisAlignment.START
        page.horizontal_alignment = ft.CrossAxisAlignment.STRETCH
        page.vertical_alignment = ft.MainAxisAlignment.START
        page.horizontal_alignment = ft.CrossAxisAlignment.STRETCH

        def tema(e):
            page.theme_mode = ft.ThemeMode.DARK if page.theme_mode == ft.ThemeMode.LIGHT else ft.ThemeMode.LIGHT
            page.update()

        # 1. LA BIBLIA
        combo = ft.Dropdown(label="Libro", expand=True, options=[ft.dropdown.Option(n) for n in LIBROS], value="Juan")
        txt_cap = ft.TextField(label="Cap.", value="3", width=80, keyboard_type=ft.KeyboardType.NUMBER)
        lectura = ft.Column(scroll=ft.ScrollMode.AUTO, expand=True, spacing=8)

        def cargar(e):
            lectura.controls = [ft.ProgressRing()]
            page.update()
            libro = combo.value
            num_libro, max_c = LIBROS.get(libro, (43, 21))
            cap = txt_cap.value.strip() or "1"

            if not cap.isdigit() or not (1 <= int(cap) <= max_c):
                lectura.controls = [ft.Text(f"{libro} solo tiene {max_c} capítulo(s).", color=ft.Colors.RED_600)]
                page.update()
                return

            try:
                host = "api.getbible" + ".net"
                r = requests.get(f"https://{host}/v2/valera/{num_libro}/{cap}.json", timeout=10)
                lectura.controls.clear()
                if r.status_code == 200:
                    registrar_lectura_bd(usuario_id, libro, cap)
                    datos = r.json()
                    lectura.controls.append(ft.Text(f"{libro} {cap}", size=22, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_800))
                    for v in datos.get("verses", []):
                        lectura.controls.append(ft.Text(spans=[ft.TextSpan(f"{v.get('verse', '')} ", ft.TextStyle(weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_700)), ft.TextSpan(v.get("text", ""))], size=16, selectable=True))
                else:
                    lectura.controls.append(ft.Text("No se pudo cargar el capítulo.", color=ft.Colors.RED_600))
            except Exception as ex:
                lectura.controls = [ft.Text(f"Error de conexión: {ex}", color=ft.Colors.RED_600)]
            page.update()

        vista_biblia = ft.Column(expand=True, controls=[
            ft.Row([combo, txt_cap, ft.Button(content=ft.Text("Leer"), icon=ft.Icons.SEARCH, bgcolor=ft.Colors.BLUE_800, color=ft.Colors.WHITE, height=50, on_click=cargar)]),
            ft.Divider(),
            lectura
        ])

        
        # 3. HORARIOS DE CULTOS
        vista_horarios = ft.Column(scroll=ft.ScrollMode.AUTO, expand=True, spacing=10, controls=[
            ft.Text("Horarios de Cultos", size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_800),
            ft.Card(content=ft.ListTile(leading=ft.Icon(ft.Icons.ACCESS_TIME_FILLED, color=ft.Colors.BLUE_800), title=ft.Text("Martes • Culto de Oración", weight=ft.FontWeight.BOLD), subtitle=ft.Text("7:30 PM a 9:00 PM"))),
            ft.Card(content=ft.ListTile(leading=ft.Icon(ft.Icons.ACCESS_TIME_FILLED, color=ft.Colors.BLUE_800), title=ft.Text("Jueves • Estudio Bíblico", weight=ft.FontWeight.BOLD), subtitle=ft.Text("7:30 PM a 9:00 PM"))),
            ft.Card(content=ft.ListTile(leading=ft.Icon(ft.Icons.GROUP, color=ft.Colors.INDIGO_700), title=ft.Text("Sábado • Culto de Jóvenes", weight=ft.FontWeight.BOLD), subtitle=ft.Text("7:30 PM a 9:00 PM"))),
            ft.Card(content=ft.ListTile(leading=ft.Icon(ft.Icons.CHURCH, color=ft.Colors.AMBER_900), title=ft.Text("Domingo • Escuela Dominical y Culto Central", weight=ft.FontWeight.BOLD), subtitle=ft.Text("10:00 AM a 1:00 PM"))),
        ])

        # 4. GUÍA DE LECTURA
        progreso_usr = obtener_progreso_bd(usuario_id)
        plan = [("g1", "Día 1: El principio", "Génesis 1-2"), ("g2", "Día 2: El Pastor", "Salmos 23"), ("g3", "Día 3: Sabiduría", "Proverbios 3"), ("g4", "Día 4: El Verbo", "Juan 1"), ("g5", "Día 5: La Iglesia", "Hechos 2")]
        items_g = [ft.Text("Guía de Lectura", size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_800)]
        for pid, tit, cita in plan:
            items_g.append(ft.Card(content=ft.Container(padding=8, content=ft.Checkbox(label=f"{tit} ({cita})", value=(pid in progreso_usr), on_change=lambda e, i=pid: marcar_progreso_bd(usuario_id, i, e.control.value)))))
        vista_guia = ft.Column(scroll=ft.ScrollMode.AUTO, expand=True, spacing=6, controls=items_g)
        # 5. CONTROL DE ASISTENCIA
        dd_culto = ft.Dropdown(label="Culto de hoy", expand=True, value="Sábado - Culto de Jóvenes", options=[
            ft.dropdown.Option("Martes - Oración"), ft.dropdown.Option("Jueves - Estudio Bíblico"),
            ft.dropdown.Option("Sábado - Culto de Jóvenes"), ft.dropdown.Option("Domingo - Culto Central")
        ])
        lbl_asist = ft.Text(size=13, weight=ft.FontWeight.BOLD)
        lista_asist = ft.Column(spacing=5)

        def act_asist():
            lista_asist.controls.clear()
            regs = obtener_asistencias_bd(usuario_id)
            lista_asist.controls.append(ft.Text(f"Asistencias registradas: {len(regs)}", weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_800))
            for f_a, c_a in regs:
                lista_asist.controls.append(ft.Card(content=ft.ListTile(leading=ft.Icon(ft.Icons.CHECK_CIRCLE, color=ft.Colors.GREEN_700), title=ft.Text(c_a), subtitle=ft.Text(f"Fecha: {f_a}"))))

        def marcar_asist(e):
            ok, msg = registrar_asistencia_bd(usuario_id, dd_culto.value)
            lbl_asist.value, lbl_asist.color = msg, (ft.Colors.GREEN_700 if ok else ft.Colors.ORANGE_800)
            act_asist()
            page.update()

        act_asist()
        vista_asistencia = ft.Column(scroll=ft.ScrollMode.AUTO, expand=True, spacing=10, controls=[
            ft.Text("Control de Asistencia", size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_800),
            ft.Row([dd_culto, ft.Button(content=ft.Text("Marcar"), icon=ft.Icons.HOW_TO_REG, bgcolor=ft.Colors.GREEN_700, color=ft.Colors.WHITE, height=50, on_click=marcar_asist)]),
            lbl_asist, ft.Divider(), lista_asist
        ])

        # 6. RETOS Y QUIZ CONDICIONADO A LECTURAS
        BANCO_PREGUNTAS = [
            ("Génesis", 1, "Bajo", "¿Qué creó Dios en el principio según Génesis 1:1?", ["Los cielos y la tierra", "Solo el mar", "El jardín del Edén"], "Los cielos y la tierra"),
            ("Génesis", 1, "Medio", "¿En qué día creó Dios el sol, la luna y las estrellas?", ["Cuarto día", "Primer día", "Sexto día"], "Cuarto día"),
            ("Génesis", 1, "Alto", "¿Cómo estaba la tierra al inicio según Génesis 1:2?", ["Desordenada y vacía", "Llena de árboles", "Cubierta de nieve"], "Desordenada y vacía"),
            ("Génesis", 3, "Bajo", "¿Qué animal engañó a Eva en el huerto del Edén?", ["La serpiente", "El león", "El cuervo"], "La serpiente"),
            ("Génesis", 6, "Medio", "¿De qué madera construyó Noé el arca?", ["Madera de gofer", "Madera de cedro", "Madera de acacia"], "Madera de gofer"),
            ("Salmos", 23, "Bajo", "Según Salmos 23:1, 'Jehová es mi pastor; nada me...'", ["Faltará", "Dañará", "Asustará"], "Faltará"),
            ("Salmos", 23, "Medio", "¿Qué adereza Dios delante de nosotros en presencia de nuestros angustiadores?", ["Mesa", "Un escudo", "Una corona"], "Mesa"),
            ("Salmos", 23, "Alto", "¿Qué dos cosas nos seguirán todos los días de nuestra vida (Salmos 23:6)?", ["El bien y la misericordia", "La riqueza y la salud", "La paz y el gozo"], "El bien y la misericordia"),
            ("Salmos", 91, "Bajo", "El que habita al abrigo del Altísimo morará bajo la sombra del...", ["Omnipotente", "Templo", "Cielo"], "Omnipotente"),
            ("Salmos", 91, "Medio", "¿A quiénes mandará Dios cerca de ti para que te guarden?", ["A sus ángeles", "A los profetas", "A los reyes"], "A sus ángeles"),
            ("Juan", 1, "Bajo", "¿Quién era el Verbo que estaba con Dios en el principio?", ["Jesucristo", "Moisés", "Juan el Bautista"], "Jesucristo"),
            ("Juan", 1, "Alto", "¿A quiénes les dio potestad de ser hechos hijos de Dios (Juan 1:12)?", ["A los que creen en su nombre", "Solo a los sacerdotes", "A los que ayunan"], "A los que creen en su nombre"),
            ("Juan", 3, "Bajo", "¿Qué fariseo vino a Jesús de noche para hablar con Él?", ["Nicodemo", "Gamaliel", "Caifás"], "Nicodemo"),
            ("Juan", 3, "Medio", "Según Juan 3:16, ¿por qué dio Dios a su Hijo unigénito?", ["Porque de tal manera amó al mundo", "Para juzgar al mundo", "Para destruir el templo"], "Porque de tal manera amó al mundo"),
            ("Juan", 3, "Alto", "¿Con qué ejemplo comparó Jesús el levantamiento del Hijo del Hombre (Juan 3:14)?", ["La serpiente en el desierto", "El arca de Noé", "La vara de Aarón"], "La serpiente en el desierto"),
            ("Filipenses", 4, "Bajo", "Completa Filipenses 4:13: 'Todo lo puedo en Cristo que me...'", ["Fortalece", "Ilumina", "Guía"], "Fortalece"),
            ("Filipenses", 4, "Medio", "¿Qué guardará nuestros corazones y pensamientos en Cristo Jesús (Fil. 4:7)?", ["La paz de Dios", "La ley de Moisés", "La sabiduría humana"], "La paz de Dios"),
            ("Hechos", 2, "Medio", "¿En qué fiesta estaban reunidos los discípulos cuando vino el Espíritu Santo?", ["Pentecostés", "Pascua", "Tabernáculos"], "Pentecostés"),
            ("Romanos", 8, "Alto", "Según Romanos 8:28, ¿a quiénes les ayudan todas las cosas a bien?", ["A los que aman a Dios", "A todos los habitantes", "A los que tienen riquezas"], "A los que aman a Dios"),
        ]

        dd_nivel = ft.Dropdown(label="Nivel", width=150, value="Bajo", options=[ft.dropdown.Option("Bajo"), ft.dropdown.Option("Medio"), ft.dropdown.Option("Alto")])
        lbl_estado_quiz = ft.Text(size=13, color=ft.Colors.BLUE_900, weight=ft.FontWeight.BOLD)
        contenedor_examen = ft.Column(spacing=10)
        historial_quiz_col = ft.Column(spacing=5)
        estado_examen = {"preguntas": [], "indice": 0, "aciertos": 0}

        def actualizar_historial_quiz():
            historial_quiz_col.controls.clear()
            filas = obtener_historial_quiz_bd(usuario_id)
            if filas:
                historial_quiz_col.controls.append(ft.Text("Tus resultados guardados:", weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_800))
                for f_q, niv_q, ac_q, tot_q in filas:
                    historial_quiz_col.controls.append(ft.Card(content=ft.ListTile(leading=ft.Icon(ft.Icons.EMOJI_EVENTS, color=ft.Colors.AMBER_800), title=ft.Text(f"Nivel {niv_q} • Puntaje: {ac_q}/{tot_q}"), subtitle=ft.Text(f"Fecha: {f_q}"))))

        def mostrar_pregunta_actual():
            contenedor_examen.controls.clear()
            idx, total = estado_examen["indice"], len(estado_examen["preguntas"])
            if idx >= total:
                aciertos = estado_examen["aciertos"]
                guardar_quiz_bd(usuario_id, dd_nivel.value, aciertos, total)
                actualizar_historial_quiz()
                contenedor_examen.controls.append(ft.Card(content=ft.Container(padding=15, bgcolor=ft.Colors.GREEN_50, border_radius=10, content=ft.Column([
                    ft.Text("¡Prueba Completada y Guardada!", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_800),
                    ft.Text(f"Nivel: {dd_nivel.value} • Puntaje: {aciertos} de {total}", size=15),
                    ft.Button(content=ft.Text("Volver a intentar"), on_click=iniciar_examen)
                ]))))
                page.update()
                return

            p_data = estado_examen["preguntas"][idx]
            rg = ft.RadioGroup(content=ft.Column([ft.Radio(value=op, label=op) for op in p_data[4]]))
            lbl_fb = ft.Text(size=13, weight=ft.FontWeight.BOLD)

            def responder_sig(e):
                if not rg.value:
                    lbl_fb.value, lbl_fb.color = "Elige una respuesta.", ft.Colors.ORANGE_800
                    page.update()
                    return
                if rg.value == p_data[5]:
                    estado_examen["aciertos"] += 1
                estado_examen["indice"] += 1
                mostrar_pregunta_actual()

            contenedor_examen.controls.append(ft.Card(content=ft.Container(padding=12, content=ft.Column([
                ft.Text(f"Pregunta {idx + 1}/{total} • ({p_data[0]} {p_data[1]} - {p_data[2]})", size=12, color=ft.Colors.BLUE_700, weight=ft.FontWeight.BOLD),
                ft.Text(p_data[3], size=16, weight=ft.FontWeight.BOLD),
                rg, lbl_fb,
                ft.Button(content=ft.Text("Siguiente" if idx + 1 < total else "Finalizar y Guardar"), bgcolor=ft.Colors.BLUE_800, color=ft.Colors.WHITE, on_click=responder_sig)
            ]))))
            page.update()

        def iniciar_examen(e):
            leidos = obtener_lecturas_bd(usuario_id)
            cant = len(leidos)
            if cant == 0:
                contenedor_examen.controls = [ft.Text("⚠️ Lee al menos 1 capítulo en 'La Biblia' para desbloquear tu prueba.", color=ft.Colors.RED_700, weight=ft.FontWeight.BOLD)]
                page.update()
                return
            max_p = min(cant, 15)
            set_leidos = set(leidos)
            filtradas = [p for p in BANCO_PREGUNTAS if (p[0], p[1]) in set_leidos and p[2] == dd_nivel.value]
            if len(filtradas) < max_p:
                filtradas.extend([p for p in BANCO_PREGUNTAS if (p[0], p[1]) in set_leidos and p not in filtradas])
            if not filtradas:
                contenedor_examen.controls = [ft.Text(f"Leíste {cant} capítulo(s), pero aún no hay preguntas para esos capítulos. Prueba leer Génesis 1, Salmos 23, Juan 1, Juan 3 o Filipenses 4.", color=ft.Colors.ORANGE_800)]
                page.update()
                return
            random.shuffle(filtradas)
            estado_examen["preguntas"], estado_examen["indice"], estado_examen["aciertos"] = filtradas[:max_p], 0, 0
            mostrar_pregunta_actual()

        def actualizar_info_lecturas():
            n_c = len(obtener_lecturas_bd(usuario_id))
            lbl_estado_quiz.value = f"Capítulos leídos: {n_c} (Máx. {min(n_c, 15)} preguntas)"

        actualizar_info_lecturas()
        actualizar_historial_quiz()

        vista_retos = ft.Column(scroll=ft.ScrollMode.AUTO, expand=True, spacing=8, controls=[
            ft.Text("Retos y Evaluación Bíblica", size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_800),
            ft.Card(content=ft.ListTile(leading=ft.Icon(ft.Icons.TODAY, color=ft.Colors.BLUE_700), title=ft.Text("Reto Diario", weight=ft.FontWeight.BOLD), subtitle=ft.Text("Leer Salmos 23 o Salmos 91"))),
            ft.Card(content=ft.ListTile(leading=ft.Icon(ft.Icons.DATE_RANGE, color=ft.Colors.INDIGO_700), title=ft.Text("Reto Semanal", weight=ft.FontWeight.BOLD), subtitle=ft.Text("Leer Filipenses 4 y Juan 3"))),
            ft.Divider(),
            lbl_estado_quiz,
            ft.Row([dd_nivel, ft.Button(content=ft.Text("Iniciar Prueba"), icon=ft.Icons.PLAY_ARROW, bgcolor=ft.Colors.BLUE_800, color=ft.Colors.WHITE, height=50, on_click=iniciar_examen)]),
            contenedor_examen,
            ft.Divider(),
            historial_quiz_col
        ])
        def crear_vista_calendario(usuario_id):
            hoy = datetime.date.today()
            estado = {"mes": hoy.month, "anio": hoy.year, "dia_sel": hoy.day}

            banner_tema = ft.Container(padding=15, border_radius=12)
            cuadricula = ft.Column(spacing=4)
            lista_notas = ft.Column(spacing=6)
            lbl_fecha_sel = ft.Text(weight=ft.FontWeight.BOLD, size=14)
            txt_nueva_nota = ft.TextField(hint_text="Escribe un recordatorio, ayuno o reunión...", expand=True, dense=True)

            def actualizar_calendario():
                mes, anio = estado["mes"], estado["anio"]
                tema = TEMATICAS_MES[mes]
                mes_anio_str = f"/{mes:02d}/{anio}"

                # 1. Actualizar Banner Temático del Mes
                banner_tema.bgcolor = tema["color"]
                banner_tema.content = ft.Column([
                    ft.Row([
                        ft.IconButton(ft.Icons.CHEVRON_LEFT, icon_color=ft.Colors.WHITE, on_click=lambda _: cambiar_mes(-1)),
                        ft.Row([
                            ft.Icon(tema["icono"], color=ft.Colors.WHITE),
                            ft.Text(f"{tema['titulo']} ({anio})", color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD, size=15),
                        ]),
                        ft.IconButton(ft.Icons.CHEVRON_RIGHT, icon_color=ft.Colors.WHITE, on_click=lambda _: cambiar_mes(1)),
                    ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                ])

                # 2. Obtener notas guardadas del mes
                notas_mes = obtener_notas_mes_bd(usuario_id, mes_anio_str)
                dias_con_nota = {int(n[1].split("/")[0]) for n in notas_mes}

                # 3. Construir cuadrícula Lun - Dom
                cuadricula.controls.clear()


                matriz_mes = calendar.monthcalendar(anio, mes)
                for semana in matriz_mes:
                    fila_dias = []
                    for dia in semana:
                        if dia == 0:
                            fila_dias.append(ft.Container(expand=True, height=40))
                        else:
                            fecha_ddmm = f"{dia:02d}/{mes:02d}"
                            es_especial = fecha_ddmm in FECHAS_ESPECIALES
                            tiene_nota = dia in dias_con_nota
                            es_hoy = (dia == hoy.day and mes == hoy.month and anio == hoy.year)
                            seleccionado = (dia == estado["dia_sel"])

                            # Colores de resaltado
                            bg = ft.Colors.TRANSPARENT
                            borde = None
                            txt_color = None

                            if seleccionado:
                                bg = tema["color"]
                                txt_color = ft.Colors.WHITE
                            elif es_especial:
                                bg = ft.Colors.AMBER_200
                                txt_color = ft.Colors.BLACK
                            elif tiene_nota:
                                bg = ft.Colors.BLUE_100
                                txt_color = ft.Colors.BLUE_900

                            if es_hoy:
                                borde = ft.Border.all(2, tema["color"])



                            fila_dias.append(
                                ft.Container(
                                    content=ft.Column([
                                        ft.Text(str(dia), size=13, weight=ft.FontWeight.BOLD if (es_especial or tiene_nota or es_hoy) else None, color=txt_color),
                                        ft.Container(width=5, height=5, border_radius=3, bgcolor=ft.Colors.RED if es_especial else (ft.Colors.BLUE if tiene_nota else ft.Colors.TRANSPARENT))
                                    ], spacing=1, alignment=ft.MainAxisAlignment.CENTER, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                                    expand=True,
                                    height=42,
                                    bgcolor=bg,
                                    border=borde,
                                    border_radius=8,
                                    on_click=lambda e, d=dia: seleccionar_dia(d),
                                )
                            )
                    cuadricula.controls.append(ft.Row(fila_dias, spacing=4))

                # 4. Mostrar notas y eventos del día seleccionado
                dia_s = estado["dia_sel"]
                fecha_sel_completa = f"{dia_s:02d}/{mes:02d}/{anio}"
                fecha_sel_ddmm = f"{dia_s:02d}/{mes:02d}"
                lbl_fecha_sel.value = f"Actividades y notas del {fecha_sel_completa}:"

                lista_notas.controls.clear()
                if fecha_sel_ddmm in FECHAS_ESPECIALES:
                    lista_notas.controls.append(
                        ft.Container(
                            content=ft.Row([ft.Icon(ft.Icons.STAR, color=ft.Colors.AMBER_800, size=18), ft.Text(f"Evento Iglesia: {FECHAS_ESPECIALES[fecha_sel_ddmm]}", weight=ft.FontWeight.BOLD)]),
                            bgcolor=ft.Colors.AMBER_50, padding=8, border_radius=8
                        )
                    )

                for _, f_nota, texto_nota in notas_mes:
                    if f_nota == fecha_sel_completa:
                        lista_notas.controls.append(
                            ft.Container(
                                content=ft.Row([ft.Icon(ft.Icons.NOTE, size=16, color=tema["color"]), ft.Text(texto_nota, expand=True)]),
                                bgcolor=ft.Colors.GREY_100, padding=8, border_radius=8
                            )
                        )

                if not lista_notas.controls:
                    lista_notas.controls.append(ft.Text("No hay notas para este día.", size=12, color=ft.Colors.GREY_600))

                page.update()

            def cambiar_mes(delta):
                nuevo_mes = estado["mes"] + delta
                if nuevo_mes > 12:
                    estado["mes"], estado["anio"] = 1, estado["anio"] + 1
                elif nuevo_mes < 1:
                    estado["mes"], estado["anio"] = 12, estado["anio"] - 1
                else:
                    estado["mes"] = nuevo_mes
                estado["dia_sel"] = 1
                actualizar_calendario()

            def seleccionar_dia(dia):
                estado["dia_sel"] = dia
                actualizar_calendario()

            def agregar_nota(e):
                if txt_nueva_nota.value.strip():
                    fecha_str = f"{estado['dia_sel']:02d}/{estado['mes']:02d}/{estado['anio']}"
                    guardar_nota_cal_bd(usuario_id, fecha_str, txt_nueva_nota.value)
                    txt_nueva_nota.value = ""
                    actualizar_calendario()

            actualizar_calendario()

            return ft.Column([
                banner_tema,
                cuadricula,
                ft.Divider(),
                lbl_fecha_sel,
                lista_notas,
                ft.Row([
                    txt_nueva_nota,
                    ft.IconButton(ft.Icons.ADD_CIRCLE, icon_color=ft.Colors.BLUE_700, icon_size=32, on_click=agregar_nota)
                ])
            ], scroll=ft.ScrollMode.AUTO)


        vista_calendario = crear_vista_calendario(usuario_id)
        def crear_carrusel_bienvenida():
            fotos = [
                {"src": "foto1.jpg", "titulo": "Bienvenidos a los Peregrinos del Perú", "sub": "Creciendo juntos en la Palabra"},
                {"src": "foto2.jpg", "titulo": "Cultos de Jóvenes", "sub": "Sábados de alabanza y comunión"},
                {"src": "foto3.jpg", "titulo": "Estudio Bíblico", "sub": "Escudriñando las Escrituras"},
                {"src": "foto4.jpg", "titulo": "Misiones y Servicio", "sub": "Llevando luz a nuestra comunidad"},
            ]
            idx = {"actual": 0}

            img_visor = ft.Image(
                src=fotos[0]["src"],
                width=626,
                height=350,
                fit=ft.BoxFit.COVER,
                border_radius=12,
            )
            txt_titulo = ft.Text(fotos[0]["titulo"], color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD, size=15)
            txt_sub = ft.Text(fotos[0]["sub"], color=ft.Colors.WHITE_70, size=12)
            fila_puntos = ft.Row(alignment=ft.MainAxisAlignment.CENTER, spacing=6)

            def actualizar_carrusel():
                i = idx["actual"]
                img_visor.src = fotos[i]["src"]
                txt_titulo.value = fotos[i]["titulo"]
                txt_sub.value = fotos[i]["sub"]
                fila_puntos.controls = [
                    ft.Container(
                        width=18 if n == i else 8,
                        height=8,
                        border_radius=4,
                        bgcolor=ft.Colors.WHITE if n == i else ft.Colors.WHITE_54,
                    )
                    for n in range(len(fotos))
                ]
                page.update()

            def mover(delta):
                idx["actual"] = (idx["actual"] + delta) % len(fotos)
                actualizar_carrusel()

            # Inicializar indicadores
            fila_puntos.controls = [
                ft.Container(
                    width=18 if n == 0 else 8,
                    height=8,
                    border_radius=4,
                    bgcolor=ft.Colors.WHITE if n == 0 else ft.Colors.WHITE_54,
                )
                for n in range(len(fotos))
            ]

            return ft.Stack(
                [
                    img_visor,
                    # Degradado oscuro inferior para que el texto se lea bien
                    ft.Container(
                        width=420,
                        height=190,
                        border_radius=12,
                        gradient=ft.LinearGradient(
                            begin=ft.Alignment.TOP_CENTER,
                            end=ft.Alignment.BOTTOM_CENTER,
                            colors=[ft.Colors.TRANSPARENT, ft.Colors.BLACK_87],
                        ),
                    ),
                    # Flechas izquierda y derecha
                    ft.Container(
                        width=420,
                        height=190,
                        padding=8,
                        content=ft.Column(
                            [
                                ft.Row(
                                    [
                                        ft.IconButton(ft.Icons.CHEVRON_LEFT, icon_color=ft.Colors.WHITE, bgcolor=ft.Colors.BLACK_45, on_click=lambda _: mover(-1)),
                                        ft.IconButton(ft.Icons.CHEVRON_RIGHT, icon_color=ft.Colors.WHITE, bgcolor=ft.Colors.BLACK_45, on_click=lambda _: mover(1)),
                                    ],
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                ),
                                ft.Column([txt_titulo, txt_sub, fila_puntos], spacing=2),
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        ),
                    ),
                ],
                width=420,
                height=190,
            )



        # --- VENTANA DE BIENVENIDA Y MENÚ DESPLEGABLE ---
        contenedor_apartado = ft.Container(expand=True)

        def ir_a(vista):
                    contenedor_apartado.content = vista
                    if vista == vista_biblia:
                        cargar(None)
                    page.update()

        versos = [
                    ('"Ninguno tenga en poco tu juventud, sino sé ejemplo de los creyentes..."', "1 Timoteo 4:12"),
                    ('"Lámpara es a mis pies tu palabra, y lumbrera a mi camino."', "Salmos 119:105"),
                    ('"Todo lo puedo en Cristo que me fortalece."', "Filipenses 4:13"),
                ]
        v_txt, v_cita = random.choice(versos)

        vista_bienvenida = ft.Column(scroll=ft.ScrollMode.AUTO, expand=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=15, controls=[
            crear_carrusel_bienvenida(),  # <-- Agrégalo aquí en la línea 724


                    ft.Image(src="logo.png", width=100, height=100, border_radius=15, error_content=ft.Icon(ft.Icons.CHURCH, size=70, color=ft.Colors.BLUE_800)),
                    ft.Text(f"¡Dios te bendiga, {nombre_joven}!", size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_900, text_align=ft.TextAlign.CENTER),
                    ft.Text("Bienvenido al Ministerio de Jóvenes\nIglesia Evangélica de los Peregrinos del Perú", size=14, color=ft.Colors.GREY_700, text_align=ft.TextAlign.CENTER),
                    ft.Card(content=ft.Container(padding=20, bgcolor=ft.Colors.BLUE_50, border_radius=12, content=ft.Column(horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=8, controls=[
                        ft.Text("PALABRA PARA HOY", size=12, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_800),
                        ft.Text(v_txt, size=15, italic=True, text_align=ft.TextAlign.CENTER, color=ft.Colors.BLUE_900),
                        ft.Text(v_cita, size=13, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_700),
                    ]))),
                    ft.Text("👆 Presiona tu ícono de perfil arriba a la derecha para desplegar todas las secciones.", size=13, color=ft.Colors.GREY_700, text_align=ft.TextAlign.CENTER),
                    ft.Button(content=ft.Text("Ir a La Biblia"), icon=ft.Icons.MENU_BOOK, bgcolor=ft.Colors.BLUE_800, color=ft.Colors.WHITE, height=45, on_click=lambda _: ir_a(vista_biblia))
                ])

        contenedor_apartado.content = vista_bienvenida

        menu_perfil = ft.PopupMenuButton(
                    tooltip="Secciones y Perfil",
                    content=ft.CircleAvatar(content=ft.Text(nombre_joven[:2].upper(), weight=ft.FontWeight.BOLD), bgcolor=ft.Colors.BLUE_800, color=ft.Colors.WHITE),
                    items=[
                        ft.PopupMenuItem(content=ft.Text(f"Joven: {nombre_joven}", weight=ft.FontWeight.BOLD)),
                        ft.PopupMenuItem(),
                        ft.PopupMenuItem(icon=ft.Icons.HOME, content=ft.Text("Bienvenida"), on_click=lambda _: ir_a(vista_bienvenida)),
                        ft.PopupMenuItem(icon=ft.Icons.MENU_BOOK, content=ft.Text("La Biblia"), on_click=lambda _: ir_a(vista_biblia)),
                        ft.PopupMenuItem(icon=ft.Icons.CHECKLIST, content=ft.Text("Guía de Lectura"), on_click=lambda _: ir_a(vista_guia)),
                        ft.PopupMenuItem(icon=ft.Icons.HOW_TO_REG, content=ft.Text("Control de Asistencia"), on_click=lambda _: ir_a(vista_asistencia)),
                        ft.PopupMenuItem(icon=ft.Icons.EMOJI_EVENTS, content=ft.Text("Retos y Quiz"), on_click=lambda _: ir_a(vista_retos)),
                        ft.PopupMenuItem(icon=ft.Icons.CALENDAR_MONTH, content=ft.Text("Calendario IEPP"), on_click=lambda _: ir_a(vista_calendario)),
                        ft.PopupMenuItem(icon=ft.Icons.SCHEDULE, content=ft.Text("Horarios de Cultos"), on_click=lambda _: ir_a(vista_horarios)),
                        ft.PopupMenuItem(),
                        ft.PopupMenuItem(icon=ft.Icons.BRIGHTNESS_6, content=ft.Text("Cambiar Tema"), on_click=tema),
                        ft.PopupMenuItem(icon=ft.Icons.LOGOUT, content=ft.Text("Cerrar Sesión"), on_click=lambda _: mostrar_login()),
                    ]
                )

        cabecera = ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[
                    ft.Row([
                        ft.Image(src="logo.png", width=38, height=38, border_radius=8, error_content=ft.Icon(ft.Icons.CHURCH, color=ft.Colors.BLUE_800)),
                        ft.Column([ft.Text("Peregrinos del Perú", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_800), ft.Text("Ministerio de Jóvenes", size=11, color=ft.Colors.GREY_600)], spacing=0)
                    ]),
                    menu_perfil
                ])

        page.add(cabecera, ft.Divider(height=5), contenedor_apartado)



    mostrar_login()

if "PORT" in os.environ:
    puerto = int(os.environ["PORT"])
    ft.run(main, view=ft.AppView.WEB_BROWSER, host="0.0.0.0", port=puerto, assets_dir=CARPETA_ACTUAL)
else:
    ft.run(main, view=ft.AppView.WEB_BROWSER, host="127.0.0.1", port=8080, assets_dir=CARPETA_ACTUAL)







