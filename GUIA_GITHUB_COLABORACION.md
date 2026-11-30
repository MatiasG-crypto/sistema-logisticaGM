# GUÍA OFICIAL PARA SUBIR EL PROYECTO A GITHUB Y TRABAJAR EN EQUIPO (COLABORATIVO)

**Proyecto:** Sistema Web de Gestión Logística de Paquetes Mercado Libre y Control Operativo de Repartidores  
**Institución:** Tecnológico de Estudios Superiores de Ixtapaluca (TESI)  
**Residente:** David Eduardo Gil Matias (Matrícula: 202219822)  
**Empresa Receptora:** BDO Soluciones Efectivas S.A. de C.V.  

---

## 1. ESTADO ACTUAL DEL REPOSITORIO LOCAL
El repositorio Git local ya se encuentra **instalado e inicializado** en la rama principal `main`, con un primer commit estructurado que incluye:
- Backend completo (Python con SQLite y Node.js/Express con MySQL).
- Frontend Glassmorphic 100% en español con soporte para las 3 Agencias (**Biker**, **Juquila**, **BDO**), control de rechazos en bodega, nómina al día y semanal, y gestión de cuentas por Admin.
- Base de datos relacional y scripts de ejecución rápida (`iniciar_sistema.bat` y `subir_a_github.bat`).

---

## 2. PASO A PASO: SUBIR EL PROYECTO A TU CUENTA DE GITHUB

### Opción A (La más rápida y automática):
1. Ve a tu navegador e inicia sesión en [GitHub](https://github.com/).
2. Crea un nuevo repositorio en blanco en: **https://github.com/new**
   - **Repository name:** `sistema-logistica-tesi-mercadolibre` (o el nombre que prefieras).
   - **Visibilidad:** Puedes elegir **Public** o **Private**.
   - **IMPORTANTE:** **NO** marques la casilla *"Add a README file"*, ni *.gitignore*, ni licencia (déjalo completamente vacío).
   - Haz clic en el botón verde **Create repository**.
3. Copia la URL HTTPS que te muestra GitHub (ejemplo: `https://github.com/TuUsuario/sistema-logistica-tesi-mercadolibre.git`).
4. En tu computadora, ve a la carpeta del proyecto y haz doble clic sobre el archivo:
   👉 **`subir_a_github.bat`**
5. Pega la URL cuando el script te lo pida y presiona **Enter**. ¡Listo! El proyecto se subirá automáticamente a la rama `main`.

---

### Opción B (Desde la terminal PowerShell o CMD):
Abre PowerShell en la carpeta del proyecto y ejecuta estos comandos:

```powershell
# 1. Vincular el repositorio remoto de GitHub con tu URL
& "C:\Program Files\Git\cmd\git.exe" remote add origin https://github.com/TuUsuario/sistema-logistica-tesi-mercadolibre.git

# 2. Subir todo el código a la rama principal (main)
& "C:\Program Files\Git\cmd\git.exe" push -u origin main
```

*(Si GitHub te solicita autenticación en una ventana emergente del navegador, solo haz clic en **Sign in with your browser** para autorizar).*

---

## 3. CÓMO AGREGAR AL OTRO INGENIERO COMO COLABORADOR EN GITHUB
Para que tu compañero ingeniero pueda clonar, hacer cambios, subir código y trabajar al mismo tiempo que tú sin restricciones:

1. Entra a tu repositorio en GitHub desde el navegador (ejemplo: `https://github.com/TuUsuario/sistema-logistica-tesi-mercadolibre`).
2. En la barra superior de pestañas del repositorio, haz clic en **⚙️ Settings** (Configuración).
3. En la columna lateral izquierda, busca la sección **Access** y haz clic en **👥 Collaborators** (Colaboradores).
4. GitHub te solicitará confirmar tu contraseña o clave de acceso por seguridad.
5. Haz clic en el botón verde **Add people** (Agregar personas).
6. En la ventana emergente, escribe el **nombre de usuario de GitHub** o el **correo electrónico** del otro ingeniero.
7. Selecciónalo de la lista y haz clic en **Add [nombre-de-usuario] to this repository**.
8. El estado aparecerá como **"Pending Invite"** (Invitación pendiente).
9. Tu compañero recibirá un correo electrónico con el asunto *"Invitation to join [TuUsuario]/..."*.
10. Tu compañero debe abrir ese correo (o entrar directamente a la URL de invitación en GitHub) y hacer clic en el botón verde **Accept Invitation**.

---

## 4. INSTRUCCIONES PARA QUE EL OTRO INGENIERO EMPIECE A TRABAJAR

Pásale estas instrucciones a tu compañero ingeniero una vez que haya aceptado la invitación:

```bash
# 1. Clonar el repositorio en su computadora
git clone https://github.com/TuUsuario/sistema-logistica-tesi-mercadolibre.git

# 2. Entrar a la carpeta
cd sistema-logistica-tesi-mercadolibre

# 3. Crear su propia rama para no sobreescribir el trabajo directo en 'main'
git checkout -b feature/nombre-de-su-mejora

# 4. Probar el sistema abriendo 'frontend/index.html' o ejecutando 'iniciar_sistema.bat'

# 5. Cuando termine sus modificaciones, subirlas a GitHub:
git add .
git commit -m "feat: implementacion de nueva mejora o modulo"
git push origin feature/nombre-de-su-mejora
```

---

## 5. BUENAS PRÁCTICAS DE TRABAJO EN EQUIPO (FLUJO GIT PROFESIONAL)
1. **Rama `main` Protegida:** La rama `main` contiene el código estable y aprobado para la entrega de Residencias TESI.
2. **Pull Requests (PR):** Cuando tu compañero suba su rama con `git push origin feature/...`, ambos pueden entrar a GitHub, revisar los cambios en la pestaña **Pull requests**, y hacer clic en **Merge pull request** para unirlo a `main`.
3. **Mantenerse actualizado:** Antes de empezar a programar cada día, siempre ejecuta en tu terminal:
   ```bash
   git pull origin main
   ```
   para tener los últimos cambios que haya subido tu compañero.
