# 🐼 Ajedrez Panda — Iker vs Papá (R36 Ultra 720×720)

Juego completo de ajedrez con **tema de Panda y Bosque de Bambú**, diseñado a medida para **1 o 2 consolas R36 Ultra (ArkOS, 720×720, 60 FPS)** conectadas por Wi-Fi LAN, sin archivos externos (todo el arte Panda 2× supersampled y la música de bambú se generan en Pygame CPU).

## Características principales
- **2 Consolas R36 Ultra por Wi-Fi LAN (Iker vs Papá):**
  - Autodescubrimiento automático por Wi-Fi (`Broadcast + PROBE`, sin escribir IPs) y modo opcional de **IP manual con D-Pad** por si algún router bloquea broadcast.
  - Cada consola ve automáticamente sus propias piezas abajo.
  - Sincronización confiable con secuencia + `ACK` + reintento automático (cero jugadas perdidas).
  - Cursor sutil del rival en vivo, **Emotes Panda** (`Y`: *¡Buena jugada!*, *¡Uy, cuidado!*, *¡Poder Bambú!*, etc.), propuesta de tablas, revancha sincronizada con intercambio de colores y reloj opcional (`Sin reloj`, `10`, `15` o `30 min`).
- **Dos ejércitos Panda con siluetas clásicas súper claras:**
  - **Blancas — Pandas Gigantes (Bambú y Jade)**
  - **Negras — Pandas Sombra (Rubí y Oro)**
  - Peón Cachorro, Torre Pagoda, Caballo Guerrero, Alfil Monje, Reina Emperatriz y Gran Rey Panda.
- **Reglas 100% oficiales FIDE:** enroque corto y largo, captura al paso (*en passant*), coronación interactiva de peón, jaque, jaque mate, rey ahogado, tablas por material insuficiente, triple repetición y regla de 50 jugadas.
- **Pista del Maestro Panda (`X`):** muestra una flecha con la mejor jugada (ideal para que Iker aprenda tácticas; se puede activar o desactivar en la sala Wi-Fi).
- **1 Jugador vs Panda IA (3 niveles):** *Cachorro (Fácil — ideal para Iker)*, *Maestro Bambú (Medio)* y *Gran Maestro (Difícil)*.
- **1 Consola — Pasar y Jugar:** Iker vs Papá en la misma R36 Ultra.
- **3 Temas de tablero en vivo (`L2`):** *Bosque de Bambú*, *Templo de Madera* y *Noche de Faroles*, además de marcador familiar guardado en `save_data.json`.

## Cómo instalar en tus 2 R36 Ultra (ArkOS)

### Opción rápida por SSH (1 comando)
Conéctate por SSH a cada consola R36 Ultra (ej. la blanca en `.41`, usuario/clave por defecto en ArkOS: `ark` / `ark`) y ejecuta:

```bash
curl -sSL https://raw.githubusercontent.com/agustsirk/ajedrez-panda/main/instalar_r36ultra.sh | bash
```

El instalador detecta automáticamente `/roms2/ports` o `/roms/ports`, descarga el juego desde GitHub, copia `Ajedrez_Panda.sh` y asigna permisos de ejecución.

### Opción manual por microSD
1. Copia la carpeta `ajedrez_panda/` dentro de `/roms/ports/` (o `/roms2/ports/` si usas segunda microSD) en **ambas consolas**.
2. Copia el archivo `Ajedrez_Panda.sh` junto a la carpeta en `/roms/ports/` y asegúrate de que tenga permiso de ejecución (`chmod +x Ajedrez_Panda.sh`).
3. En EmulationStation entra a **Ports → Ajedrez Panda**.

## Cómo jugar con 2 R36 Ultra conectadas (Iker y Papá)
1. Conecta ambas R36 Ultra a la **misma red Wi-Fi** (o al hotspot de un celular).
2. En la consola de Papá (o Iker) entra a **2 R36 ULTRA WIFI — CREAR SALA**.
   - Elige quién es Host (`PAPÁ` o `IKER`), quién lleva Blancas, el reloj y si activan las Pistas (`X`).
3. En la segunda R36 Ultra entra a **2 R36 ULTRA WIFI — UNIRSE A SALA**.
   - Se conectará sola en 1–2 segundos. *(Si el router bloquea descubrimiento automático, pulsa `Y` y escribe la IP que aparece en la primera consola).*
4. Cuando aparezca **¡OTRA R36 ULTRA CONECTADA!**, pulsa `A` en **¡INICIAR PARTIDA!** y ¡a jugar!

## Controles (R36 Ultra / Teclado)
| Acción | R36 Ultra | Teclado / Mouse |
| :--- | :--- | :--- |
| Mover cursor en tablero / menús | `D-Pad` / `Stick Izq` | `Flechas` / `WASD` |
| Seleccionar pieza / Mover / Confirmar | `A` | `Enter` / `Espacio` / `Clic Izq` |
| Deseleccionar / Volver | `B` | `Esc` / `Backspace` / `Clic Der` |
| Saltar a pieza anterior / siguiente | `L1` / `R1` | `Q` / `E` |
| Pista del Maestro Panda | `X` | `H` |
| Emotes Panda (Wi-Fi) / Deshacer (Local) | `Y` | `T` / `U` |
| Cambiar tema del tablero | `L2` | `C` |
| Mostrar/ocultar letras (`P/T/C/A/D/R`) | `R2` | `L` |
| Girar tablero (en 1 consola) | `Select` | `F` / `Tab` |
| Menú de Pausa | `Start` | `P` |
| Salir limpiamente a ArkOS | `Select + Start` | Cerrar ventana |
