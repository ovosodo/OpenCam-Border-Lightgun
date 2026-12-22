# Come si usa la Sinden Lightgun (ricerca del 2026-12-13)

Fonti: wiki ufficiale della community (sindenwiki.org), wiki Batocera, forum RetroPie/LaunchBox/libretro, recensioni.
Nessun codice Sinden è stato usato: solo informazioni pubbliche d'uso.

## Funzionamento
- Camera nella canna della pistola che riconosce un bordo bianco attorno all'area di gioco; il software controlla il cursore del mouse.
- Un rivenditore dichiara oltre 50 aggiornamenti al secondo e latenza sotto i 20 ms (dato commerciale, non verificato).
- La camera è "pesante" per la CPU; gli utenti consigliano di disattivare le anteprime video nel software.

## Come viene mostrato il bordo
| Contesto | Metodo usato con la Sinden |
|---|---|
| Windows desktop/giochi in finestra o borderless | Bordo generato dal software Sinden sopra lo schermo, attivato con ALT+B |
| Fullscreen esclusivo | Il bordo del software viene nascosto. Soluzioni: cambiare modalità video (MAME: non OpenGL), **ReShade con `border.fx`**, **RTSS (RivaTuner) con overlay PNG** (sperimentale) |
| MAME | Bezel/artwork con bordo già disegnato (pacchetti "Sinden bezels") |
| RetroArch | Overlay o shader bezel con bordo (Mega Bezel, uborder…) |
| Linux / Batocera | Nessun bordo di sistema: overlay dell'emulatore. Batocera ha opzioni dimensione (sottile/medio/grande), modalità (sempre / solo in gioco / nascosto per bezel propri), colore (bianco/rosso/verde/blu) |

Problemi ricorrenti segnalati: bordo dietro il gioco (Sega Model 2), lati alti/bassi tagliati da ReShade, overscan/zoom del televisore che nasconde il bordo.

## Impostazioni e calibrazione
- Camera: contrasto, luminosità, esposizione regolabili, con preset giorno/standard/sera; esposizione utile per proiettori e CRT.
- Calibrazione minima: un colpo al centro dello schermo (Batocera). Alcuni giochi richiedono anche la calibrazione nel menu di servizio.
- Offset 16:9 → 4:3: se il bordo copre tutto lo schermo 16:9 ma il gioco è 4:3 al centro, la mira ai lati sbaglia; il software ha un comando per convertire gli offset.
- Distanza consigliata: **1,5–2 volte la larghezza dello schermo**. Per un 20" 4:3 (≈ 40,6 cm) significa circa 61–81 cm.
- Anti-jitter del software: sconsigliato dalla wiki (causa problemi); un leggero tremolio è considerato normale.
- Due pistole: due copie del software, una per pistola.
- Il gioco va rimpicciolito per far spazio al bordo (Batocera): il bordo non deve coprire l'immagine.

## Cosa adottiamo per OpenCam
1. **Bordo dentro l'emulatore come via principale** per MAME/RetroArch (bezel/overlay), overlay desktop per il resto: conferma la scelta della roadmap.
2. **Fullscreen esclusivo: riusare ReShade `border.fx` e RTSS** invece di scrivere injection propria (rispetta la direttiva "non riscrivere").
3. **Preset camera** giorno/standard/sera (esposizione, luminosità, contrasto) oltre ai tasti manuali.
4. **Calibrazione rapida a un punto** (colpo al centro) prima della calibrazione a 9 punti.
5. **Area di gioco diversa dal monitor** (4:3 dentro 16:9): coordinate del bordo e coordinate del gioco separate.
6. Opzioni del bordo come Batocera: dimensione a 3 livelli, colore, modalità sempre / solo in gioco / nascosto.
7. Distanza di riferimento per i test: 1,5–2× la larghezza dello schermo.

## Fonti
- https://sindenwiki.org/wiki/FAQ
- https://sindenwiki.org/wiki/Reshade
- https://sindenwiki.org/wiki/RTSS_Borders
- https://wiki.batocera.org/emulators:lightgun_games
- https://forums.launchbox-app.com/topic/65938-sinden-border-appearing-behind-mame-help
- https://forums.libretro.com/t/mega-bezel-reflection-shader-feedback-and-updates/25512/6891
