import flet as ft
import sqlite3
import hashlib
import requests
import datetime
import random

# --- 1. BASE DE DATOS ---
def iniciar_bd():
    con = sqlite3.connect("peregrinos_biblia.db")
    con.execute("CREATE TABLE IF NOT EXISTS usuarios (id INTEGER PRIMARY KEY AUTOINCREMENT, nombre TEXT, usuario TEXT UNIQUE, contrasena TEXT)")
    con.execute("CREATE TABLE IF NOT EXISTS sesion (id INTEGER PRIMARY KEY, usuario TEXT, clave TEXT)")
    con.execute("CREATE TABLE IF NOT EXISTS asistencia (id INTEGER PRIMARY KEY AUTOINCREMENT, usuario TEXT, fecha TEXT, culto TEXT, UNIQUE(usuario, fecha, culto))")
    con.execute("CREATE TABLE IF NOT EXISTS progreso (usuario TEXT, item_id TEXT, PRIMARY KEY(usuario, item_id))")
    con.commit()
    con.close()

def guardar_sesion_bd(usuario, clave):
    con = sqlite3.connect("peregrinos_biblia.db")
    con.execute("DELETE FROM sesion")
    if usuario and clave:
        con.execute("INSERT INTO sesion (id, usuario, clave) VALUES (1, ?, ?)", (usuario.strip(), clave))
    con.commit()
    con.close()

def obtener_sesion_bd():
    con = sqlite3.connect("peregrinos_biblia.db")
    res = con.execute("SELECT usuario, clave FROM sesion WHERE id = 1").fetchone()
    con.close()
    return res if res else ("", "")

def marcar_progreso_bd(usuario, item_id, activo):
    con = sqlite3.connect("peregrinos_biblia.db")
    if activo:
        con.execute("INSERT OR IGNORE INTO progreso (usuario, item_id) VALUES (?, ?)", (usuario, item_id))
    else:
        con.execute("DELETE FROM progreso WHERE usuario = ? AND item_id = ?", (usuario, item_id))
    con.commit()
    con.close()

def obtener_progreso_bd(usuario):
    con = sqlite3.connect("peregrinos_biblia.db")
    filas = con.execute("SELECT item_id FROM progreso WHERE usuario = ?", (usuario,)).fetchall()
    con.close()
    return {f[0] for f in filas}

def registrar_asistencia_bd(usuario, culto):
    hoy = datetime.date.today().strftime("%d/%m/%Y")
    try:
        con = sqlite3.connect("peregrinos_biblia.db")
        con.execute("INSERT INTO asistencia (usuario, fecha, culto) VALUES (?, ?, ?)", (usuario, hoy, culto))
        con.commit()
        con.close()
        return True, f"¡Asistencia registrada ({hoy})!"
    except sqlite3.IntegrityError:
        return False, "Ya registraste tu asistencia a este culto hoy."

def obtener_asistencias_bd(usuario):
    con = sqlite3.connect("peregrinos_biblia.db")
    filas = con.execute("SELECT fecha, culto FROM asistencia WHERE usuario = ? ORDER BY id DESC LIMIT 15", (usuario,)).fetchall()
    con.close()
    return filas
def encriptar(clave):
    return hashlib.sha256(clave.encode()).hexdigest()

def registrar_bd(nombre, usuario, clave):
    try:
        con = sqlite3.connect("peregrinos_biblia.db")
        con.execute("INSERT INTO usuarios (nombre, usuario, contrasena) VALUES (?, ?, ?)", (nombre.strip(), usuario.strip().lower(), encriptar(clave)))
        con.commit()
        con.close()
        return True, "¡Registro exitoso! Ya puedes ingresar."
    except sqlite3.IntegrityError:
        return False, "Ese usuario ya existe."
    except Exception as e:
        return False, f"Error: {e}"

def login_bd(usuario, clave):
    con = sqlite3.connect("peregrinos_biblia.db")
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

