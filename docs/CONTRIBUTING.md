# Flujo de trabajo en Git (proyecto individual)

El historial de Git es evidencia del proceso: debe mostrar el avance **fase por fase**, con commits pequeños y descriptivos, no una carga única al final.

## Configuración (una vez)

```bash
git config --global user.name  "Tu Nombre"
git config --global user.email "correo-de-tu-cuenta@github.com"   # el mismo de GitHub
```

## Reglas

- **Un commit por cambio con sentido.** Por ejemplo: perfilado del censo, diagnóstico de DENUE, una vista de KPI.
- **Formato del mensaje:** `tipo(alcance): descripción`, con tipos `feat`, `fix`, `docs`, `sql`, `analysis`, `chore`, `data`.
- **Qué no se sube:** crudos pesados (ya los excluye `.gitignore`), `.env` ni contraseñas.
- **Qué sí se sube:** `data/processed/phase1/raw_manifest.csv`, con la huella SHA-256 de cada crudo.
- **Una etiqueta al cerrar cada paso**, para tener una foto de cada checkpoint en el mismo repositorio:
  ```bash
  git tag -a checkpoint-fase1 -m "Checkpoint Fase 1: datos y geografía"
  git push origin checkpoint-fase1
  ```
- **Ramas (opcional):** sirven para experimentar sin romper `main`. Ejemplo: `git switch -c fase3/lisa`, y al terminar `git switch main && git merge fase3/lisa`.

## Commits sugeridos por paso

| Paso | Commits |
|---|---|
| 1 | `chore: estructura y requirements` · `docs: fuentes y trazabilidad` · `docs: decisión de unidad geográfica` · `feat(fase1): script de evaluación` · `docs(fase1): reporte con datos reales` |
| 2 | `docs: modelo dimensional y diagrama` · `sql: esquema e índices espaciales` · `sql: vistas de KPIs` · `docs: diccionario de datos` |
| 3 | `feat(etl): limpieza censo` · `feat(etl): limpieza DENUE` · `feat(etl): limpieza delitos` · `feat(etl): unión espacial y carga` · `sql: validaciones` |
| 4 | `analysis: mapas` · `analysis: correlaciones` · `analysis: Moran global y pesos` · `analysis: LISA` · `analysis: Moran bivariado` |
| 5 | `docs: README completo` · `docs: reporte técnico` |
