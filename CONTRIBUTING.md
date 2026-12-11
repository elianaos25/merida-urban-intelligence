# Guía de colaboración en Git

La rúbrica evalúa la colaboración **a partir del historial de Git de este mismo repositorio**. Debe verse trabajo técnico, analítico o de documentación de **todos** los integrantes, **en todas las fases**, desde **cuentas individuales**. Un solo commit, una carga masiva al final o trabajo atribuible a una sola persona reduce mucho la calificación de colaboración.

## 1. Configuración inicial (cada integrante, una vez)

```bash
git config --global user.name  "Nombre Apellido"
git config --global user.email "correo-de-tu-cuenta@github.com"   # el MISMO correo de tu cuenta GitHub
git clone https://github.com/<org-o-usuario>/merida-urban-intelligence.git
cd merida-urban-intelligence
python -m venv .venv && source .venv/bin/activate                  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                               # credenciales locales; .env NO se sube
```

> Si el correo de `git config` no coincide con el de tu cuenta de GitHub, tus commits no se te atribuyen. Compruébalo con `git log --format='%an <%ae>' | sort | uniq -c`.

## 2. Ramas

```
main                      ← siempre ejecutable; solo entra por Pull Request
 ├─ fase1/censo-perfilado
 ├─ fase1/denue-perfilado
 ├─ fase2/esquema-dw
 ├─ fase2/etl-denue
 └─ fase3/lisa ...
```

- **Nombre:** `faseN/descripcion-corta`.
- **Una rama por tarea pequeña**, de 1 a 3 días como máximo. Las ramas largas generan conflictos.
- **Nadie hace `push` directo a `main`.** Para impedirlo:
  - Activa *Settings → Branches → Branch protection rule* para `main`.
  - Marca "Require a pull request before merging" con 1 aprobación.
- **Al fusionar, usa *Merge commit* o *Rebase*, no *Squash*.** *Squash* convierte los commits de una rama en uno solo y diluye quién hizo qué.

## 3. Flujo diario

```bash
git switch main && git pull                      # partir de lo último
git switch -c fase1/denue-perfilado              # nueva rama
# ... trabajar ...
git add src/phase1_assessment.py docs/data_sources.md
git commit -m "feat(fase1): diagnóstico de coordenadas en DENUE"
git push -u origin fase1/denue-perfilado
# Abrir Pull Request en GitHub → otro integrante revisa → merge
```

## 4. Convención de commits

Formato: `tipo(alcance): descripción en imperativo`

| tipo | uso | ejemplo |
|---|---|---|
| `feat` | código nuevo | `feat(etl): unión espacial de delitos a AGEB` |
| `fix` | corrección | `fix(fase1): ceros a la izquierda en clave AGEB` |
| `docs` | documentación | `docs: justificación de la AGEB urbana` |
| `sql` | scripts SQL | `sql: vistas de KPIs económicos` |
| `analysis` | analítica / figuras | `analysis: LISA de tasa delictiva` |
| `chore` | estructura, dependencias | `chore: agrega esda a requirements` |
| `data` | manifiesto / metadata de fuentes | `data: registra corte DENUE 05/2025` |

**Reglas:**
- Haz commits pequeños y frecuentes, cada uno con un propósito.
- No subas archivos crudos pesados: ya los excluye `.gitignore`.
- Sí sube `data/processed/phase1/raw_manifest.csv`, que guarda la huella SHA-256 de cada crudo.
- No subas `.env` ni contraseñas.

## 5. Reparto de responsabilidades (ajustar a los nombres del equipo)

Cada persona es **dueña** de una capa de datos de principio a fin: Fase 1 → ETL → KPIs → análisis. Así cada fase tiene commits de todos. Además, cada quien **revisa** el PR de otra persona.

| Integrante | Capa principal | Fase 1 | Fase 2 (DW + ETL) | Fase 3 (analítica) | Entregables |
|---|---|---|---|---|---|
| **A** | Demográfica (Censo) | Perfilado del censo, supresión `*`, llaves | `dim_ageb` + atributos censales, KPIs demográficos | Mapas demográficos, Moran global | README: fuentes y KPIs |
| **B** | Económica (DENUE) | Perfilado DENUE, SCIAN, concordancia AGEB | `fact_establecimiento`, `dim_actividad`, KPIs económicos | Correlaciones | Reporte: hallazgos económicos |
| **C** | Seguridad (delitos) | Coordenadas, fechas, tipos, prueba punto-en-polígono | `fact_incidente`, `dim_tiempo`, `dim_delito`, KPIs de seguridad | LISA, Moran bivariado | Reporte: hallazgos de seguridad |
| **D** | Geografía + DW | Polígonos, CRS, validez, islas, decisión AGEB | `01_schema.sql`, índices espaciales, `02_load.sql`, validaciones | Matriz de pesos y su justificación | README: PostGIS/modelo, reproducibilidad |

Con 3 integrantes, D se reparte entre A y C. Con 5, uno toma `sql/03_views.sql` y el reporte PDF.

## 6. Plan de commits por paso

| Paso | Commits esperados (mínimo uno por integrante) |
|---|---|
| 1 — Fase 1 | `chore` estructura (D) · `docs` fuentes (A) · `docs` unidad geográfica (D) · `feat` perfilado DENUE (B) · `feat` diagnóstico delitos (C) · `docs` reporte Fase 1 con datos reales (todos revisan) |
| 2 — Diseño DW | `docs` modelo y diagrama (D) · `sql` dimensiones (A, C) · `sql` hechos (B, C) · `sql` vistas KPI por capa (A, B, C) · `docs` diccionario (todos) |
| 3 — ETL | `feat` clean censo (A) · `feat` clean DENUE (B) · `feat` clean delitos (C) · `feat` carga y validaciones (D) |
| 4 — Analítica | `analysis` mapas (A) · correlaciones (B) · LISA/bivariado (C) · pesos espaciales (D) |
| 5 — Entregables | Cada quien redacta la sección de su capa en el README y en el reporte |

## 7. Pull Requests y revisión

- Usa la plantilla de `.github/pull_request_template.md`.
- El revisor **ejecuta** el código, no solo lo lee.
- Los comentarios de revisión cuentan como evidencia de colaboración en GitHub.
- **Resolver conflictos:**
  1. `git switch mi-rama && git pull --rebase origin main`
  2. Edita los archivos marcados.
  3. `git add` y luego `git rebase --continue`.
  4. Sube con `git push --force-with-lease`.

## 8. Checkpoints

Al cerrar cada paso, D (o quien se designe) crea una etiqueta. Así queda una foto de cada checkpoint **en el mismo repositorio**:

```bash
git switch main && git pull
git tag -a checkpoint-fase1 -m "Checkpoint Fase 1: datos y geografía"
git push origin checkpoint-fase1
```
