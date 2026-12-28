# ⚡🐼 Ajedrez de Dioses & Panda — Iker vs Papá (R36 Ultra 720×720)

Juego completo de ajedrez 100% FIDE para **1 o 2 consolas R36 Ultra (ArkOS, 720×720, 60 FPS)** conectadas por Wi-Fi LAN, con **3 Ejércitos visibles para ambos jugadores** (**Dioses**, **Alienígenas** y **Pandas**) y **Poderes Divinos únicos** para las piezas de los Dioses.

## Qué incluye
- **4 Ejércitos con apariencia única y misma silueta clásica de ajedrez (ambos jugadores ven exactamente las mismas piezas):**
  - **⚡ DIOSES (Blancas por defecto — Dioses Originales del Olimpo):** Blanco celestial luminoso con aura poderosa pulsante: *Hermes (Peón)*, *Poseidón (Torre)*, *Ares (Caballo)*, *Apolo (Alfil)*, *Atenea (Reina)* y *Zeus (Rey)*.
  - **♟️ ORIGINALES (Negras por defecto):** Piezas clásicas tradicionales de ajedrez.
  - **👽 ALIENÍGENAS:** Invasores cósmicos de plasma neón.
  - **🐼 PANDAS:** Clanes del Bosque de Bambú.
- **6 Poderes Originales de los Dioses — cada uno diferente (`R2` en R36 Ultra / `V` o `K` en teclado):**
  - Todas las piezas se mueven y comen **exactamente igual que en el ajedrez clásico FIDE**.
  - Por defecto **solo las Blancas (Dioses)** tienen poder divino (`SOLO BLANCAS`), y también puedes elegir `AMBOS EQUIPOS` o `CLÁSICO (SIN PODERES)`.
  - **Peón — Hermes:** *Velocidad de Hermes* — impulso divino para avanzar **2 casillas** este turno desde cualquier fila.
  - **Torre — Poseidón:** *Maremoto de Poseidón* — ola marina que **empuja 1 casilla atrás** al enemigo más cercano en su fila o columna.
  - **Caballo — Ares:** *Armadura de Ares* — escudo de fuego de guerra **invencible contra capturas** durante 1 turno.
  - **Alfil — Apolo:** *Flecha de Apolo* — disparo solar diagonal que **derriba a distancia a un Peón rival** (o Profecía Solar si no hay blanco).
  - **Reina — Atenea:** *Sabiduría de Atenea* — **revive 1 aliado caído** (Caballo/Alfil/Torre/Peón) o hace un intercambio táctico con un aliado.
  - **Rey — Zeus:** *Rayo de Zeus* — **paraliza 1 turno a la pieza rival más fuerte** del tablero y recarga los poderes de tus Dioses.
- **2 Consolas R36 Ultra por Wi-Fi LAN:** autodescubrimiento automático + IP manual (`Y`), sincronización confiable con `ACK` + reintento de jugadas, ejércitos, poderes, rayos, emotes y revancha.
- **4 Temas de tablero (`L2`):** *Olimpo Celestial*, *Bosque de Bambú*, *Templo de Madera* y *Galaxia Alien*.

## Cómo instalar o actualizar en tus 2 R36 Ultra por SSH (1 comando)
En la R36 Ultra blanca (`.41`) y en la segunda consola (`.24` o su IP):

```bash
ssh ark@192.168.0.41 "curl -sSL https://raw.githubusercontent.com/agustsirk/ajedrez-panda/main/instalar_r36ultra.sh | bash"
```

*(Si ya estás dentro de la R36 Ultra por SSH, ejecuta solo:)*
```bash
curl -sSL https://raw.githubusercontent.com/agustsirk/ajedrez-panda/main/instalar_r36ultra.sh | bash
```

## Controles (R36 Ultra / Teclado)
| Acción | R36 Ultra | Teclado / Mouse |
| :--- | :--- | :--- |
| Mover cursor en tablero / menús | `D-Pad` / `Stick Izq` | `Flechas` / `WASD` |
| Seleccionar pieza / Mover / Confirmar | `A` | `Enter` / `Espacio` / `Clic Izq` |
| Deseleccionar / Volver | `B` | `Esc` / `Backspace` / `Clic Der` |
| **Activar Poder del Dios seleccionado** | **`R2`** | **`V` / `K`** |
| Saltar a pieza anterior / siguiente | `L1` / `R1` | `Q` / `E` |
| Pista del Oráculo / Maestro | `X` | `H` |
| Emotes (Wi-Fi) / Deshacer (Local) | `Y` | `T` / `U` |
| Cambiar tema del tablero | `L2` | `C` |
| Girar tablero (en 1 consola) | `Select` | `F` / `Tab` |
| Menú de Pausa (letras, sonido, tablas) | `Start` | `P` |
| Salir limpiamente a ArkOS | `Select + Start` | Cerrar ventana |
