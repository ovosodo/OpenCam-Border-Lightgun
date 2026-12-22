# Ricarica, pedale e tasti sulla pistola (ricerca del 2026-12-16)

**Stato: proposta, non ancora realizzata.** Fonti in fondo. Base: 139 giochi della raccolta noti a MAME 0.289; 107 si avviano, 32 no
(file della ROM mancanti). Per i 107 i comandi sono stati letti da MAME stesso, per gli altri dal codice dei driver o dai testi online.

## Che cosa serve davvero
| Comando | Giochi che si avviano | Giochi che oggi non partono |
|---|---|---|
| Ricarica sparando fuori schermo | vcop2, hotd, lethalen, lostwsga | area51, area51mx, maxforce, le2, hotd2, ninjaslt |
| Ricarica con un tasto (o pompa) | cryptklr, lockload, zombraid, roadrunm; deerhunt (pompa dopo ogni colpo) e probabilmente trophyh, turkhunt, wschamp (stesso tasto 2) | |
| Pedale per ripararsi e ricaricare | **solo timecrs2** | |
| Secondo tasto (granata, missile, altra arma) | bbusters, mechatt, opwolf, othunder, term2, alien3, sgunner, sgunner2, loffire, lghost, dragngun, undrfire, gunbustr, gdfs, borntofi, tshoot | opwolf3, spacegun, revx, rambo3 |
| Anche una croce direzionale | gunbustr, gdfs, golgo13, g13knd (menu), borntofi | |
| Pedali di guida (con volante: non da pistola) | luckywld, cybertnk | rangrmsn, swa |

- Ricarica non verificata: confmiss, mok, lupinsho, deathcox, invasnab (non partono), e gli altri giochi con il solo grilletto.
- Zero Point (zeropnt, zeropnt2) e hotd hanno un'opzione interna per togliere la ricarica o renderla automatica.
- Moneta: tasto 5 in tutti. Start: tasto 1 in 86 giochi su 107; gli altri non dichiarano un tasto Start (di norma si inizia sparando).
- Nessun gioco trovato usa insieme pedale e tasto 2, o ricarica a tasto e granata: **un solo tasto "Azione" basta per tutti**.

## Come fa la Sinden
- Grilletto, pompa, due tasti per lato e croce direzionale; pedale USB a parte (per il PC è un tasto di tastiera, "c").
- Batocera: grilletto = sparo, pompa o tasto anteriore sinistro = azione, posteriore sinistro = Start, posteriore destro = moneta.
- In MAME la pompa è di solito il tasto 2. Nessuna combinazione standard per uscire dal gioco.

## Proposta: 4 tasti
| Tasto | Nel gioco | Dove |
|---|---|---|
| Grilletto | sparo; puntando fuori dallo schermo = ricarica | dito indice |
| Azione | cambia da solo con il gioco: ricarica, pedale (tenuto premuto), granata | pollice, o mano sinistra sotto la canna |
| Start | inizia o continua | lato sinistro, lontano dalle dita |
| Coin | moneta | accanto a Start |
| Start + Coin per 1,5 s | esce dal gioco e torna all'elenco | |
| Start + Azione per 1,5 s | pausa: il mouse torna libero | |

- **Pedale: sì alla funzione, no a un tasto dedicato.** Serve a un solo gioco e "Azione" lo copre. Deve però potersi tenere premuto
  mentre si spara: per questo va sotto il pollice o l'altra mano, non sull'indice.
- **P2 non serve**: una webcam = una pistola = giocatore 1.
- **Croce direzionale**: rimandata, utile a 5 giochi.

## Come realizzarla
1. App: grilletto premuto con mira fuori dallo schermo (o schermo non visto) -> "colpo sul bordo" nei giochi che ricaricano fuori schermo,
   tasto 2 in quelli che ricaricano con un tasto. Tabella per gioco in un file modificabile.
2. Prova con tasti della tastiera, prima di comprare o saldare. Da verificare: che MAME accetti i tasti inviati dall'app.
3. Hardware: Arduino Pro Micro (ATmega32U4, si presenta come tastiera USB) e 4 microinterruttori; l'app traduce i tasti secondo il gioco.

Attenzione: nei giochi Sega Model 2 (vcop2, hotd) MAME considera "fuori schermo" anche il 5% più esterno dell'immagine: sparare molto
vicino al bordo ricarica invece di colpire. L'opzione MAME `-offscreen_reload`, citata online, non esiste più nella 0.289; c'è il
plugin `offscreenreload`, che funziona allo stesso modo (mira al minimo + grilletto) ma va configurato a mano gioco per gioco.

## Fonti
- MAME 0.289 installato (comandi di ogni gioco) e driver: https://github.com/mamedev/mame/tree/mame0289/src/mame
- https://docs.mamedev.org/plugins/offscreenreload.html
- https://adb.arcadeitalia.net (testi dei giochi)
- https://wiki.batocera.org/emulators:lightgun_games
- https://www.sindenwiki.org/wiki/MAME (solo dal riassunto della ricerca: la pagina rifiuta la lettura automatica)
- https://sindenlightgun.com/?p=562 (pedale)
- https://en.wikipedia.org/wiki/Lethal_Enforcers_2 ; https://rawg.io/games/ninja-assault
- https://forum.arcadecontrols.com/index.php/topic,17932.0.html (Area 51)

## Decisioni dell'utente (2026-12-16) e parti
- **5 tasti**: Grilletto, Azione, Start, Coin, Esc (tenuto premuto = pausa). Sostituisce la proposta a 4 tasti con combinazioni.
- **Un solo cavo USB** dalla pistola: prolunga -> mini hub nella pistola -> webcam + Arduino Pro Micro.
- Arduino legge solo i tasti e li invia come tastiera USB (F13-F17); l'app li traduce secondo il gioco.
- Parti: Pro Micro ATmega32U4 5V/16MHz, mini hub USB 2.0, microinterruttore a leva, 4 pulsanti momentanei NO, cavo dati USB corto,
  prolunga USB 2.0 da 3 m, filo 26-28 AWG. Ogni tasto va tra un pin e GND (resistenze interne, niente altro).
