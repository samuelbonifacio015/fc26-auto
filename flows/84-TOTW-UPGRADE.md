# 84+ TOTW UPGRADE

> **Skill trigger:** Mencionar `@84-TOTW-UPGRADE` inicia este flujo automáticamente con Playwright.

## Objetivo

Completar el SBC "84+ TOTW Upgrade" con coste mínimo: rating del squad exactamente **84**, no más.

---

## Requisitos del squad

![Requirements](../assets/84-TOTW-UPGRADE/REQUIREMENTS.png)

| Requisito | Valor |
|-----------|-------|
| Jugadores en el squad | 11 |
| Team Rating mínimo | 84 |
| Chemistry | 0/33 (sin requisito) |

---

## Inventario de referencia

![Inventario](../assets/84-TOTW-UPGRADE/INVENTORY.png)

---

## Flujo

### 1. Navegar al SBC

- Ir a **SBC → Favourites → 84+ TOTW Upgrade**

### 2. Smart Builder

- Click en **"Smart Builder"**
- Esperar a que complete el squad automáticamente

### 3. Verificar rating — CRÍTICO

- Mirar el valor de **Rating** en la barra superior
- Valor aceptable: **84** (estrella llena sin decimales)
- Valor **NO aceptable**: 84.09, 84.1, 84.5 o cualquier decimal
  - Un rating más alto = Smart Builder usó cartas mejores de lo necesario = desperdicio
- Si rating > 84: usar **"Exchange Players"** para bajar la media
  - Intercambiar los jugadores de mayor rating por alternativas de 84 exacto
  - Objetivo: bajar el promedio hasta que muestre exactamente **84**

### 4. Confirmar SBC

- Rating verificado en 84 → pulsar **`S`** → SBC enviado

---

## Reglas críticas

| Regla | Valor |
|-------|-------|
| Squad size | 11 jugadores |
| Rating objetivo | Exactamente **84** |
| Rating prohibido | 84.09 o superior |
| Método de llenado | Smart Builder → ajuste manual si excede 84 |
| Cartas a preservar | Las de mayor media (no desperdiciar 87+ en este SBC) |
