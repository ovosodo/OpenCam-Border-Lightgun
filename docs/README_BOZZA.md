# OpenCam Lightgun: una pistola ottica con una webcam

> BOZZA. I punti tra [parentesi quadre] sono da completare.

File inclusi:

| File o cartella | A cosa serve |
|---|---|
| `OpenCamLightgun.exe` | il programma |
| `_internal\` | librerie: non toccare, deve stare accanto all'exe |
| `config\` | impostazioni, elenco dei giochi, preferiti |
| `licenze\` | licenze delle librerie incluse |
| `LEGGIMI.md` | questo file |
| `THIRD_PARTY_NOTICES.md` | programmi e servizi di altri autori usati qui |

Altre cartelle le crea il programma quando servono:

| Cartella | A cosa serve |
|---|---|
| `copertine\` | anteprime scaricate con il pulsante Anteprime |
| `mame\` | tasti di gioco e bordo bianco per MAME |
| `emulatori\` | impostazioni usate per Snes9x |
| `logs\` | registro delle sessioni, utile se qualcosa non va |

Versione: [numero e data]
Pagina del progetto: [indirizzo]

## Indice

1. Introduzione
2. Per iniziare
3. Requisiti
4. Comandi
5. La finestra
6. Emulatori e giochi
7. Sensor bar
8. Salvataggi e impostazioni
9. Compatibilità
10. Problemi
11. Informazioni tecniche
12. Crediti e licenze
13. Come fa a sapere dove miri

---

## 1. Introduzione

### Che cos'è OpenCam Lightgun?

Le pistole dei vecchi giochi funzionavano solo con i televisori a tubo. Sui monitor di oggi non vanno più.

OpenCam Lightgun ci riesce con una normale webcam montata sulla pistola. Il programma disegna una cornice bianca sullo schermo, la webcam la
inquadra, e dalla forma che vede il programma calcola il punto mirato. Poi sposta lì il mouse di Windows.

È anche il menu dei giochi: li elenca, li avvia e si può usare quasi tutto sparando, senza posare la pistola.

### Pregi e limiti

Pregi:
- basta una webcam: nessun sensore speciale da comprare;
- la mira è assoluta: il colpo va dove punti, non c'è un cursore da trascinare;
- non serve ricalibrare se ti sposti, ti avvicini o inclini la pistola;
- funziona in tutto Windows, non solo nei giochi.

Limiti:
- la webcam deve vedere la cornice **intera**, quindi serve un po' di distanza dallo schermo;
- con una webcam a 30 immagini al secondo i movimenti molto rapidi si seguono con un piccolo ritardo;
- per ora una sola pistola;
- i tasti sono i tre pulsanti di un mouse USB montato nella pistola, oppure quelli della tastiera.

## 2. Per iniziare

1. Collega la webcam e avvia `OpenCamLightgun.exe`.
2. Alla prima apertura scegli la cartella di MAME (dove si trova `mame.exe`). Le ROM devono stare nella sua sottocartella `roms`.
3. Per gli altri giochi: **Cartella** → **SNES**, **NES**, **Dreamcast** o **PlayStation**, poi scegli la cartella di Snes9x, di Mesen, di Flycast o di DuckStation, che deve contenere la sottocartella `ROMS`.
4. Punta la webcam verso lo schermo. Compare la cornice bianca; quando i semafori sono verdi la pistola comanda il mouse.
5. Primo colpo su un gioco: lo seleziona. Secondo colpo: lo avvia.
6. **Esc** chiude il gioco e torna all'elenco.

Se la mira non si aggancia, inquadra tutto il monitor, tieni ferma la webcam e premi **Esposizione**: in circa 15 secondi trova la
regolazione migliore. Poi premi **Salva**.

## 3. Requisiti

### Computer
- Windows 10 a 64 bit (provato). Windows 11: [da provare].
- Un monitor. Le prove sono state fatte a 1920x1080.

### Webcam
- Una webcam USB riconosciuta da Windows, meglio se 1280x720.
- 30 immagini al secondo bastano per giocare; 60 sono meglio, perché la mira si aggiorna il doppio delle volte.
- Meglio a fuoco fisso e con un campo visivo abbastanza ampio: più è ampio, più puoi stare vicino allo schermo.

### Programmi
- MAME (provato con la 0.289) e, per i giochi SNES, Snes9x per Windows (provato con la 1.63 a 64 bit). Per i giochi NES, Mesen CE 2.2.1. Per i giochi Dreamcast, Flycast 2.7. Per i giochi PlayStation, DuckStation [da provare] e un BIOS della console, che non è incluso.
- Emulatori e giochi **non sono inclusi**.

## 4. Comandi

| Tasto | MAME | SNES con pistola | SNES con mouse |
|---|---|---|---|
| Spazio | sparo | sparo | sparo |
| V | ricarica, granata o pedale | secondo pulsante (Cursor); ricarica in Lethal Enforcers | pulsante destro |
| C | Start | Start o pausa | pausa |
| X | moneta | - | - |
| Esc | esce dal gioco | esce dal gioco | esce dal gioco |
| Pausa/Interr | mouse libero subito | mouse libero subito | mouse libero subito |

Con un mouse montato nella pistola, dentro i giochi:

| Pulsante | Azione |
|---|---|
| sinistro | sparo |
| destro | come V |
| centrale, breve | moneta e Start insieme (altri sistemi: solo Start o pausa) |
| centrale, 1,5 secondi | esce dal gioco |

Il riquadro **Prova pulsanti pistola** si accende quando li premi. Vale per qualsiasi mouse collegato.

I giochi SNES con il mouse sono Operation Thunderbolt e Shien's Revenge.

Nei giochi NES, V vale per granate e azioni e scorre anche le voci dei menu; C è Start.

Nei giochi Dreamcast, V ricarica, C è Start e X è il pulsante B.

Nei giochi PlayStation, V ricarica (in Time Crisis è il pedale), C è Start e, nei giochi con la pistola GunCon, preme anche A e B insieme; Z e X sono A e B da soli. In Resident Evil Survivor il pulsante destro della pistola cammina se miri al centro e gira se miri verso un lato.

**Riprendere dalla pausa con la pistola:** punta lo schermo e tieni premuto il grilletto per un secondo e mezzo.

**Riavere il mouse:** abbassa la pistola. Dopo un secondo senza vedere lo schermo il mouse torna libero.

## 5. La finestra

### Semafori
- **Webcam**: verde = vede luce, giallo = vede nero, rosso = non collegata.
- **Monitor**: verde = schermo riconosciuto, giallo = sta verificando, rosso = non trovato.
- **Sensor bar**: compare solo se è in uso (sezione 7).

Quando sono tutti verdi la scritta diventa "LA PISTOLA COMANDA IL MOUSE".

### Elenco dei giochi
- **Lista** o **Griglia**, con riquadri piccoli o grandi.
- Filtri: Preferiti, Tutti tranne nascosti, Ultimi giocati, Nascosti, Tutti.
- **MAME**, **SNES**, **NES**, **Dreamcast** e **PlayStation** mostrano un solo sistema; un altro colpo li rimostra tutti.
- Il pallino sul riquadro aggiunge il gioco ai preferiti, che stanno sempre in cima.
- Un colpo su **Cerca** apre la tastiera a schermo.

### Altri pulsanti
- **Scansiona** rilegge la cartella delle ROM. All'apertura avviene da sola, se ci sono file nuovi o mancanti.
- **Anteprime** scarica da internet le immagini mancanti. Vengono inviati solo i nomi delle ROM.
- **Esposizione** regola la webcam; **Salva** ricorda la regolazione.
- **File log** apre la cartella dei registri.

Ogni elemento ha una spiegazione: fermati sopra con il puntatore.

## 6. Emulatori e giochi

### MAME
La cornice bianca la disegna MAME stesso, attorno al gioco. La cartella di MAME non viene modificata. I BIOS non compaiono nell'elenco.

### Snes9x (SNES)
I giochi partono a schermo intero, in 4:3, con la cornice nello spazio nero attorno all'immagine. Il programma sceglie da solo l'accessorio
giusto: Super Scope, Justifier, fucile M.A.C.S. o mouse. Usa una copia delle tue impostazioni: il tuo `snes9x.conf` non viene modificato.

In **Lethal Enforcers** il gioco chiede prima di tarare la mira: spara al centro del bersaglio, poi su EXIT, poi premi C. Mira bene il primo
colpo, perché il gioco si regola su quello.

### Altri programmi
Fuori dagli emulatori la cornice la disegna OpenCam Lightgun sopra lo schermo. Alcuni giochi per Windows ignorano però il mouse simulato.

## 7. Sensor bar

È facoltativa e **spenta di default**. È la barretta con le luci infrarosse della Wii, da mettere sopra il monitor.

Il pulsante **Sensor bar** la accende e la spegne; la scelta viene ricordata.

### Quanto migliora la precisione?

In pratica **0%**. Con la cornice visibile la mira si calcola solo da quella, con o senza sensor bar.

Lo scarto in pixel con la barra accesa e spenta non è mai stato misurato. Nei registri delle partite, però, sono stati confrontati i momenti in
cui la webcam vedeva i LED e quelli in cui non li vedeva: le immagini valide erano il 99,5% in un caso e il 99,7% nell'altro. È una differenza
trascurabile.

### A cosa serve allora?

- **Riserva:** se la cornice esce dall'inquadratura, la mira può continuare finché la webcam vede i LED. È però meno precisa, soprattutto ai
  lati, perché due punti danno meno informazioni di quattro angoli (sezione 13).
- **Conferma:** aiuta a riconoscere che quello è davvero il monitor e non un altro rettangolo luminoso.

## 8. Salvataggi e impostazioni

- I salvataggi dei giochi restano agli emulatori, nelle loro cartelle.
- `config\local.json`: cartelle, webcam, esposizione e scelte fatte nella finestra.
- `config\giochi.json`: preferiti, nascosti e ultimi giocati.
- `logs\`: restano solo i registri delle ultime 20 sessioni, i più vecchi si cancellano da soli.
- Per spostare il programma copia l'intera cartella. Per azzerare le impostazioni chiudi il programma ed elimina `config\local.json`.

## 9. Compatibilità

### SNES
I 13 giochi provati:

| Accessorio | Giochi |
|---|---|
| Super Scope | Battle Clash, Bazooka Blitzkrieg, Lamborghini American Challenge, Metal Combat, Super Scope 6, T2, Tin Star, X Zone, Yoshi's Safari |
| Justifier | Lethal Enforcers |
| Fucile M.A.C.S. | M.A.C.S. Basic Rifle Marksmanship |
| Mouse | Operation Thunderbolt, Shien's Revenge |

I due giochi con il mouse funzionano **solo** con Snes9x 1.63 a 64 bit: il programma deve sapere dove il gioco tiene il suo puntatore in
memoria, e quel punto cambia da una versione all'altra.

### MAME
Provati con la pistola: Lethal Enforcers, Point Blank, Point Blank 2, Alien 3: The Gun. [Completare l'elenco.]
Da provare la ricarica in Virtua Cop 2 e House of the Dead e il pedale in Time Crisis II.

## 10. Problemi

**Il semaforo Monitor resta rosso.** Allontanati finché nell'anteprima si vede tutta la cornice. Se l'immagine è troppo chiara o troppo scura,
premi Esposizione.

**La mira si perde a tratti.** Di solito un pezzo di cornice esce dall'inquadratura o è coperto da una mano o da un riflesso. Attenzione a
lampade e finestre vicino al monitor.

**Il colpo è spostato sempre dalla stessa parte.** La webcam non guarda esattamente dove punta la canna. Raddrizzala; una calibrazione
dentro il programma è prevista.

**Il semaforo Webcam è rosso.** Controlla il cavo e chiudi gli altri programmi che usano la webcam. Il programma riprova da solo ogni 2 secondi.

**Un gioco non parte.** Il motivo compare sotto l'anteprima della webcam. Con MAME quasi sempre mancano dei file nella ROM.

**In Operation Thunderbolt o Shien's Revenge la pistola non muove il puntatore.** Controlla di usare Snes9x 1.63 a 64 bit.

**Altro.** Guarda `logs\latest.log` e `logs\frame_latest.png`, l'ultima immagine vista dalla webcam. Attenzione: l'immagine mostra la tua
stanza, guardala prima di inviarla a qualcuno.

## 11. Informazioni tecniche

- Scritto in Python, con OpenCV e NumPy per il riconoscimento e Tkinter per la finestra.
- Calcolo: in genere 6-19 millesimi di secondo per immagine sul computer di prova.
- Le immagini della webcam restano sul computer. Il programma usa internet solo quando premi Anteprime.
- Nei giochi la webcam ha visto la cornice intera in quasi tutti i controlli, con circa il 99% di immagini valide.

## 12. Crediti e licenze

- Ideazione e prove: [nome o soprannome]
- Programma scritto con l'aiuto di Claude (Anthropic).
- Stampa 3D della pistola: [da completare]
- Licenza del programma: [da decidere]
- Librerie, anteprime e altri lavori usati: vedi `THIRD_PARTY_NOTICES.md`.

MAME, Snes9x e i nomi dei giochi appartengono ai rispettivi proprietari. Questo progetto non è collegato a loro.

---

## 13. Come fa a sapere dove miri

Viene spontaneo chiamarla "triangolazione", ma il nome giusto è **omografia**, o trasformazione prospettica. La triangolazione trova un punto
misurandolo da due posizioni diverse. Qui la posizione è una sola, quella della webcam, e il lavoro lo fa la **prospettiva**.

### L'idea

Guarda una porta di fronte: è un rettangolo. Guardala di lato: il bordo più vicino sembra più alto e quello lontano più basso. La porta è la
stessa, è cambiato il punto da cui la guardi.

Vale anche al contrario: se sai che l'oggetto è un rettangolo, dalla sua deformazione capisci **da dove lo stai guardando**. È quello che fa il
programma con la cornice bianca.

```
   Lo schermo, com'è davvero            Come lo vede la webcam

   A ------------------- B              A --___
   |                     |              |      ---___ B
   |                     |              |             |
   |        x            |              |      +      |
   |                     |              |       ___---  C
   D ------------------- C              D ---
                                              + = centro dell'immagine
