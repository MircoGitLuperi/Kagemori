# Programmi che creano le immagini del gioco

Ogni programma scrive direttamente nelle immagini del gioco (`assets/`). Le anteprime e i file di
prova finiscono in una cartella `anteprime/` accanto al programma, che non viene salvata su git.
Dopo aver rigenerato un'immagine, apri il progetto in Godot (o lancia `godot --headless --import`)
per aggiornare l'importazione.

Servono Python 3 con `numpy`, `pillow` e `pycairo` (`pip install numpy pillow pycairo`).

## ninja/ — ninja atletico (3D con ombre a cartone)

Il ninja e' un modello 3D fatto di forme semplici, disegnato fotogramma per fotogramma.

| Programma | Cosa fa |
|---|---|
| `render_cartoon.py` | il motore di disegno (luci, ombre, contorno); lo usano gli altri |
| `render_atleta.py` | il modello del ninja atletico e le sue pose (fermo, corsa, attacco) |
| `export_game.py` | ninja fermo, corsa e morte -> `ninja_idle`, `ninja_run`, `ninja_death`, `fast_run`, `fast_death` (`--dry`: solo in `anteprime/export_prova`) |
| `render_attacco.py` | fendente di spada -> `ninja_attack`, `fast_attack` (i fotogrammi grezzi restano in `anteprime/attacco_grezzo`; `--rifai` per ridisegnarli, ~4 minuti) |

## bosco/ — capitolo 2

| Programma | Cosa fa |
|---|---|
| `render_bosco.py` | il disegno del bosco (alberi, felci, sassi, carretto, cavallo, fronde, sfondo) |
| `katana_fp.py` | katana disegnata da codice, usata solo dalle anteprime di `render_bosco.py` |
| `gen_bosco_sprites.py` | ritaglia ogni elemento del bosco -> `assets/capitolo2_bosco/*.png` (con le sagome `*_sil.png` per la foschia) |
| `prepara_calesse_ostacoli.py` | calesse e ostacoli (da `originale_ostacoli.png`) -> `assets/capitolo2_bosco/` |

## villaggio/ — capitolo 3

| Programma | Cosa fa |
|---|---|
| `piazza.py` | la piazza del villaggio vista dall'alto -> `assets/capitolo3_villaggio/piazza.png` |
| `personaggi.py` | gli scagnozzi dell'Ombra Rossa (bastone, corazzato, veloce, lanciatore) -> `assets/capitolo3_villaggio/` |
| `erede_utente.py` | l'Erede dai disegni dell'utente (`originale_Erede_*.png`): toglie lo sfondo nero, allinea le figure, fa le strisce `erede_*` |
| `anteprima.py` | anteprime (foglio dei fotogrammi, scena nel gioco, GIF) in `anteprime/` |

## katana/ — braccia e katana in prima persona

`ritaglia.py` prende l'illustrazione originale `originale_Katana_corsa.png`, toglie lo sfondo e la divide
in `katana_corsa_dx.png` (braccio destro + katana) e `mano_sx.png` (mano sinistra che pompa nella corsa).
La prima volta lancia `python ritaglia.py --rembg` (serve `pip install rembg`; scarica un modello di ~900 MB).

## protagonista/ — guardiano del capitolo 1

`prepara_guardiano.py` ricava `guard_idle` e `guard_throw` dai disegni dell'utente `originale_*.png` qui accanto.

## Gli altri programmi in tools/

`gen_backgrounds.py`, `gen_hero.py` e `gen_sprites.py` sono quelli originali del capitolo 1.
Attenzione: `gen_sprites.py` ridisegna anche i ninja nella vecchia versione tonda; per i ninja usa
quelli in `grafica/ninja/`.
