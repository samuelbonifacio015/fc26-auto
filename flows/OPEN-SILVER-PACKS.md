# OPEN SILVER PACKS

> **Skill trigger:** Mencionar `@OPEN-SILVER-PACKS` inicia este flujo en Chrome con la sesion autenticada de EA FC.

## Objetivo

Abrir sobres Silver desde **Store -> Packs** y vender todos los items obtenidos con **Quick Sell**, incluyendo duplicados.

---

## Flujo validado en Chrome

### 1. Preparar navegador

- Usar `@chrome`, no el Chromium temporal de Playwright, para aprovechar la sesion autenticada real.
- Reclamar o abrir la pestana de `https://www.ea.com/ea-sports-fc/ultimate-team/web-app/`.
- Esperar hasta que la Web App muestre **Home**, monedas y el panel lateral de Ultimate Team.
- Si aparece **Unassigned Items [N] Items Remaining**, entrar ahi antes de volver a Packs.

### 2. Abrir un Silver Pack

- Ir a **Store -> Packs -> My Packs**.
- Buscar sobres cuyo titulo contenga `Silver`, por ejemplo:
  - `Silver Pack`
  - `SILVER PLAYERS PREMIUM`
- En la tarjeta del sobre, hacer click en **Open**.
- Si el primer click solo abre el detalle del sobre y sigue apareciendo otro boton **Open**, hacer click otra vez en ese boton central.
- Esperar a que aparezca la pantalla **Unassigned** con las secciones **Items** y, si aplica, **Duplicates**.

### 3. Vender los items principales

- En **Unassigned -> Items**, localizar el boton central:
  - `Quick Sell [N] Items`
- Hacer click sobre el boton de monedas del centro, no sobre el texto lateral del panel derecho.
- Cuando aparezca el modal **Quick Sell All**, confirmar con **Ok**.
- Verificar que desaparezca la seccion **Items** y que solo queden duplicados si los hay.

### 4. Vender duplicados

- Si aparece la seccion **Duplicates**, localizar el boton central:
  - `Quick Sell [N] Duplicate`
- Hacer click sobre el boton de monedas del centro.
- Cuando aparezca el modal **Quick Sell**, confirmar con **Ok**.
- Esperar a que la pantalla muestre:
  - `You have no unassigned items.`

### 5. Repetir

- Volver a **Store -> Packs -> My Packs**.
- Abrir el siguiente sobre `Silver`.
- Repetir hasta que no queden sobres Silver visibles.

---

## Detalles importantes de automatizacion

| Situacion | Accion correcta |
|-----------|-----------------|
| La pestana EA no aparece en `@chrome` | Abrir una pestana nueva de EA FC en Chrome y confirmar que cargue autenticada |
| Click en `Unassigned Items` por texto no entra | Usar click por coordenadas sobre el tile ancho de Unassigned |
| Primer `Open` no abre el pack | Hacer segundo click en el `Open` del detalle del sobre |
| `Quick Sell 11 Items` no confirma con tecla `1` | Hacer click en el boton central y luego confirmar el modal con `Ok` |
| Quedan duplicados | Vender `Quick Sell [N] Duplicate` despues de vender Items |
| Exito final | Texto visible: `You have no unassigned items.` |

---

## Reglas criticas

| Regla | Valor |
|-------|-------|
| Navegador preferido | `@chrome` con sesion autenticada |
| Sobres objetivo | Titulos que contengan `Silver` |
| Accion sobre items | Quick Sell de todo |
| Confirmacion de modal | Click en `Ok` |
| Duplicados | Quick Sell tambien |
| Verificacion final | `You have no unassigned items.` |
| Si un click no cambia pantalla | Tomar screenshot y ajustar por coordenadas visibles |

---

## Script local

El script existe como ayuda, pero el camino mas fiable observado fue controlando Chrome directamente:

```powershell
py scripts\open_silver_packs.py
```

Si el script cae en Chromium temporal o no encuentra `Quick Sell`, repetir el flujo con `@chrome` usando los pasos anteriores.