```

### I passaggi, per ogni immagine

1. **Trova la cornice.** È una fascia bianca con il nero attorno, facile da distinguere.
2. **Trova i quattro angoli.** Non cerca solo l'angolo: traccia una retta lungo ogni lato e prende i punti in cui si incrociano. Usando
   centinaia di punti per lato, il risultato è più fine del singolo pixel. Quando vede anche il bordo interno della cornice gli angoli sono otto, e
   può scartare quelli sbagliati.
3. **Calcola la trasformazione.** Conosce la posizione vera degli angoli sullo schermo, per esempio 0,0 in alto a sinistra e 1920,1080 in
   basso a destra. Quattro coppie di punti bastano per ricavare la formula che porta **qualsiasi** punto dell'immagine nel punto
   corrispondente dello schermo.
4. **Applica la formula al centro dell'immagine.** La webcam è fissata alla pistola, quindi il centro di ciò che vede è il punto mirato.
5. **Sposta lì il mouse.**

### Un esempio con i numeri

La webcam produce immagini da 1280x720, quindi il centro è sempre (640, 360). Supponiamo che veda gli angoli dello schermo qui:

| Angolo | Nell'immagine | Sullo schermo |
|---|---|---|
| in alto a sinistra | 420, 170 | 0, 0 |
| in alto a destra | 900, 215 | 1920, 0 |
| in basso a destra | 890, 510 | 1920, 1080 |
| in basso a sinistra | 435, 545 | 0, 1080 |

Il lato sinistro appare più alto del destro: stai guardando lo schermo da sinistra. La formula dice che il centro dell'immagine corrisponde al
punto **760, 526** dello schermo, e il colpo va lì.

Con una semplice proporzione, ignorando la prospettiva, verrebbe circa 874, 542: più di 110 pixel di errore. Per questo serve l'omografia.

### Perché non devi dire dove ti trovi

La distanza, l'angolo e l'inclinazione della pistola sono già dentro la forma che la webcam vede. Se ti sposti, gli angoli cambiano e cambia la
formula, ma il risultato resta il punto mirato. E si ricalcola da capo a ogni immagine, quindi gli errori non si accumulano.

### Quello che la formula non può sapere

La formula dice dove guarda la **webcam**, non la **canna**. Se le due non coincidono nascono due errori diversi:

- **Angolo:** la webcam è montata un po' storta. Più sei lontano, più il colpo si sposta.
- **Distanza:** la webcam sta qualche centimetro sopra o di lato alla canna. Lo spostamento sullo schermo resta più o meno quello, a qualsiasi
  distanza.

Si possono correggere entrambi, ma bisogna misurarli a pistola montata. È il compito della calibrazione prevista.
