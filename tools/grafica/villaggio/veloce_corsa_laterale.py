"""CORSA LATERALE dello scagnozzo veloce dal disegno dell'utente
(originale_veloce_corsa_laterale.png: foglio 4x2 su nero, 8 passi, ninja viola, guarda a SINISTRA).
Stesso ritaglio di corazzato_attacco_4x2.build(run=True): specchiata per guardare a destra come gli altri.
Corpo grande come il veloce laterale di prima (scagnozzo_veloce.png: 353 px su 450 -> ENEMY_H 120).
Scrive assets/capitolo3_villaggio/scagnozzo_veloce_corsa_laterale.png (8 fotogrammi).
Anche l'ATTACCO LATERALE (originale_veloce_attacco_laterale.png, 4x2 su nero, guarda a sinistra):
  0 guardia, 1 alza la katana, 2 katana sopra la testa, 3 fendente con scia, 4 fendente basso con scia,
  5 colpo finito, 6-7 torna in guardia -> scagnozzo_veloce_attacco_laterale.png (specchiata come la corsa).
Uso: python veloce_corsa_laterale.py
"""
import corazzato_attacco_4x2 as c4

c4.BODY_GAME = 120 * 353 / 450

if __name__ == "__main__":
    c4.build(c4.HERE / "originale_veloce_corsa_laterale.png",
             c4.ASSETS / "scagnozzo_veloce_corsa_laterale.png", run=True)
    c4.build(c4.HERE / "originale_veloce_attacco_laterale.png",
             c4.ASSETS / "scagnozzo_veloce_attacco_laterale.png", run=True)
