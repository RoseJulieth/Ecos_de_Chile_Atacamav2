# Resumen del proyecto y pendientes

Documento para retomar el trabajo si se pierde el chat. Última actualización: diciembre 2026.
Rama de trabajo: `claude/zealous-mendel-vf7dja`.

---

## 1. Qué es el proyecto

**Ecos de Chile: Atacama** — juego educativo 3D (Three.js r160, sin internet) sobre la historia y naturaleza de la
Región de Atacama. Escenas: Copiapó (pueblo central) y cinco más (Diaguita, Batallón Atacama, Chañarcillo,
Desierto Florido, Bahía Inglesa). Todo se genera por código (low-poly, sombreado toon con contorno).
Detalles de uso y estructura: ver `README.md`.

Para jugarlo en local: `node server.js` → http://localhost:8000.

---

## 2. Dos "mundos" en el repositorio

### A) El juego (carpeta `js/`, `index.html`)
Ya funciona: escenas con portales, NPC con misiones, inventario, minimapa, día/noche, clima, fauna
(gatos, perros, diucas, zorros culpeo, abejas, gaviotas), sonido. **No usa modelos 3D externos todavía.**

### B) Scripts de Blender (raíz del repo) — arte NPR "acuarela / cuento"
Se pegan en la pestaña **Scripting** de Blender (probado con Blender 5.2.2) y se ejecutan. Solo generan modelos
dentro de Blender; **todavía no están conectados al juego.**

| Archivo | Qué hace |
|---|---|
| `npr_maggi_style.py` | Aplica a los objetos seleccionados el material acuarela (Shader to RGB + Color Ramp + grano de papel), contorno sepia (Solidify invertido) y compositor (Kuwahara + Blur). Requiere Eevee. |
| `generador_flores_desierto.py` | Una flor procedural `Flor_Desierto` con material y contorno. |
| `biblioteca_desierto_florido.py` | **32 especies**: 12 flores, 6 de entorno, 14 de fauna (lista abajo). Se configura con `GENERAR`, `SEED`, `SEPARACION`, `POR_FILA`. |
| `generador_personaje_explorador.py` | Explorador/exploradora fieles al modelo low-poly del juego (`js/Characters.js`). |
| `generador_personaje_cuento.py` | Explorador/exploradora estilo cuento, **con esqueleto, 5 animaciones** (Reposo, Caminar, Correr, Saludar, Saltar) y exportación `.glb` (`EXPORTAR_GLB`). Elegibles con `CREAR=("hombre","mujer")`. |

**Especies de la biblioteca**
- Flora: pata de guanaco, garra de león, cuernecillo, malvilla, suspiro, huille, añañuca (amarilla, roja, rosada), lirio de campo, pajarito, churco.
- Entorno: copao, cactus globular, arbusto gris, rocas, suelo, pasto seco.
- Fauna: oruga, vaquita, mariquita, hormiga, abeja caupolicana, polilla colibrí, cururo, guanaco, mariposa de la tarde colorada (*Vanessa carye*), langosta saltamontes (*Elasmoderus*), tenebrio (*Psectrascelis*), iguana chilena macho y hembra (*Callopistes*), zorro chilla.

**Notas técnicas importantes**
- El material NPR (Shader to RGB) **solo funciona en Eevee** y no se exporta a glTF: en el juego hay que recrear el toon/contorno.
- Blender mira hacia -Y; glTF hacia +Z (el exportador lo convierte).
- Los `.glb` de los personajes salen con sus animaciones como clips (NLA).

---

## 3. Decisiones de estilo tomadas (en orden)

1. Se probó estilo **acuarela / cuento de hadas** (inspirado en Maggi / *Tree of Savior*; solo inspiración, no copiar assets).
2. Se exploraron otras ideas: bordado/tela (arpilleras chilenas como referencia cultural), **papercut en capas** (maqueta hecha en Python), animé más humano / realista (referencias Capitán Harlock, GTA VI).
3. **Decisión actual:** estilo **suave y estilizado**. Los modelos de ahora son **provisionales**; el diseño final lo creará la dueña del proyecto en algún motor/herramienta (Blender, VRoid Studio, etc.).
4. Se mantiene **3D** (no 2D).
5. Dos personajes elegibles: **explorador** (hombre) y **exploradora** (mujer), opcional.

---

## 4. Cómo retomar (recomendado)

1. Abrir el repo en la rama indicada y leer este archivo.
2. Siguiente paso acordado: **sistema de modelos intercambiables en el juego**:
   - Añadir `GLTFLoader` (en `vendor/three/`) y `AnimationMixer`.
   - Un archivo de configuración "personaje → modelo `.glb`" para cambiar el diseño sin tocar código.
   - Pantalla/menú para elegir explorador o exploradora.
   - Mantener el personaje procedural actual como respaldo si no hay `.glb`.
3. Probar con los `.glb` de `generador_personaje_cuento.py` y luego con los diseños propios.

---

## 5. Pendientes y faltantes que detecto

**Integración**
- [ ] Cargar `.glb` y animaciones en el juego (no existe todavía).
- [ ] Selector de personaje y guardado de la elección.
- [ ] Recrear en Three.js el aspecto toon/acuarela (textura de papel, contorno) para que modelos de Blender y juego coincidan.
- [ ] Colocar flora y fauna de la biblioteca en las escenas (hoy el juego usa sus propios objetos procedurales).

**Contenido**
- [ ] Fauna aún sin modelar: picaflor, lagarto, aves de campo, degú.
- [ ] Revisar la lista de flora del desierto florido con una fuente confiable (las 3 páginas enviadas no pudieron leerse por restricción de red; las especies se hicieron con tu lista y mi conocimiento).
- [ ] Modelar NPC (hoy son procedurales sin diseño propio).
- [ ] Mejorar detalles pendientes: pelo del hombre se ve como casco; iguana macho aún algo pixelada.

**Rendimiento**
- [ ] Los personajes de Blender tienen ~6000 triángulos cada uno; el juego usa ~1200. Reducir o aceptar.
- [ ] Probar en celulares/PC modestos antes de añadir más modelos.

**Calidad y legal**
- [ ] Controles táctiles / móvil (hoy es teclado y mouse).
- [ ] Revisar licencias de herramientas externas (VRoid Studio, Mixamo, MakeHuman) y de música/videos usados.
- [ ] Créditos del juego (autoría, referencias, fuentes).
- [ ] Pruebas automáticas (no hay).

**Organización**
- [ ] Un módulo común de estilo para los scripts de Blender (hoy cada uno repite parte del código).
- [ ] Carpeta `blender/` para ordenar los scripts (hoy están en la raíz).

---

## 6. Para pedir ayuda a Claude

Frases útiles al abrir un chat nuevo:
- "Lee `docs/RESUMEN_Y_PENDIENTES.md` y continúa con el sistema de modelos intercambiables."
- "Quiero cargar un `.glb` de mi diseño como explorador."
- "Genera más especies con `biblioteca_desierto_florido.py` (dime cuál faltaba)."