def main(page: ft.Page):
    iniciar_bd()
    page.title = "Iglesia de los Peregrinos del Perú"
    page.window.icon = "logo.png"
    page.theme_mode = ft.ThemeMode.LIGHT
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
                    mostrar_panel_general(nombre, txt_usuario.value)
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
            txt_nombre,
            txt_usuario,
            txt_clave,
            ft.Row([chk_recordar], width=320),
            lbl_msg,
            btn_ok,
            btn_sw
        )
        page.update()

        
        def mostrar_panel_general(nombre_joven, usuario_id):
            page.clean()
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

            # 2. CALENDARIO IEPP
            vista_calendario = ft.Column(scroll=ft.ScrollMode.AUTO, expand=True, spacing=8, controls=[
                ft.Text("Fechas Importantes • IEPP", size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_800),
                ft.Card(content=ft.ListTile(leading=ft.Icon(ft.Icons.GROUPS, color=ft.Colors.BLUE_800), title=ft.Text("Enero • Asamblea Nacional IEPP", weight=ft.FontWeight.BOLD), subtitle=ft.Text("Convención anual de pastores y líderes del Perú"))),
                ft.Card(content=ft.ListTile(leading=ft.Icon(ft.Icons.AUTO_AWESOME, color=ft.Colors.AMBER_800), title=ft.Text("Marzo / Abril • Semana Santa y Resurrección", weight=ft.FontWeight.BOLD), subtitle=ft.Text("Celebración de Cristo resucitado"))),
                ft.Card(content=ft.ListTile(leading=ft.Icon(ft.Icons.LOCAL_FIRE_DEPARTMENT, color=ft.Colors.DEEP_ORANGE_700), title=ft.Text("Mayo / Junio • Día de Pentecostés", weight=ft.FontWeight.BOLD), subtitle=ft.Text("Derramamiento del Espíritu Santo"))),
                ft.Card(content=ft.ListTile(leading=ft.Icon(ft.Icons.FLAG, color=ft.Colors.RED_700), title=ft.Text("Julio • Acción de Gracias por el Perú", weight=ft.FontWeight.BOLD), subtitle=ft.Text("Oración especial por nuestra nación"))),
                ft.Card(content=ft.ListTile(leading=ft.Icon(ft.Icons.MENU_BOOK, color=ft.Colors.GREEN_700), title=ft.Text("Septiembre • Día de la Biblia", weight=ft.FontWeight.BOLD), subtitle=ft.Text("Celebración de las Sagradas Escrituras"))),
                ft.Card(content=ft.ListTile(leading=ft.Icon(ft.Icons.HISTORY_EDU, color=ft.Colors.INDIGO_700), title=ft.Text("31 de Octubre • Día de la Reforma Protestante", weight=ft.FontWeight.BOLD), subtitle=ft.Text("Conmemoración histórica de la fe evangélica"))),
                ft.Card(content=ft.ListTile(leading=ft.Icon(ft.Icons.CHURCH, color=ft.Colors.TEAL_700), title=ft.Text("Noviembre • Mes de la Obra Misionera IEPP", weight=ft.FontWeight.BOLD), subtitle=ft.Text("Llegada de la obra Peregrina al Perú (1904)"))),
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

            # 6. RETOS Y QUIZ AL AZAR
            QUIZ = [
                ("¿Cuántos libros tiene la Biblia?", ["66 libros", "72 libros", "50 libros"], "66 libros"),
                ("¿Quién derrotó al gigante Goliat?", ["David", "Sansón", "Gedeón"], "David"),
                ("¿En qué ciudad nació Jesús?", ["Belén", "Nazaret", "Jerusalén"], "Belén"),
                ("¿Cuántos días llovió en el diluvio?", ["40 días y 40 noches", "7 días", "100 días"], "40 días y 40 noches"),
            ]
            p_act = {"d": random.choice(QUIZ)}
            txt_p = ft.Text(p_act["d"][0], size=16, weight=ft.FontWeight.BOLD)
            rg_op = ft.RadioGroup(content=ft.Column([ft.Radio(value=o, label=o) for o in p_act["d"][1]]))
            lbl_q = ft.Text(size=14, weight=ft.FontWeight.BOLD)

            def ver_q(e):
                if not rg_op.value:
                    lbl_q.value, lbl_q.color = "Elige una opción.", ft.Colors.ORANGE_800
                elif rg_op.value == p_act["d"][2]:
                    lbl_q.value, lbl_q.color = "¡Correcto! Excelente.", ft.Colors.GREEN_700
                else:
                    lbl_q.value, lbl_q.color = f"Incorrecto. Era: {p_act['d'][2]}", ft.Colors.RED_700
                page.update()

            def otra_q(e):
                p_act["d"] = random.choice(QUIZ)
                txt_p.value, rg_op.value, lbl_q.value = p_act["d"][0], None, ""
                rg_op.content = ft.Column([ft.Radio(value=o, label=o) for o in p_act["d"][1]])
                page.update()

            vista_retos = ft.Column(scroll=ft.ScrollMode.AUTO, expand=True, spacing=8, controls=[
                ft.Text("Retos y Pruebas Bíblicas", size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_800),
                ft.Card(content=ft.ListTile(leading=ft.Icon(ft.Icons.TODAY, color=ft.Colors.BLUE_700), title=ft.Text("Reto Diario", weight=ft.FontWeight.BOLD), subtitle=ft.Text("Leer Salmos 91"))),
                ft.Card(content=ft.ListTile(leading=ft.Icon(ft.Icons.DATE_RANGE, color=ft.Colors.INDIGO_700), title=ft.Text("Reto Semanal", weight=ft.FontWeight.BOLD), subtitle=ft.Text("Leer Filipenses completo"))),
                ft.Card(content=ft.ListTile(leading=ft.Icon(ft.Icons.EMOJI_EVENTS, color=ft.Colors.AMBER_800), title=ft.Text("Reto Mensual", weight=ft.FontWeight.BOLD), subtitle=ft.Text("Leer Evangelio de Juan"))),
                ft.Divider(),
                ft.Card(content=ft.Container(padding=12, content=ft.Column([
                    ft.Text("Prueba al Azar", size=17, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_800),
                    txt_p, rg_op,
                    ft.Row([ft.Button(content=ft.Text("Responder"), bgcolor=ft.Colors.BLUE_800, color=ft.Colors.WHITE, on_click=ver_q), ft.TextButton(content=ft.Text("Otra"), on_click=otra_q)]),
                    lbl_q
                ])))
            ])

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
                ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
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

ft.run(main, assets_dir="assets", view=ft.AppView.WEB_BROWSER, port=8000)



