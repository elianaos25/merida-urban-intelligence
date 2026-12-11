# Reporte de Fase 1 — Evaluación de datos y geografía
_Generado automáticamente por `src/phase1_assessment.py` el 2026-12-11 09:42._

**Área de estudio:** prefijo CVEGEO `310500001` (entidad 31, municipio 050, localidad 0001). **CRS de trabajo:** EPSG:6372; **áreas:** EPSG:6371.

## 1. Inventario de archivos crudos (trazabilidad)
| path                                                                                                         |   size_mb | modified            | sha256                                                           |
|:-------------------------------------------------------------------------------------------------------------|----------:|:--------------------|:-----------------------------------------------------------------|
| inegi_censo2020\ageb_mza_urbana_31_cpv2020\conjunto_de_datos\conjunto_de_datos_ageb_urbana_31_cpv2020.csv    |    23.238 | 2026-12-11T07:29:32 | a7215cad3366e3e6e0440649c95ea9cd751a5059fe55afa4bd9f2a29b5f39642 |
| inegi_censo2020\ageb_mza_urbana_31_cpv2020\diccionario_de_datos\diccionario_datos_ageb_urbana_31_cpv2020.csv |     0.064 | 2026-12-11T07:29:32 | ce431d4c1babae83fc4df1fad888290a3b4c756765510e159b9bede4dca5d265 |
| inegi_censo2020\ageb_mza_urbana_31_cpv2020\metadatos\metadatos_ageb_urbana_31_cpv2020.txt                    |     0.002 | 2026-12-11T07:29:32 | 6695c01d620e72a90fee4fc479f031efc1855e569848c44e7342e5f9091a816d |
| inegi_censo2020\ageb_mza_urbana_31_cpv2020_csv.zip                                                           |     6.044 | 2026-12-11T07:29:32 | 5cc69c7a9f0f248e1e19f960b4498a5459d4bedbc1bdc5dd7f98bfac44f99180 |
| inegi_denue\conjunto_de_datos\denue_inegi_31_.csv                                                            |    74.91  | 2026-12-11T07:30:11 | 21ecf9035fe62d68cdec64f87272746526715eb78922104a65ff8dbf93af69e8 |
| inegi_denue\denue_31_csv.zip                                                                                 |    11.748 | 2026-12-11T07:30:11 | 577e03d7f854af2f3b0d71a7182f918c8b8c1abb712172f0c7ac5e299ec39a88 |
| inegi_denue\diccionario_de_datos\denue_diccionario_de_datos.csv                                              |     0.011 | 2026-12-11T07:30:11 | 69a6991d47f975df7625be7840c3eda54cc7a517e33e15ca58c85c76dcb584f1 |
| inegi_denue\metadatos\metadatos_denue.txt                                                                    |     0.001 | 2026-12-11T07:30:11 | 4d68e40e73751700c06a3455e38278443fea29636f49b09ebf184e93379b99ab |
| inegi_marco_geo2020\31_yucatan.zip                                                                           |    50.57  | 2026-12-11T07:30:04 | c486f642edbae13e51e219374d15f432758d565f86bc83472e6ec2c70b1e8f81 |
| inegi_marco_geo2020\catalogos\contenido.pdf                                                                  |     0.351 | 2026-12-11T07:30:05 | f68ff09cdbf8411ad78ab1879d0ad65dc0f41a4c0ded7e79bde8c620888597b3 |
| inegi_marco_geo2020\catalogos\contenido.txt                                                                  |     0.011 | 2026-12-11T07:30:05 | 37a3b01a14d3e90d6315a5b2087747e510ca1a947dc6b588870e3f44c2a4bcf7 |
| inegi_marco_geo2020\catalogos\entidades_federativas.csv                                                      |     0.001 | 2026-12-11T07:30:05 | 726e50ad8a35e4406b79ab109d04897a7a6ec97c8d89244084de5f6f9b7658fb |
| inegi_marco_geo2020\catalogos\entidades_federativas.pdf                                                      |     0.426 | 2026-12-11T07:30:05 | 7362cfd70917ccc85b7f10cfeda1a42ac9d31608d10eadf6262f14a56edd49f8 |
| inegi_marco_geo2020\catalogos\localidades_islas.csv                                                          |     0.024 | 2026-12-11T07:30:05 | 2246b94b7864e9dc141cfa8ece7faa18a3abbad327cc725aa36f419039ba3b18 |
| inegi_marco_geo2020\catalogos\localidades_islas.pdf                                                          |     0.723 | 2026-12-11T07:30:05 | c28b2f82d97797e4a6d4052c0957243f7397d651f8970f201c6616e85f49f066 |
| inegi_marco_geo2020\catalogos\localidades_rurales_que_rebasan_AGEB.csv                                       |     0.129 | 2026-12-11T07:30:05 | 44199007b3439e1933d0a228807361fbef42a85e422e4cc71012d9e8c00d7df9 |
| inegi_marco_geo2020\catalogos\localidades_rurales_que_rebasan_AGEB.pdf                                       |     2.306 | 2026-12-11T07:30:05 | 8ea24c99c91c26d03284452da3f8539efaa9113f24c549940b5e2073bf45222a |
| inegi_marco_geo2020\catalogos\localidades_rurales_que_rebasan_su_municipio.csv                               |     0.043 | 2026-12-11T07:30:05 | 77cfe8ed4f7708f6851e3c3e2a07336aaf50d980973fd2f9c4aec2709a66db21 |
| inegi_marco_geo2020\catalogos\localidades_rurales_que_rebasan_su_municipio.pdf                               |     0.859 | 2026-12-11T07:30:05 | c1de0439c7706db6d2879d6b93a90a2ebf386e4c5e5edc93cc78ec03c13f5be0 |
| inegi_marco_geo2020\catalogos\localidades_urbanas_que_rebasan_su_municipio.csv                               |     0.003 | 2026-12-11T07:30:05 | 05acb5830748b0a963b965dd3ff7a2bcf380856494ce2f047f2fe63c87e4e7a4 |
| inegi_marco_geo2020\catalogos\localidades_urbanas_que_rebasan_su_municipio.pdf                               |     0.453 | 2026-12-11T07:30:05 | c04bfc3ffc98e8568a77e3d41dbb904ded239bfdfb5ae1b9110be8851ded3849 |
| inegi_marco_geo2020\catalogos\localidades_urbanas_y_rurales_amanzanadas.csv                                  |     1.62  | 2026-12-11T07:30:05 | d1da4169487093ad7065b881ebaa9dc4f11e6257d44476c00bbfa7a9475fdb89 |
| inegi_marco_geo2020\catalogos\localidades_urbanas_y_rurales_amanzanadas.pdf                                  |    10.864 | 2026-12-11T07:30:05 | 34aab06e2356701c02a4a550b922411d41fd84e1627a73e22a62dbb8fb47d587 |
| inegi_marco_geo2020\catalogos\léeme.pdf                                                                      |     0.137 | 2026-12-11T07:30:05 | 9dc6ac331f52e765ab29ee64cfb8e0ac1fc01924ed8efdbc994d007d8f3b81a8 |
| inegi_marco_geo2020\catalogos\léeme.txt                                                                      |     0.007 | 2026-12-11T07:30:05 | f1558f97e4dd00e8d06757987999d8c7480f18dc90850b01a2a53161a3404c48 |
| inegi_marco_geo2020\catalogos\municipios.csv                                                                 |     0.083 | 2026-12-11T07:30:05 | e3afc2050e1545b8c1e4c4ef8a4c9eba91ea804902a1534327d52458e6b7ee13 |
| inegi_marco_geo2020\catalogos\municipios.pdf                                                                 |     0.956 | 2026-12-11T07:30:05 | 9c34ae27dc6f993a76416e642cc68476af5163161e34faa8e68f546d2d7819ab |
| inegi_marco_geo2020\conjunto_de_datos\31a.cpg                                                                |     0     | 2026-12-11T07:30:05 | 7f098dfcf5900e5de7ed0d3d6f280a629e3dd3dd8ac4f475abbe496dc860b806 |
| inegi_marco_geo2020\conjunto_de_datos\31a.dbf                                                                |     0.042 | 2026-12-11T07:30:05 | e379daef4e8d3880bdc1f77d836f44039a6e86341b75916acb4c3a18c48acb56 |
| inegi_marco_geo2020\conjunto_de_datos\31a.prj                                                                |     0     | 2026-12-11T07:30:05 | 198631fa0ed03cd26b498b11f4d4a640a524c05b2d2da0ffde71f5280f8826e4 |
| inegi_marco_geo2020\conjunto_de_datos\31a.shp                                                                |     1.408 | 2026-12-11T07:30:05 | b0bf9001defd592a5e8e343dcce1a2739aa9b0fc97064df47b2483d48ad4fc8b |
| inegi_marco_geo2020\conjunto_de_datos\31a.shx                                                                |     0.012 | 2026-12-11T07:30:05 | 5c610aef7196dcca48c080e351cecd5216fcdb6bddde4fbb6b7bad12cc0900d7 |
| inegi_marco_geo2020\conjunto_de_datos\31ar.cpg                                                               |     0     | 2026-12-11T07:30:05 | 8a7c3091beedbddfaf2aa1f5a9ac078c60543cfe2c41969f923fa8d1abe5e66c |
| inegi_marco_geo2020\conjunto_de_datos\31ar.dbf                                                               |     0.007 | 2026-12-11T07:30:05 | 3dc22e2bcebc3d57245a6d3bcaeade03bb3e0812c5b1de98879f18138dc5b17b |
| inegi_marco_geo2020\conjunto_de_datos\31ar.prj                                                               |     0     | 2026-12-11T07:30:05 | bd82a94871124338849a550a4d6750444cd97ca4ff80ac52ae5917e304377dc7 |
| inegi_marco_geo2020\conjunto_de_datos\31ar.shp                                                               |     1.995 | 2026-12-11T07:30:05 | 5d8928b6963646a42a6293104a63c9bfc5297821460f8ef78a306a1c41cc50c0 |
| inegi_marco_geo2020\conjunto_de_datos\31ar.shx                                                               |     0.003 | 2026-12-11T07:30:05 | d16f578fa8c1e9a85a4cfab0c601b59f36c6da4bd6901958093af59acd497d03 |
| inegi_marco_geo2020\conjunto_de_datos\31cd.cpg                                                               |     0     | 2026-12-11T07:30:05 | 7f098dfcf5900e5de7ed0d3d6f280a629e3dd3dd8ac4f475abbe496dc860b806 |
| inegi_marco_geo2020\conjunto_de_datos\31cd.dbf                                                               |     0.024 | 2026-12-11T07:30:05 | 1cdb72fb98244d5451e47a0412d032e8146bf5e8f75bb8aa3397aa0ba7ad5878 |
| inegi_marco_geo2020\conjunto_de_datos\31cd.prj                                                               |     0     | 2026-12-11T07:30:05 | 198631fa0ed03cd26b498b11f4d4a640a524c05b2d2da0ffde71f5280f8826e4 |
| inegi_marco_geo2020\conjunto_de_datos\31cd.shp                                                               |     0.031 | 2026-12-11T07:30:05 | 4e9daee26f3fe400624fcf0bfea8faee0039c6ffe05e7bbcb0ab37b1d1874bd6 |
| inegi_marco_geo2020\conjunto_de_datos\31cd.shx                                                               |     0.003 | 2026-12-11T07:30:05 | fc153a6946032683661a98fb1b35477ce2dffdad11c80e962b64af946be7729e |
| inegi_marco_geo2020\conjunto_de_datos\31e.cpg                                                                |     0     | 2026-12-11T07:30:05 | 7f098dfcf5900e5de7ed0d3d6f280a629e3dd3dd8ac4f475abbe496dc860b806 |
| inegi_marco_geo2020\conjunto_de_datos\31e.dbf                                                                |    22.585 | 2026-12-11T07:30:05 | 69ae209658ee8f46e642f716a68dc559b546581804d70e26c9d6c08fd9e3fd34 |
| inegi_marco_geo2020\conjunto_de_datos\31e.prj                                                                |     0     | 2026-12-11T07:30:05 | 198631fa0ed03cd26b498b11f4d4a640a524c05b2d2da0ffde71f5280f8826e4 |
| inegi_marco_geo2020\conjunto_de_datos\31e.shp                                                                |    13.065 | 2026-12-11T07:30:05 | 3fe37eb92d5e69e389fe65f99ccbfb2e706a6df66da74fdb484149da7d5edfb4 |
| inegi_marco_geo2020\conjunto_de_datos\31e.shx                                                                |     1.051 | 2026-12-11T07:30:05 | 8aaded8e103bfe8a742d78f861a5185edc58cff4c7fca04b0ed905266084643a |
| inegi_marco_geo2020\conjunto_de_datos\31ent.cpg                                                              |     0     | 2026-12-11T07:30:05 | 8a7c3091beedbddfaf2aa1f5a9ac078c60543cfe2c41969f923fa8d1abe5e66c |
| inegi_marco_geo2020\conjunto_de_datos\31ent.dbf                                                              |     0     | 2026-12-11T07:30:05 | ff38617a542472a042d8e66a29a98a730ce2fd8b308a0ca0a5e2d3573187a903 |
| inegi_marco_geo2020\conjunto_de_datos\31ent.prj                                                              |     0     | 2026-12-11T07:30:05 | bd82a94871124338849a550a4d6750444cd97ca4ff80ac52ae5917e304377dc7 |
| inegi_marco_geo2020\conjunto_de_datos\31ent.shp                                                              |     0.113 | 2026-12-11T07:30:05 | 00f2358bd3065295ad6b5afbba96808f7f799e4b593e20fa0610dfad6e661abb |
| inegi_marco_geo2020\conjunto_de_datos\31ent.shx                                                              |     0     | 2026-12-11T07:30:05 | c52ae61977413d2ebaba8ce75e57c07322edb7cf3e1f249f38d15afb56cb4ced |
| inegi_marco_geo2020\conjunto_de_datos\31fm.cpg                                                               |     0     | 2026-12-11T07:30:05 | 09fc313075748ce8ead962229ed89c919d5a9ff71974ee725a0b48bb87d975a2 |
| inegi_marco_geo2020\conjunto_de_datos\31fm.dbf                                                               |   142.45  | 2026-12-11T07:30:05 | 933b9859cab7a581173e95d617da0eeed86902211f1d9fd342a9b36e8b81091c |
| inegi_marco_geo2020\conjunto_de_datos\31fm.prj                                                               |     0     | 2026-12-11T07:30:05 | d406088320e71d039e96fc3f4455e00e03fb02efaa8a795563db20f6ef087501 |
| inegi_marco_geo2020\conjunto_de_datos\31fm.shp                                                               |    24.638 | 2026-12-11T07:30:06 | af66098382da6f5d0ee632c00a73cdae4513f249e620cbdc95b5a87e54e13a39 |
| inegi_marco_geo2020\conjunto_de_datos\31fm.shx                                                               |     1.812 | 2026-12-11T07:30:06 | d9347a77cd608d30fabe48be4983afd07ad17523c7dfabe2ee51126234438b88 |
| inegi_marco_geo2020\conjunto_de_datos\31l.cpg                                                                |     0     | 2026-12-11T07:30:06 | 7f098dfcf5900e5de7ed0d3d6f280a629e3dd3dd8ac4f475abbe496dc860b806 |
| inegi_marco_geo2020\conjunto_de_datos\31l.dbf                                                                |     0.095 | 2026-12-11T07:30:06 | 254fd3c4aa419348869a7c9282f6ab5467e331e9eb3e39400525c85086cbaee3 |
| inegi_marco_geo2020\conjunto_de_datos\31l.prj                                                                |     0     | 2026-12-11T07:30:06 | 198631fa0ed03cd26b498b11f4d4a640a524c05b2d2da0ffde71f5280f8826e4 |
| inegi_marco_geo2020\conjunto_de_datos\31l.shp                                                                |     0.817 | 2026-12-11T07:30:06 | d39e81fba89113bfc0c36e3b169abb07aff7f8b6de4f7d199a037230a630c701 |
| inegi_marco_geo2020\conjunto_de_datos\31l.shx                                                                |     0.005 | 2026-12-11T07:30:06 | 450c5557ff1cdedfecb22653dbd645e5a2f9b75e937ebfc974c40d9d44c366bb |
| inegi_marco_geo2020\conjunto_de_datos\31lpr.cpg                                                              |     0     | 2026-12-11T07:30:06 | 8a7c3091beedbddfaf2aa1f5a9ac078c60543cfe2c41969f923fa8d1abe5e66c |
| inegi_marco_geo2020\conjunto_de_datos\31lpr.dbf                                                              |     1.618 | 2026-12-11T07:30:06 | a69a353e52e6992f745b93af010f9d390731c692496f3f79976fa46d4f99f64b |
| inegi_marco_geo2020\conjunto_de_datos\31lpr.prj                                                              |     0     | 2026-12-11T07:30:06 | bd82a94871124338849a550a4d6750444cd97ca4ff80ac52ae5917e304377dc7 |
| inegi_marco_geo2020\conjunto_de_datos\31lpr.shp                                                              |     0.283 | 2026-12-11T07:30:06 | 85ff03e8e762817c6ec369c3463e3e34d8fe3a7cc61884d45e27821f7deccefd |
| inegi_marco_geo2020\conjunto_de_datos\31lpr.shx                                                              |     0.081 | 2026-12-11T07:30:06 | 8c179519124b397d6e9a0ba16ee3a586682380ac67acd34455fa78d936137b08 |
| inegi_marco_geo2020\conjunto_de_datos\31m.cpg                                                                |     0     | 2026-12-11T07:30:06 | 7f098dfcf5900e5de7ed0d3d6f280a629e3dd3dd8ac4f475abbe496dc860b806 |
| inegi_marco_geo2020\conjunto_de_datos\31m.dbf                                                                |     2.641 | 2026-12-11T07:30:06 | 221d9fe51f5c9348a982e0db60af6bcbd84b220b16cb768cadd2de4727972d5e |
| inegi_marco_geo2020\conjunto_de_datos\31m.prj                                                                |     0     | 2026-12-11T07:30:06 | 198631fa0ed03cd26b498b11f4d4a640a524c05b2d2da0ffde71f5280f8826e4 |
| inegi_marco_geo2020\conjunto_de_datos\31m.shp                                                                |    11.79  | 2026-12-11T07:30:06 | 1e598965786d74d6e8c25c39094d9d7ec1ead5a769408e7bc8a6d7ddc11b1ed8 |
| inegi_marco_geo2020\conjunto_de_datos\31m.shx                                                                |     0.384 | 2026-12-11T07:30:06 | b332341f8a0a4b280a2b264bb8c05dd9147d566710bc9b5b8ac9f3a8de0e3272 |
| inegi_marco_geo2020\conjunto_de_datos\31mun.cpg                                                              |     0     | 2026-12-11T07:30:06 | 8a7c3091beedbddfaf2aa1f5a9ac078c60543cfe2c41969f923fa8d1abe5e66c |
| inegi_marco_geo2020\conjunto_de_datos\31mun.dbf                                                              |     0.01  | 2026-12-11T07:30:06 | 5546181eb2d4599bb34b395c32c6641c469bf798434e81bff4c93c8d6a522a44 |
| inegi_marco_geo2020\conjunto_de_datos\31mun.prj                                                              |     0     | 2026-12-11T07:30:06 | bd82a94871124338849a550a4d6750444cd97ca4ff80ac52ae5917e304377dc7 |
| inegi_marco_geo2020\conjunto_de_datos\31mun.shp                                                              |     1.037 | 2026-12-11T07:30:06 | 24d72fc1e7735a481572bd907221bd2187129a2a041f11c3134f0f0e6bba01d7 |
| inegi_marco_geo2020\conjunto_de_datos\31mun.shx                                                              |     0.001 | 2026-12-11T07:30:06 | 1039577b9bd57c058f2bc7c026e9ed4fd44dc75ccd6d254f39cc9cdcbc13bf71 |
| inegi_marco_geo2020\conjunto_de_datos\31pe.cpg                                                               |     0     | 2026-12-11T07:30:06 | 7f098dfcf5900e5de7ed0d3d6f280a629e3dd3dd8ac4f475abbe496dc860b806 |
| inegi_marco_geo2020\conjunto_de_datos\31pe.dbf                                                               |     0.005 | 2026-12-11T07:30:06 | e48b37a1cecacd97e512a776ae0dbcd090cc15fa95fdd12f78a855f783167739 |
| inegi_marco_geo2020\conjunto_de_datos\31pe.prj                                                               |     0     | 2026-12-11T07:30:06 | 198631fa0ed03cd26b498b11f4d4a640a524c05b2d2da0ffde71f5280f8826e4 |
| inegi_marco_geo2020\conjunto_de_datos\31pe.shp                                                               |     0.236 | 2026-12-11T07:30:06 | 712e23f7202ba2a2cb3143d7e7d97ab231138e61da7330d4dbf0504f425f8753 |
| inegi_marco_geo2020\conjunto_de_datos\31pe.shx                                                               |     0.002 | 2026-12-11T07:30:06 | bd55ab9053130f95a3bc1f96d652704ab90215630d7481e8fe95e65b62d81061 |
| inegi_marco_geo2020\conjunto_de_datos\31pem.cpg                                                              |     0     | 2026-12-11T07:30:06 | 7f098dfcf5900e5de7ed0d3d6f280a629e3dd3dd8ac4f475abbe496dc860b806 |
| inegi_marco_geo2020\conjunto_de_datos\31pem.dbf                                                              |     0.006 | 2026-12-11T07:30:06 | 22953124d5edbbd5bf3f43452c522681cd36e2a2375cf6e8ad87d827ffeaeb92 |
| inegi_marco_geo2020\conjunto_de_datos\31pem.prj                                                              |     0     | 2026-12-11T07:30:06 | 198631fa0ed03cd26b498b11f4d4a640a524c05b2d2da0ffde71f5280f8826e4 |
| inegi_marco_geo2020\conjunto_de_datos\31pem.shp                                                              |     0.04  | 2026-12-11T07:30:06 | 7f8a834ed4096c5ab201fd52b9b7bdc221696fd520b1224624e54d914eab256c |
| inegi_marco_geo2020\conjunto_de_datos\31pem.shx                                                              |     0.001 | 2026-12-11T07:30:06 | 168b94187da000134f71e783cad0e1cbe4a077c09368f79a2a5e1c03ac709a3f |
| inegi_marco_geo2020\conjunto_de_datos\31sia.cpg                                                              |     0     | 2026-12-11T07:30:06 | 7f098dfcf5900e5de7ed0d3d6f280a629e3dd3dd8ac4f475abbe496dc860b806 |
| inegi_marco_geo2020\conjunto_de_datos\31sia.dbf                                                              |     1.067 | 2026-12-11T07:30:06 | 33702d64d4f83b5939495b62343f07c26844aaada3ca1faf63be5c6cc81082f4 |
| inegi_marco_geo2020\conjunto_de_datos\31sia.prj                                                              |     0     | 2026-12-11T07:30:06 | 198631fa0ed03cd26b498b11f4d4a640a524c05b2d2da0ffde71f5280f8826e4 |
| inegi_marco_geo2020\conjunto_de_datos\31sia.shp                                                              |     1.995 | 2026-12-11T07:30:06 | 35c1f1566cefc466c8ac082522fed1228a1379c28419d536156a95ed6aa251d4 |
| inegi_marco_geo2020\conjunto_de_datos\31sia.shx                                                              |     0.039 | 2026-12-11T07:30:06 | 2978db3507b1e44cd2085469ca9f30916869ecfb7506d51a8c1c1a504123fb2f |
| inegi_marco_geo2020\conjunto_de_datos\31sil.cpg                                                              |     0     | 2026-12-11T07:30:06 | 7f098dfcf5900e5de7ed0d3d6f280a629e3dd3dd8ac4f475abbe496dc860b806 |
| inegi_marco_geo2020\conjunto_de_datos\31sil.dbf                                                              |     0.443 | 2026-12-11T07:30:06 | de485b96430e717342e5ca0728e2ba9ec7d331c18df1e0eeac4a5819406e5a0a |
| inegi_marco_geo2020\conjunto_de_datos\31sil.prj                                                              |     0     | 2026-12-11T07:30:06 | 198631fa0ed03cd26b498b11f4d4a640a524c05b2d2da0ffde71f5280f8826e4 |
| inegi_marco_geo2020\conjunto_de_datos\31sil.shp                                                              |     0.252 | 2026-12-11T07:30:06 | f92a28cd4e9f291cb772a4376193ed60f05316562a8043cb279d77845ad8fbd2 |
| inegi_marco_geo2020\conjunto_de_datos\31sil.shx                                                              |     0.016 | 2026-12-11T07:30:06 | d37909aa23f38591b647b0bee3424b18b0d7f9bf434763de081331e9bbc20a75 |
| inegi_marco_geo2020\conjunto_de_datos\31sip.cpg                                                              |     0     | 2026-12-11T07:30:06 | 7f098dfcf5900e5de7ed0d3d6f280a629e3dd3dd8ac4f475abbe496dc860b806 |
| inegi_marco_geo2020\conjunto_de_datos\31sip.dbf                                                              |     3.142 | 2026-12-11T07:30:06 | 18caad0957d561c3f2cdc9eaae588f6ab86c36acbc6beb404b773ecc5fed85b7 |
| inegi_marco_geo2020\conjunto_de_datos\31sip.prj                                                              |     0     | 2026-12-11T07:30:06 | 198631fa0ed03cd26b498b11f4d4a640a524c05b2d2da0ffde71f5280f8826e4 |
| inegi_marco_geo2020\conjunto_de_datos\31sip.shp                                                              |     0.321 | 2026-12-11T07:30:06 | 9a2d413f347bad75b324d9394acf3731fa2a5e05161883059de792f80125fba7 |
| inegi_marco_geo2020\conjunto_de_datos\31sip.shx                                                              |     0.092 | 2026-12-11T07:30:06 | dcca56206f353dafc5604832bb2441325bcfd77d1d0e4938ee12ad37c92c69bb |
| inegi_marco_geo2020\conjunto_de_datos\31ti.cpg                                                               |     0     | 2026-12-11T07:30:06 | 7f098dfcf5900e5de7ed0d3d6f280a629e3dd3dd8ac4f475abbe496dc860b806 |
| inegi_marco_geo2020\conjunto_de_datos\31ti.dbf                                                               |     0.007 | 2026-12-11T07:30:06 | 9e4977306a2625d4d3ace26caf254c817e47f3a99292463cb117b95407be44fe |
| inegi_marco_geo2020\conjunto_de_datos\31ti.prj                                                               |     0     | 2026-12-11T07:30:06 | bd82a94871124338849a550a4d6750444cd97ca4ff80ac52ae5917e304377dc7 |
| inegi_marco_geo2020\conjunto_de_datos\31ti.shp                                                               |     0.048 | 2026-12-11T07:30:06 | aa07fead4b2b68733a1227d29721ea667f691ce0e424345aa776f820be9d4cf5 |
| inegi_marco_geo2020\conjunto_de_datos\31ti.shx                                                               |     0.001 | 2026-12-11T07:30:06 | f0d68dae29b26ec05bf9815eb10fad1f3b6a73034aa43dcb354e8356d801b844 |
| inegi_marco_geo2020\metadatos\generico_mg_cpyv_2020.txt                                                      |     0.002 | 2026-12-11T07:30:06 | 353f2bda0d6876a92b108964192626a7ecb837824e5c10fd4495c4b50bd550ca |
| inegi_marco_geo2020\metadatos\mg_cpyv2020_31.txt                                                             |     0.054 | 2026-12-11T07:30:06 | abc8a82268820630add0e05fb44ac9a09e8ddfbe2fe70e3024a09e285fbc4ff2 |
| inegi_marco_geo2020\metadatos\mg_cpyv2020_31.xml                                                             |     0.053 | 2026-12-11T07:30:06 | 399b6a12aebbe80e2a0989c66e5f14127fa95fdf7dced0e657acddbe66939101 |

