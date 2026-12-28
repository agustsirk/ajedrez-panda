# ⚡🐼 Ajedrez de Dioses & Panda — Iker vs Papá (R36 Ultra 720×720)

Juego completo de ajedrez 100% FIDE para **1 o 2 consolas R36 Ultra (ArkOS, 720×720, 60 FPS)** conectadas por Wi-Fi LAN, con **3 Ejércitos visibles para ambos jugadores** (**Dioses**, **Alienígenas** y **Pandas**) y **Poderes Divinos únicos** para las piezas de los Dioses.

## Qué incluye
- **3 Ejércitos con apariencia única y misma silueta clásica de ajedrez (ambos jugadores ven exactamente las mismas piezas):**
  - **⚡ DIOSES (Blancas por defecto — Vibra Poderosa Celestial):** Blanco luminoso con aura dorada y energía celeste pulsante: *Dios Chispa (Peón)*, *Titán de la Montaña (Torre)*, *Pegaso Celestial (Caballo)*, *Dios del Sol (Alfil)*, *Diosa de las Estrellas (Reina)* y *Zeus Rey Supremo (Rey)*.
  - **👽 ALIENÍGENAS:** Invasores cósmicos de plasma neón (*Soldado Alien, Torreta OVNI, Jinete Cósmico, Psíquico, Emperatriz, Supremo Alien*).
  - **🐼 PANDAS:** Clanes del Bosque de Bambú (*Pandas Gigantes* y *Pandas Sombra*).
- **Poderes de los Dioses (`R2` en R36 Ultra / `V` o `K` en teclado):**
  - Todas las piezas se mueven y comen **exactamente igual que en el ajedrez clásico FIDE**.
  - Por defecto **solo las Blancas (Dioses)** tienen poder divino (`SOLO BLANCAS`), y también puedes elegir `AMBOS EQUIPOS` o `CLÁSICO (SIN PODERES)`.
  - **Peón (Dios Chispa):** *Escudo de Rayo* — protege a este Peón contra capturas 1 turno.
  - **Torre (Titán):** *Terremoto Sagrado* — aturde 1 turno al enemigo más cercano en su fila o columna.
  - **Caballo (Pegaso):** *Torbellino Divino* — escudo en Pegaso + aturde 1 turno a un rival cercano.
  - **Alfil (Dios del Sol):** *Destello Solar* — revela pista divina y escuda un aliado en diagonal.
  - **Reina (Diosa Estelar):** *Supernova Divina* — escudo estelar y revive 1 Peón Dios caído.
  - **Rey (Zeus Supremo):** *Juicio del Trueno* — recarga los poderes de tus Dioses y escuda aliados vecinos.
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
