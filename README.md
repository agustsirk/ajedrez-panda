# ⚡🐼 Ajedrez de Dioses & Panda — Iker vs Papá (R36 Ultra 720×720)

Juego completo de ajedrez 100% FIDE para **1 o 2 consolas R36 Ultra (ArkOS, 720×720, 60 FPS)** conectadas por Wi-Fi LAN, con **3 Ejércitos visibles para ambos jugadores** (**Dioses**, **Alienígenas** y **Pandas**) y **Poderes Divinos únicos** para las piezas de los Dioses.

## Qué incluye
- **4 Ejércitos exclusivos (no se pueden repetir: si uno elige Alienígenas, el otro solo puede elegir Dioses, Pandas u Originales; ambos jugadores siempre ven exactamente las mismas piezas):**
  - **⚡ DIOSES (2 cargas por tipo de pieza):** *Hermes (Peón)*, *Poseidón (Torre)*, *Ares (Caballo)*, *Apolo (Alfil)*, *Atenea (Reina)* y *Zeus (Rey)*.
  - **👽 ALIENÍGENAS (Poderes Cósmicos 100% distintos a los Dioses):** *Soldado Alien, Torreta OVNI, Jinete Cósmico, Psíquico Alien, Emperatriz Alien y Supremo Alien*.
  - **🐼 PANDAS y ♟️ ORIGINALES:** Ajedrez puro sin poderes.
- **12 Poderes Únicos (6 de Dioses + 6 de Alienígenas — botón `R2` en R36 Ultra / `V` o `K` en teclado):**
  - **⚡ DIOSES (2 usos por tipo):**
    - **Peón (Hermes):** *Velocidad de Hermes* — avanza **2 casillas** adelante desde cualquier fila este turno.
    - **Torre (Poseidón):** *Maremoto de Poseidón* — **empuja 1 casilla atrás** al enemigo más cercano en su fila/columna.
    - **Caballo (Ares):** *Armadura de Ares* — escudo de fuego **invencible contra capturas** 1 turno.
    - **Alfil (Apolo):** *Flecha de Apolo* — rayo solar diagonal que **derriba a distancia a un Peón rival** (o Profecía Solar).
    - **Reina (Atenea):** *Sabiduría de Atenea* — **revive 1 aliado caído** en tu base (o intercambio táctico).
    - **Rey (Zeus):** *Rayo de Zeus* — **paraliza 1 turno a la pieza rival más fuerte** y recarga a los Dioses.
  - **👽 ALIENÍGENAS (1 uso por tipo, 2 en Peones — totalmente distintos):**
    - **Peón (Soldado Alien):** *Deslizamiento OVNI* — puede moverse **1 casilla de costado** (izq/der) este turno.
    - **Torre (Torreta OVNI):** *Rayo Tractor OVNI* — **atrae 1 casilla hacia el OVNI** al enemigo más cercano en línea.
    - **Caballo (Jinete Cósmico):** *Salto Hiperespacial* — habilita un **salto recto de 2 casillas** este turno.
    - **Alfil (Psíquico Alien):** *Teletransporte Cuántico* — **intercambia lugar** al instante con tu Peón más avanzado.
    - **Reina (Emperatriz Alien):** *Pulso EMP y Clon* — **drena 1 carga de poder rival** y clona un Peón Alien junto a ella.
    - **Rey (Supremo Alien):** *Escape Nave Nodriza* — teletransporta al Supremo Alien a una **casilla segura a distancia 2**.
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