## 2. Censo 2020 — AGEB urbana
```json
{
  "found": true,
  "file": "inegi_censo2020\\ageb_mza_urbana_31_cpv2020\\conjunto_de_datos\\conjunto_de_datos_ageb_urbana_31_cpv2020.csv",
  "encoding": "utf-8",
  "n_rows_file": 40140,
  "n_columns": 232,
  "rows_by_level_municipality": {
    "manzana": 16540,
    "ageb": 526,
    "localidad": 6,
    "municipio": 1
  },
  "n_ageb_rows_scope": 483,
  "n_manzana_rows_scope": 15735,
  "missing_required_columns": [],
  "duplicated_cvegeo_ageb": 0,
  "pop_scope_total": 921771.0,
  "n_ageb_pop_zero": 5,
  "n_ageb_total_neq_sum_manzanas": 0
}
```

### Supresión por confidencialidad en variables KPI
| column     |   n_asterisk |   n_ND |   n_blank |   pct_suppressed |
|:-----------|-------------:|-------:|----------:|-----------------:|
| POBTOT     |            0 |      0 |         0 |             0    |
| POBFEM     |            3 |      0 |         0 |             0.62 |
| POBMAS     |            3 |      0 |         0 |             0.62 |
| P_12YMAS   |            3 |      0 |         0 |             0.62 |
| PEA        |            3 |      0 |         0 |             0.62 |
| PE_INAC    |            4 |      0 |         0 |             0.83 |
| POCUPADA   |            3 |      0 |         0 |             0.62 |
| PDESOCUP   |           47 |      0 |         0 |             9.73 |
| POB0_14    |            6 |      0 |         0 |             1.24 |
| POB15_64   |            3 |      0 |         0 |             0.62 |
| POB65_MAS  |            8 |      0 |         0 |             1.66 |
| P_0A2      |            9 |      0 |         0 |             1.86 |
| P_3A5      |            9 |      0 |         0 |             1.86 |
| P_6A11     |            3 |      0 |         0 |             0.62 |
| P_12A14    |            9 |      0 |         0 |             1.86 |
| P_15A17    |           10 |      0 |         0 |             2.07 |
| P_18A24    |            8 |      0 |         0 |             1.66 |
| P_60YMAS   |           10 |      0 |         0 |             2.07 |
| VIVTOT     |            0 |      0 |         0 |             0    |
| TVIVHAB    |            3 |      0 |         0 |             0.62 |
| VIVPAR_HAB |            6 |      0 |         0 |             1.24 |
| PROM_OCUP  |            3 |      0 |         0 |             0.62 |
| GRAPROES   |            3 |      0 |         0 |             0.62 |

