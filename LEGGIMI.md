# Ninja Guard (Godot 4)

Gioco a livelli infiniti: i ninja scendono dal bosco in cima allo schermo e avanzano verso di te passando da un nascondiglio all'altro: prima un **albero**, poi un **cespuglio**, poi il **muretto**, infine ti corrono incontro per attaccarti. Tocchi lo schermo per lanciare uno shuriken in quel punto. **Puoi colpirli solo mentre corrono**: quando sono nascosti sono invisibili e al sicuro. Se un ninja ti raggiunge perdi una vita. Ogni livello è più veloce del precedente.

## Come provarlo
1. Scarica **Godot 4.3 o superiore** (gratis) da godotengine.org.
2. Apri Godot → **Importa** → seleziona il file `project.godot` di questa cartella.
3. Premi **F5** (Play). Si gioca col mouse, che simula il tocco.

La grafica è disegnata da codice (segnaposto): funziona subito senza asset.

## Come funziona la difficoltà (scripts/main.gd, sezione DIFFICOLTA')
- Velocità = 1 + 0.15 per ogni livello superato
- Velocità di corsa dei ninja: 250 px/s × velocità (massimo 560)
- Tempo in cui un ninja resta nascosto a ogni tappa: 1.3s / velocità (minimo 0.35s)
- Intervallo tra le apparizioni: 1.3s / velocità (minimo 0.3s)
- Un solo ninja per nascondiglio: se la fila successiva è piena, il ninja aspetta nascosto
- Ninja contemporanei: da 2 fino a 6 con i livelli
- Ninja da sconfiggere per livello: 8 + 2 per livello (massimo 30)
- +1 vita ogni 3 livelli (massimo 5)
- Combo: colpi consecutivi senza farne scappare danno più punti

Modifica quelle funzioni per bilanciare il gioco.

## Esportare su Android
1. Editor → **Gestisci template di esportazione** → scarica quelli della tua versione.
2. Installa **JDK 17** e **Android SDK** (Android Studio li include), poi in Editor → Impostazioni → Esportazione → Android indica i percorsi.
3. Progetto → **Esporta** → Aggiungi preset **Android** → Esporta APK.
4. Per provarlo direttamente sul telefono: attiva il debug USB e usa il pulsante Android in alto a destra nell'editor (Deploy one-click).

## La storia
All'avvio, dopo GIOCA, compaiono 3 schermate di introduzione (con AVANTI e SALTA). Tra un livello e l'altro compare una frase narrativa. Quando perdi, l'amuleto viene rubato e un samurai parte alla ricerca della discendente reale (spunto per il prossimo capitolo). I testi sono in cima a `scripts/main.gd` (`INTRO_PAGES` e `NIGHT_LINES`): modificali per cambiare la storia.

