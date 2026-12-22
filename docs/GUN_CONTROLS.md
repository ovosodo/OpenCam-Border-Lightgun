# Reload, pedal and buttons on the gun (research of 2026-12-16)

**Status: research notes. What was actually built: a USB mouse inside the gun (see APP.md, "Mouse inside the gun").** Sources at the
end. Basis: 139 games of the collection known to MAME 0.289; 107 start, 32 do not (missing ROM files). For the 107 the controls were read
from MAME itself, for the others from the driver code or online texts.

## What is really needed
| Control | Games that start | Games that do not start today |
|---|---|---|
| Reload by shooting off screen | vcop2, hotd, lethalen, lostwsga | area51, area51mx, maxforce, le2, hotd2, ninjaslt |
| Reload with a button (or pump) | cryptklr, lockload, zombraid, roadrunm; deerhunt (pump after every shot) and probably trophyh, turkhunt, wschamp (same button 2) | |
| Pedal to take cover and reload | **only timecrs2** | |
| Second button (grenade, missile, other weapon) | bbusters, mechatt, opwolf, othunder, term2, alien3, sgunner, sgunner2, loffire, lghost, dragngun, undrfire, gunbustr, gdfs, borntofi, tshoot | opwolf3, spacegun, revx, rambo3 |
| Also a D-pad | gunbustr, gdfs, golgo13, g13knd (menu), borntofi | |
| Driving pedals (with a wheel: not for a gun) | luckywld, cybertnk | rangrmsn, swa |

- Reload not verified: confmiss, mok, lupinsho, deathcox, invasnab (they do not start), and the other trigger-only games.
- Zero Point (zeropnt, zeropnt2) and hotd have an internal option to remove reloading or make it automatic.
- Coin: key 5 in all. Start: key 1 in 86 games out of 107; the others do not declare a Start key (usually you start by shooting).
- No game was found that uses both pedal and button 2, or button reload and grenade: **a single "Action" button is enough for all**.

## How the Sinden does it
- Trigger, pump, two buttons per side and a D-pad; separate USB pedal (for the PC it is a keyboard key, "c").
- Batocera: trigger = shoot, pump or front left button = action, rear left = Start, rear right = coin.
- In MAME the pump is usually button 2. No standard combination to quit the game.

## Proposal: 4 buttons
| Button | In game | Where |
|---|---|---|
| Trigger | shoot; aiming off screen = reload | index finger |
| Action | changes with the game: reload, pedal (held), grenade | thumb, or left hand under the barrel |
| Start | start or continue | left side, away from the fingers |
| Coin | coin | next to Start |
| Start + Coin for 1.5 s | quit the game and go back to the list | |
| Start + Action for 1.5 s | pause: the mouse is released | |

- **Pedal: yes to the function, no to a dedicated button.** Only one game needs it and "Action" covers it. It must however be holdable
  while shooting: that is why it goes under the thumb or the other hand, not on the index finger.
- **P2 is not needed**: one webcam = one gun = player 1.
- **D-pad**: postponed, useful in 5 games.

## How to build it
1. App: trigger pressed while aiming off screen (or screen not seen) -> "shot on the edge" in games that reload off screen, button 2 in
   those that reload with a button. Per-game table in an editable file.
2. Test with keyboard keys, before buying or soldering. To verify: that MAME accepts the keys sent by the app.
3. Hardware: Arduino Pro Micro (ATmega32U4, shows up as a USB keyboard) and 4 micro switches; the app translates the keys per game.

Note: in Sega Model 2 games (vcop2, hotd) MAME treats the outer 5% of the picture as "off screen" too: shooting very close to the edge
reloads instead of hitting. The MAME option `-offscreen_reload`, quoted online, no longer exists in 0.289; there is the
`offscreenreload` plugin, which works the same way (aim at the minimum + trigger) but must be configured by hand game by game.

## Sources
- MAME 0.289 installed (controls of every game) and drivers: https://github.com/mamedev/mame/tree/mame0289/src/mame
- https://docs.mamedev.org/plugins/offscreenreload.html
- https://adb.arcadeitalia.net (game descriptions)
- https://wiki.batocera.org/emulators:lightgun_games
- https://www.sindenwiki.org/wiki/MAME (from the search summary only: the page refuses automated reading)
- https://sindenlightgun.com/?p=562 (pedal)
- https://en.wikipedia.org/wiki/Lethal_Enforcers_2 ; https://rawg.io/games/ninja-assault
- https://forum.arcadecontrols.com/index.php/topic,17932.0.html (Area 51)

## Decisions (2026-12-16) and parts
- **5 buttons**: Trigger, Action, Start, Coin, Esc (held = pause). Replaces the 4-button proposal with combinations.
- **A single USB cable** from the gun: extension -> mini hub in the gun -> webcam + Arduino Pro Micro.
- Arduino only reads the buttons and sends them as a USB keyboard (F13-F17); the app translates them per game.
- Parts: Pro Micro ATmega32U4 5V/16MHz, USB 2.0 mini hub, lever micro switch, 4 normally-open momentary buttons, short USB data cable,
  3 m USB 2.0 extension, 26-28 AWG wire. Each button goes between a pin and GND (internal pull-ups, nothing else).
- **Later decision:** instead of the Arduino, a three-button USB mouse taken apart inside the gun (left = trigger, right = action,
  middle = Start, held = quit).