## 3. Polígonos AGEB — CRS y validez geométrica
```json
{
  "found": true,
  "file": "inegi_marco_geo2020\\conjunto_de_datos\\31a.shp",
  "crs_present": true,
  "crs_name": "MEXICO_ITRF_2008_LCC",
  "crs_epsg_detected": 6372,
  "is_projected": true,
  "equals_working_crs": false,
  "prj_wkt_head": "PROJCRS[\"MEXICO_ITRF_2008_LCC\",BASEGEOGCRS[\"ITRF2008\",DATUM[\"International Terrestrial Reference Frame 2008\",ELLIPSOID[\"GRS 1980\",6378137,298.257222101,LENGTHUN",
  "shift_to_working_crs_m": 0.0,
  "crs_equivalent_to_working": true,
  "missing_required_columns": [],
  "n_polygons_state": 1532,
  "n_cvegeo_bad_length_state": 0,
  "n_polygons_scope": 483,
  "duplicated_cvegeo": 0,
  "geom_types": {
    "Polygon": 483
  },
  "n_empty": 0,
  "n_invalid": 0,
  "invalid_reasons": {},
  "area_km2_total": 237.288,
  "area_km2_min": 0.01236,
  "area_km2_median": 0.4103,
  "area_km2_max": 6.615,
  "area_diff_lcc_vs_utm_pct_mean": -0.994,
  "n_overlap_pairs_gt_1m2": 0,
  "overlap_area_m2": 0.0,
  "n_islands": 1,
  "islands": [
    "3105000017039"
  ]
}
```