## Boss del capitolo 1: il Jonin dell'Ombra Rossa
Finito il livello 5 (e poi ogni 5 livelli, `BOSS_EVERY` in `main.gd`) il capo del clan salta sul muro e si passa a un duello **in prima persona** a colpi di shuriken (`scripts/boss_duello.gd`).
- **Mirini rossi** (veloci): compaiono a caso sulla sagoma del boss; toccali prima che l'anello bianco si chiuda per colpirlo.
- **Mirini blu** (piu' lenti): seguono gli shuriken che il boss ti lancia (prima del lancio la sua mano lampeggia di rosso); toccali per pararli, se arrivano perdi una vita.
- Toccare a vuoto costa mezzo secondo di ricarica.
Vita del boss 10 (+4 ogni volta che ritorna, ed e' piu' veloce); sconfitto = +500 punti. Le difficolta' sono nelle funzioni in cima a `boss_duello.gd`.
Sprite `boss_idle` (2), `boss_throw` (3), `boss_hurt` (1) in `assets/capitolo1_castello`, da `tools/grafica/ninja/render_boss.py --install`.
Prova: `godot -- --boss` parte dritto dal boss (`-- --boss --demo` gioca da solo).

## Capitolo 2: il samurai (corsa su sentiero, stile Temple Run)
Dal menu (o a fine partita) premi **CAPITOLO 2: IL SAMURAI**. Il samurai corre lungo un sentiero in prospettiva con tre corsie.
- **Tocca a sinistra o a destra** dello schermo per cambiare corsia, **al centro** per saltare (da PC: frecce o A/D, su/spazio).
- **Barriere di pietra**: si evitano cambiando corsia. **Tronchi**: si saltano o si evitano.
- **Ninja**: arrivano dai lati e puntano alla tua corsia. **Trascina il dito** per tagliarli prima che ti tocchino (un gesto puo' tagliarne piu' di uno: bonus).
- **Civili**: attraversano il sentiero. Non vanno tagliati.
Ogni ninja che ti tocca, ostacolo preso o civile tagliato costa una vita.

**Boss: Kaze, Lama del Vento.** All'inizio della tappa 3 (e poi 6, 9... `BOSS_EVERY` in `samurai.gd`) un ninja bianco con la katana sguainata ti corre accanto, nella corsia vicina e un po' avanti. Gli ostacoli continuano ad arrivare (lui li salta), i ninja normali no.
- Ti sta vicinissimo e schiva tutti gli ostacoli (salta i tronchi, cambia corsia per calessi e barriere). Lo colpisci solo quando e' nella corsia accanto alla tua: con una corsia in mezzo la spada non ci arriva ("Troppo lontano!"), e ogni tanto si allontana apposta.
- Ogni tanto si avvicina e alza la spada (lampo rosso): spostati dall'altra parte o colpiscilo mentre carica, altrimenti ti ferisce.
- Per ferirlo devi colpirlo **3 volte di fila** in fretta (al massimo `KZ_CHAIN` = 0,8 s tra un colpo e l'altro): le prime due le para, la terza lo ferisce. Le tacche sopra la sua testa mostrano la catena.
- Tre ferite e cade nel sottobosco: +1000 punti, poi la corsa riprende.
Sprite `kaze_run` (6), `kaze_attack` (4), `kaze_block`, `kaze_hurt` in `assets/capitolo2_bosco`, da `tools/grafica/ninja/render_boss2.py --install`. Prova: `-- --boss` (con `--demo` gioca da solo).

**Visuale in prima persona:** non si vede piu' il samurai di spalle: la telecamera e' nei suoi occhi (segue la corsia, sale nel salto, ondeggia coi passi) e in basso a destra ci sono le sue braccia con la katana, che spazza lo schermo verso il lato del gesto quando tagli. L'immagine era `assets/sprites/katana_fp.png` (ora in `../archivio/immagini_non_usate/`), ritagliata da `../archivio/esperimenti/bosco_corsa/Katana_fattabene.png` con `../archivio/esperimenti/katana_gioco/ritaglia.py` (toglie lo sfondo e allunga le maniche oltre il bordo, cosi' quando le braccia ruotano non si vede il taglio). Posizione, grandezza e fendente sono nelle costanti `KATANA_*` e in `draw_katana()` di `samurai.gd`. La versione in terza persona e' in `../archivio/backup_codice/backup_2026-12-22_prima_della_katana_fp/`. La velocita' aumenta a ogni tappa (300 metri). Codice in `scripts/samurai.gd`, scena `samurai.tscn`.

## Sfondi
Gli sfondi sono in `assets/capitolo1_castello` (tempio di notte, schermo fisso con nuvole che scorrono) e `assets/capitolo2_bosco` (corsa all'alba, 6 livelli parallax che scorrono a velocita' diverse). Sono originali, in stile cartoon con sfumature morbide, disegnati con `tools/gen_backgrounds.py` (Python + cairocffi): `cd tools && python3 gen_backgrounds.py ..` li rigenera. Ogni livello e' un PNG a risoluzione piena. Per usare sfondi tuoi basta sostituire i PNG con lo stesso nome.

## Struttura
- `main.tscn` – scena con un solo nodo
- `scripts/main.gd` – livelli, difficoltà, input, interfaccia, record
- `scripts/ninja.gd` – comportamento del nemico (percorso bosco → albero → cespuglio → muretto → attacco)
- `scripts/hideout.gd` – albero, cespuglio, muretto (tre file, in `ROW_YS` di `main.gd`)
- `scripts/shuriken.gd` – proiettile
- `samurai.tscn` e `scripts/samurai.gd` – capitolo 2 (corsa e spada)
- `villaggio.tscn` e `scripts/villaggio.gd` – capitolo 3 (l'Erede nella piazza del villaggio)
- `tools/` – programmi che disegnano le immagini (`tools/grafica/LEGGIMI.md`)

### Cartelle delle immagini (`assets/`)
- `comuni/` – usate da piu' capitoli: cuori, shuriken, ninja nemici, civili, samurai (`Samurai_fronte`), titolo del menu (`hero.png`, `hero_title.png`)
- `capitolo1_castello/` – sfondo del castello, guardiano, alberi, cespugli e muretti-nascondiglio
- `capitolo2_bosco/` – sfondo e elementi del bosco (alberi, felci, ostacoli, calesse, con le sagome `*_sil`), katana in prima persona, duello, lanterne e torii
- `capitolo3_villaggio/` – piazza, Erede (dai disegni dell'utente) e scagnozzi dell'Ombra Rossa

`Sprites.draw("nome", ...)` cerca il nome in queste cartelle (nell'ordine sopra), quindi per spostare un'immagine
da una cartella all'altra non serve cambiare il codice. Le immagini che il gioco non usa piu' sono fuori dal
progetto, in `../archivio/immagini_non_usate/`; i disegni originali dell'utente non usati in `../disegni_tuoi/`.

## Sostituire la grafica
Aggiungi uno `Sprite2D` come figlio e rimuovi il contenuto di `_draw()` nei vari script.


## Sprite e animazioni (stile cartoon/anime)

Tutti i personaggi e gli oggetti sono ora sprite cartoon/anime animati (vettoriali, contorni scuri, ombre cel-shading), con sfondi sfumati in tinta.
Sono divisi per capitolo (vedi *Cartelle delle immagini*) come strisce orizzontali di fotogrammi e vengono generati da
`tools/gen_sprites.py` e `tools/gen_backgrounds.py` (libreria `tools/art.py`, serve `pip install cairocffi`; `cd tools && python3 gen_sprites.py ..`), cosi' puoi modificarli
e rigenerarli. `scripts/sprites.gd` contiene l'elenco (dimensione fotogramma e numero di fotogrammi)
e la funzione `Sprites.draw(...)` usata dal gioco.

| Sprite | Fotogrammi |
|---|---|
| samurai_run / jump / slash / hurt | 6 corsa, 1 salto, 4 taglio con scia, 2 colpito |
| guard_idle / guard_throw | 4 + 4 (guardiano del capitolo 1) |
| ninja_run, fast_run | 6 (ninja normale e veloce, viola/arancio) |
| ninja_idle | 4 (respira, sbatte le palpebre) |
| ninja_death, fast_death, civilian_death | 4 (lampo, due meta' che si separano, dissolvenza) |
| civilian_walk | 6 |
| barrier, log, pine, sakura, torii, lantern (4), bush, tree, wall | oggetti e scenario |
| shuriken (4), amulet (4), altar, heart (pieno/vuoto) | extra |

**Ninja nemici (atletici, cel-shading):** `ninja_idle`, `ninja_run`, `ninja_death`, `fast_run` e `fast_death` non vengono più da `tools/gen_sprites.py` ma dal renderer 3D in `../archivio/esperimenti/ninja_atleta/src/` (`python export_game.py`). Attenzione: rilanciare `gen_sprites.py` li sovrascriverebbe con i vecchi ninja tondi. Gli originali sono in `../archivio/backup_codice/backup_sprite_originali/`.

**Alberi (stesso stile dei ninja):** `tree` (albero sacro con corda shimenawa), `tree_oak`, `tree_maple`, `tree_pine`, `tree_cedar` vengono da `../archivio/esperimenti/scenario/src/render_alberi.py` (`python render_alberi.py --install`). I tre alberi-nascondiglio sono scelti in `HIDEOUT_TREES` di `main.gd`; gli alberi e i cespugli decorativi (`scripts/decor.gd`, i ninja non ci si nascondono) in `DECOR`.

**Cespugli:** `bush` (azalea con fiori rosa), `bush_ajisai` (ortensia blu e viola), `bush_karikomi` (bosso potato con sassi) vengono da `../archivio/esperimenti/scenario/src/render_cespugli.py` (`python render_cespugli.py --install`). I tre cespugli-nascondiglio sono in `HIDEOUT_BUSHES` di `main.gd`.

**Protagonista (guardiano, visto di spalle):** `guard_idle` (4 fotogrammi, respiro) e `guard_throw` (4, lancio) sono disegnati a mano in vettoriale (stile anime 2D: mantello nero con collo alto e fodera cremisi, un fiore di ciliegio sulla schiena con i petali che cadono, capelli lunghi scuri con coda bassa) da `../archivio/esperimenti/protagonista/src/disegna_eroe.py` (`python disegna_eroe.py --install`; serve `pip install pycairo`). Non vengono piu' da `tools/gen_sprites.py`: rilanciarlo li sovrascriverebbe. La grandezza in gioco e' `GUARD_SCALE` in `main.gd`. I vecchi sprite sono in `../archivio/backup_codice/backup_sprite_originali/`.

**Muretti (vecchi e distrutti):** `wall` (pietra con la sommita' crollata) e `wall_breach` (breccia a V) vengono da `../archivio/esperimenti/scenario/src/render_muretti.py` (`python render_muretti.py --install`). I tre muretti-nascondiglio sono in `HIDEOUT_WALLS` di `main.gd`.

**Muro del guardiano (castello vecchio, merlato):** il muro (pietre irregolari, muschio, edera, stendardi rossi del clan) e' in `assets/capitolo1_castello/ground.png`, i merli (cappello di pietra, feritoie a croce, due crollati) in un livello a parte, `assets/capitolo1_castello/battlement.png` (z 35 in `main.gd`), cosi' coprono la base dei muretti-nascondiglio ma restano dietro ai ninja che corrono all'attacco. Il guardiano e' disegnato in `_draw_front()` (z 36), davanti ai merli. Entrambi i PNG vengono da `tools/gen_backgrounds.py` (`chapter1`: `castle_wall` e `battlement`; l'altezza del muro e' `TERR`); serve `pip install pycairo`. Amuleto e altare non sono piu' disegnati (restano solo nella storia). Versioni precedenti: `../archivio/backup_codice/backup_sprite_originali/ground_ch1_con_lanterne.png` e `../archivio/backup_codice/backup_2026-12-20_prima_del_castello_nuovo/`.

Per sostituire uno sprite con uno tuo basta sovrascrivere il PNG mantenendo il rapporto del fotogramma (i PNG sono 3 volte piu' grandi delle misure in `sprites.gd`).

## Il protagonista
Illustrazione del ninja (menu del capitolo 1) in `assets/comuni/hero.png` (personaggio trasparente) e `hero_title.png` (schermata del titolo), generata da `tools/gen_hero.py`. Per usare un'illustrazione tua basta sostituire `hero_title.png` (formato verticale 720x1280). Il guardiano in gioco usa lo stesso design: capelli a punta, sciarpa rossa, fascia rossa.

## Effetti visivi (capitolo 1)
Tutti creati da codice, senza asset in piu':
- `scripts/fx.gd` – particelle e luci: scintille e fumo quando colpisci, foglie/polvere quando un ninja sbuca, petali che cadono, lucciole, bagliore di lanterne, luna e amuleto, frammenti dei cuori persi, pioggia dorata a fine livello.
- `shaders/post.gdshader` – velo sopra il gioco: vignettatura, nebbia che scorre sul prato, bordi rossi quando perdi una vita.
- `shaders/flash.gdshader` – lampo bianco sul ninja colpito.
- In `scripts/main.gd`: tremolio dello schermo (`add_shake`), fermo-immagine sui colpi (`hit_stop`), dissolvenze e testi che entrano con un rimbalzo, pulsanti in stile.
- Il ninja si allunga quando scatta fuori e rimbalza quando si ferma; cespugli e alberi oscillano.

Per regolarli: `SHAKE_MAX` e `ZOOM_PLAY` in cima a `main.gd`; la durata del fermo-immagine in `on_ninja_hit`; quantita' e colori delle particelle nelle funzioni di `fx.gd`.
