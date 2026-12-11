# data/raw — datos originales (solo lectura)

Coloca aquí los archivos **tal como se descargaron**. Ningún script escribe en esta carpeta.
Los archivos pesados no se versionan (ver `.gitignore`). Su integridad se verifica con
`data/processed/phase1/raw_manifest.csv` (SHA-256).

```text
data/raw/
├── inegi_censo2020/        RESAGEBURB_31CSV20.csv            (Censo 2020, AGEB y manzana urbana, Yucatán)
├── inegi_marco_geo2020/    <carpeta descomprimida>/.../31a.shp (+ .dbf .shx .prj .cpg)  [y opcional 31mun.shp]
├── inegi_denue/            <carpeta descomprimida>/.../denue_inegi_31_.csv
└── seguridad/              <dataset de delitos aprobado>.csv
```

Los scripts buscan los archivos por patrón (`config/sources.yaml → glob`), así que pueden quedar
dentro de las subcarpetas que trae cada ZIP. Si hay varios CSV en `seguridad/`, se usa el primero
en orden alfabético: deja solo el oficial o ajusta el `glob`.
