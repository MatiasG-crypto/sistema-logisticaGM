# GUÍA PARA SUBIR EL PROYECTO A GITHUB Y TRABAJAR EN EQUIPO

**Proyecto:** Sistema Web de Gestión Logística de Paquetes Mercado Libre y Control Operativo de Repartidores  
**Institución:** Tecnológico de Estudios Superiores de Ixtapaluca (TESI)  
**Residente:** David Eduardo Gil Matias (Matrícula: 202219822)  
**Empresa Receptora:** BDO Soluciones Efectivas S.A. de C.V.  

---

## 1. ESTADO ACTUAL DEL REPOSITORIO
El repositorio Git local está inicializado y vinculado a un remoto `origin`. Existen las ramas **`main`** y **`Producción`** (ambas también en el remoto). El repositorio contiene:
- Servidor activo en Python con SQLite (`server.py`), frontend en `frontend/`, pruebas (`test_server.py`, `test_respaldar.py`), `respaldar.py`/`respaldar.bat` y la documentación (`README.md`, `API.md`, `MANUAL_USUARIO.md`).
- La carpeta `backend/` (Node.js/MySQL) es una referencia sin terminar y no es el servidor en uso.
- Scripts de ejecución (`iniciar_sistema.bat`) y de ayuda para publicar (`subir_a_github.bat`).

### Qué NO se versiona
El `.gitignore` excluye: `logistica.db` (y sus `-wal`, `-shm`, `-journal`), `respaldos/`, `.env` y `backend/.env` (solo `.env.example` se versiona) y `node_modules/`. **La base de datos y los secretos nunca deben subirse a GitHub.** Antes de cada `git add .` revisa `git status`.

---

## 2. SECRETOS EN EL HISTORIAL (ROTAR ANTES DE PUBLICAR)
Borrar un archivo en un commit nuevo **no** lo quita del historial. Verificado con `git log`: el primer commit (`f51ab71`) incluyó `backend/.env` y `logistica.db`, que hoy ya no están versionados pero **siguen en el historial**, visibles para quien clone el repositorio. Mientras no se reescriba el historial:
1. Considera comprometidos todos los secretos que alguna vez estuvieron versionados y **cámbialos (rota)**: contraseñas de base de datos, `JWT_SECRET` del `backend/.env` de referencia, contraseñas de usuarios reales y cualquier token.
2. Cambia las contraseñas de las cuentas del sistema que usaran valores publicados (en el sistema actual todas las cuentas deben cambiar su contraseña al primer inicio de sesión).
3. Si el repositorio es **público**, hazlo privado hasta terminar la rotación. Reescribir el historial (por ejemplo con `git filter-repo`) es una operación destructiva que requiere coordinar con todos los colaboradores; consúltalo antes de hacerlo.

---

## 3. SUBIR EL PROYECTO A TU CUENTA DE GITHUB

### Opción A: script
1. Inicia sesión en [GitHub](https://github.com/) y crea un repositorio en blanco en https://github.com/new (sin README, `.gitignore` ni licencia). Se recomienda **Private**.
2. Copia la URL HTTPS del repositorio.
3. Ejecuta `subir_a_github.bat` en la carpeta del proyecto y pega la URL cuando se solicite. El script hace `git add .` y un commit automáticamente: revisa antes `git status` y que `.gitignore` esté vigente.

### Opción B: terminal
```powershell
git remote add origin https://github.com/TuUsuario/tu-repositorio.git
git push -u origin main
```
Si GitHub pide autenticación, elige **Sign in with your browser**. Si el remoto `origin` ya existe, usa `git remote -v` para verlo y `git remote set-url origin <URL>` para cambiarlo.

---

## 4. AGREGAR A OTRO INGENIERO COMO COLABORADOR
1. En tu repositorio de GitHub entra a **Settings**.
2. Sección **Access**, **Collaborators**; confirma tu contraseña si se solicita.
3. **Add people**, escribe el usuario o correo del colaborador y selecciónalo.
4. Aparecerá como "Pending Invite". El colaborador debe aceptar la invitación recibida por correo (**Accept Invitation**).

---

## 5. INSTRUCCIONES PARA EL COLABORADOR

```bash
# 1. Clonar
git clone https://github.com/TuUsuario/tu-repositorio.git
cd tu-repositorio

# 2. Crear su propia rama
git checkout -b feature/nombre-de-su-mejora

# 3. Probar: python server.py --demo (con base vacía) o iniciar_sistema.bat
#    y ejecutar las pruebas:
python -m unittest

# 4. Subir sus cambios
git add <archivos>
git commit -m "feat: descripción del cambio"
git push origin feature/nombre-de-su-mejora
```
El frontend se abre desde el servidor (`http://localhost:5000`); abrir `frontend/index.html` directamente **no** funciona porque necesita la API de `server.py`.

### Respaldar ANTES de actualizar (`git pull`, cambio de rama, `merge`)
`logistica.db` y `backend/.env` no están versionados: viven solo en tu equipo y **no se recuperan desde GitHub**. Antes de `git pull`, `git checkout`, `git merge` o `git reset`:
1. Detén el servidor.
2. Ejecuta `respaldar.bat` (o `python respaldar.py`) y copia además `backend/.env` (si existe) a un lugar seguro.
3. Después de actualizar, verifica que `logistica.db` y `backend/.env` siguen en su lugar y vuelve a ejecutar `python -m unittest`.
Cada colaborador usa su propia base local; no se comparte la base real por GitHub (para compartir datos de prueba usa `--demo`).

---

## 6. BUENAS PRÁCTICAS DE EQUIPO
1. **Ramas:** `main` contiene el código estable y `Producción` la versión destinada a la operación; trabaja en ramas `feature/...` y únelas mediante Pull Request, tras revisar los cambios y ejecutar `python -m unittest`. Acordar con el equipo cuál rama se despliega.
2. **Pull Requests:** revisa los cambios en la pestaña **Pull requests** antes de **Merge pull request**. Si deseas que `main` quede protegida, actívalo en Settings, Branches (depende del plan de GitHub).
3. **Actualizarse:** antes de empezar cada día, y después de respaldar (punto 5):
   ```bash
   git pull origin main
   ```
4. **Nunca versionar** secretos, bases de datos ni respaldos; si lo hiciste por error, rota el secreto (sección 2).