## 4. Cobertura de llaves Censo ↔ Polígonos (CVEGEO)
| Concepto | n |
|---|---|
| AGEB en censo (alcance) | 483 |
| AGEB en polígonos (alcance) | 483 |
| En ambos | 483 |
| Solo censo | 0 |
| Solo polígonos | 0 |


## 5. DENUE
```json
{
  "found": true,
  "file": "inegi_denue\\conjunto_de_datos\\denue_inegi_31_.csv",
  "encoding": "latin-1",
  "n_rows_file": 146448,
  "n_rows_municipality": 56948,
  "missing_expected_columns": [],
  "duplicated_id": 0,
  "duplicated_full_row": 0,
  "n_retail": 19452,
  "n_service": 29446,
  "size_categories": {
    "0 a 5 personas": 45609,
    "6 a 10 personas": 5370,
    "11 a 30 personas": 4177,
    "31 a 50 personas": 774,
    "51 a 100 personas": 521,
    "101 a 250 personas": 334,
    "251 y más personas": 163
  },
  "top_sectors": [
    {
      "sector_scian": "46",
      "n": 19452
    },
    {
      "sector_scian": "81",
      "n": 9479
    },
    {
      "sector_scian": "72",
      "n": 8261
    },
    {
      "sector_scian": "62",
      "n": 4213
    },
    {
      "sector_scian": "43",
      "n": 2073
    },
    {
      "sector_scian": "31",
      "n": 2024
    },
    {
      "sector_scian": "61",
      "n": 1896
    },
    {
      "sector_scian": "54",
      "n": 1754
    },
    {
      "sector_scian": "53",
      "n": 1245
    },
    {
      "sector_scian": "33",
      "n": 1238
    }
  ],
  "coordinates": {
    "n_records": 56948,
    "n_missing_coord": 0,
    "n_zero_coord": 0,
    "n_inside_bbox": 56948,
    "n_swapped_latlon": 0,
    "n_lon_missing_sign": 0,
    "n_outside_bbox_other": 0
  },
  "spatial_join": {
    "dataset": "denue",
    "n_points_in_bbox": 56948,
    "n_assigned": 54958,
    "pct_assigned": 96.51,
    "n_boundary_ties": 0,
    "n_unassigned": 1990,
    "n_unassigned_within_25m": 77,
    "n_polygons_with_points": 472,
    "n_polygons_total": 483,
    "pct_agree_with_declared_ageb": 99.91
  }
}
```

