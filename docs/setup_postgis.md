# Base de datos PostgreSQL + PostGIS

Hay dos opciones; el proyecto funciona igual con cualquiera. Todos los scripts SQL se ejecutan con
`python -m src.run_sql`, así que no hace falta tener `psql` instalado.

## Opción A — Supabase (en la nube, sin instalar nada) · usada en este proyecto

1. **Crear la cuenta y el proyecto.** Entra a <https://supabase.com> → *Start your project*, inicia sesión con GitHub y elige *New project*.
   - **Name:** `merida-urban-intelligence`.
   - **Database Password:** usa el botón *Generate a password* (solo letras y números) y guárdala.
   - **Region:** la más cercana, por ejemplo *East US*.
   - Espera 1–2 minutos a que el proyecto quede listo.
2. **Activar PostGIS.** En el menú izquierdo: *Database → Extensions*, busca `postgis` y actívalo.
3. **Copiar la cadena de conexión.** Botón **Connect** (arriba) → pestaña *Connection String* → **Session pooler** (no "Direct connection", que no funciona en todas las redes). Copia la URI, que empieza con `postgresql://postgres.`.
4. **Crear `.env`** en la raíz del repo:
   ```bash
   cp .env.example .env
   ```
   Abre `.env` con el Bloc de notas. Quita el `#` de la línea `DATABASE_URL=`, pega tu cadena y reemplaza `[YOUR-PASSWORD]` por tu contraseña, **sin corchetes**.
5. **Probar la conexión y crear el esquema:**
   ```bash
   python -m src.run_sql --check
   python -m src.run_sql sql/01_schema.sql
   ```
   Debe mostrar `PostGIS: 3.x` y `Ejecutando sql/01_schema.sql ... OK`.

Las tablas se ven en Supabase en *Table Editor*; elige el esquema `dw` en el selector de esquemas.
El plan gratuito (500 MB) alcanza de sobra: el DW completo ocupa unos 16 MB.

## Opción B — PostgreSQL local en Windows

Necesitas unos 1.5 GB libres en disco.

### 1. Instalar PostgreSQL 16

1. Descarga el instalador de PostgreSQL 16 para Windows desde <https://www.postgresql.org/download/windows/> (instalador de EDB).
2. Ejecútalo con las opciones por defecto:
   - **Componentes:** deja marcados *PostgreSQL Server*, *pgAdmin 4*, *Stack Builder* y *Command Line Tools*.
   - **Contraseña del usuario `postgres`:** elige una y **anótala**; la necesitarás en el `.env`.
   - **Puerto:** `5432`.
3. Al final, deja marcado **"Launch Stack Builder at exit"**.

### 2. Instalar PostGIS con Stack Builder

1. En Stack Builder, elige el servidor **PostgreSQL 16 on port 5432**.
2. Entra a *Spatial Extensions* y marca **PostGIS 3.x Bundle for PostgreSQL 16**.
3. Sigue el asistente y acepta los valores por defecto. Si pregunta si quieres crear una base de ejemplo, puedes decir que no.

### 3. Agregar `psql` al PATH de Git Bash (una sola vez)

```bash
echo 'export PATH="$PATH:/c/Program Files/PostgreSQL/16/bin"' >> ~/.bashrc
source ~/.bashrc
psql --version
```

### 4. Crear la base de datos y el esquema

Desde la raíz del repo:

```bash
createdb -U postgres merida_dw
psql -U postgres -d merida_dw -c "CREATE EXTENSION postgis; SELECT postgis_version();"
psql -U postgres -d merida_dw -f sql/01_schema.sql
psql -U postgres -d merida_dw -c "\dt dw.*"
```

Debes ver 8 tablas en el esquema `dw`. Las vistas (`sql/03_views.sql`) se crean después de cargar los datos con el ETL (Paso 3).

### 5. Configurar credenciales

```bash
cp .env.example .env
```

Edita `.env` y pon tu contraseña en `PGPASSWORD`. El archivo `.env` no se sube a Git.

## Problemas comunes

| Síntoma | Solución |
|---|---|
| `psql: command not found` | Repite el paso 3 o abre una nueva ventana de Git Bash |
| `password authentication failed` | Usa la contraseña que elegiste en la instalación |
| `extension "postgis" is not available` | PostGIS no se instaló: repite el paso 2 (Stack Builder está en el menú Inicio) |
| `No se pudo conectar … Network is unreachable` (Supabase) | Usaste la cadena *Direct connection*: cambia a **Session pooler** |
| `password authentication failed` (Supabase) | Revisa que reemplazaste `[YOUR-PASSWORD]` sin dejar los corchetes. Si no la recuerdas: *Project Settings → Database → Reset database password* |
| `psql` se queda esperando sin hacer nada | En Git Bash, usa `winpty psql -U postgres -d merida_dw` para el modo interactivo |