## 6. Delitos georreferenciados
```json
{
  "found": false,
  "glob": "seguridad/**/*.csv"
}
```

## 7. Integración punto-en-polígono
| dataset   |   n_points_in_bbox |   n_assigned |   pct_assigned |   n_boundary_ties |   n_unassigned |   n_unassigned_within_25m |   n_polygons_with_points |   n_polygons_total |   pct_agree_with_declared_ageb |
|:----------|-------------------:|-------------:|---------------:|------------------:|---------------:|--------------------------:|-------------------------:|-------------------:|-------------------------------:|
| denue     |              56948 |        54958 |          96.51 |                 0 |           1990 |                        77 |                      472 |                483 |                          99.91 |

## 8. Variables fuente requeridas por KPI (preliminar)
| KPI                                 | Fuentes              | Variables fuente                                | Estado                                  |
|:------------------------------------|:---------------------|:------------------------------------------------|:----------------------------------------|
| Total Population                    | census               | POBTOT                                          | OK                                      |
| Population Density                  | census+ageb_polygons | POBTOT, geometry (área km²)                     | OK                                      |
| Economically Active Population Rate | census               | PEA, P_12YMAS                                   | OK                                      |
| Population by Age Group             | census               | POB0_14, POB15_64, POB65_MAS, P_18A24, P_60YMAS | OK                                      |
| Total Businesses                    | denue                | id, latitud, longitud                           | OK                                      |
| Business Density                    | denue+ageb_polygons  | id, geometry (área km²)                         | OK                                      |
| Businesses per 1,000 Residents      | denue+census         | id, POBTOT                                      | OK                                      |
| Retail Density                      | denue                | codigo_act (sector 46)                          | OK                                      |
| Service Density                     | denue                | codigo_act (sectores 51–81)                     | OK                                      |
| Dominant Economic Activity          | denue                | codigo_act, nombre_act                          | OK                                      |
| Total Crime Incidents               | crime                | lat, lon                                        | Fuera de alcance (sin datos de delitos) |
| Crime Rate                          | crime+census         | lat, lon, POBTOT                                | Fuera de alcance (sin datos de delitos) |
| Incidents by Type and Time          | crime                | crime_type, date, time (opcional)               | Fuera de alcance (sin datos de delitos) |
| Crime relative to Business Activity | crime+denue          | lat, lon, id (DENUE)                            | Fuera de alcance (sin datos de delitos) |

## 9. Figuras
![phase1_point_in_polygon_test](../outputs/maps/phase1_point_in_polygon_test.png)
