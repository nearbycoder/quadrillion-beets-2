# Radio Beetsburg: the script

*Generated from `src/lines.py` (`python3 src/lines.py --md > SCRIPT.md`); edit the lines there. Concept, look and sound: `BIBLE.md`. Score and its grid: `MUSIC.md`.*

34 lines, 10 voices, 128 bpm (a bar is 1.875 s). Bolt hosts; the cast come in as remote reports. Text is what eleven_v3 is sent: the words in [brackets] are v3 audio tags, not spoken. `at` is where the first word lands in the cut, `fit` the room it has. *Reuse* names the in-game line it is cut from or matches (`design/dialogue.json`), whose game recording is a fallback take.

## A. DEAD AIR  (0.000-9.375 s, bars 1-5)

| id | at | fit | who | line | heard as | reuse |
|---|---|---|---|---|---|---|
| a01 | 1.20 | 4.2 | **BOLT** | This is Radio Beetsburg. [short pause] If you can hear this... you have electricity. | studio (dry, close) |  |
| a02 | 5.90 | 2.2 | **BOLT** | [deadpan] Please send some. | studio (dry, close) |  |

- **a01** Flat, unhurried, a station ident read for the hundredth time. The pause before "you have electricity" is the joke landing.
- **a02** Deader than a01. Then nothing for a bar: only hum and the sputtering lamp (A02).

## B. THE BULLETIN  (9.375-24.375 s, bars 6-13)

| id | at | fit | who | line | heard as | reuse |
|---|---|---|---|---|---|---|
| b01 | 9.60 | 3.9 | **BOLT** | Here is the news. Three nights ago, the Big Zap hit the Beetaloo. | studio (dry, close) | bolt_hub_1 |
| b02 | 13.70 | 2.4 | **BOLT** | Every volt in the grid went into the ground. | studio (dry, close) | bolt_hub_1 |
| b03 | 16.30 | 3.3 | **BOLT** | The ground did not know what to do with it. [short pause] So it grew beets. | studio (dry, close) | bolt_hub_2 |
| b04 | 19.80 | 3.0 | **BOLT** | Two hundred and fifty-six thousand... and eighty-eight of them. | studio (dry, close) | bolt_hub_2 |
| b05 | 22.90 | 1.6 | **BOLT** | [proudly] I counted them. Twice. | studio (dry, close) | bolt_hub_3 |

- **b01** Newsreader cadence, a little brighter: he has been waiting to say "here is the news". Hits "Big Zap" on the lightning (B02).
- **b02** Straight. The strike into the field (B03) lands on "ground".
- **b03** The beets burst up on "beets". A beat of air before it.
- **b04** Reading a very long number off a very small display. The on-screen counter rolls to 256,088 with him. Caption: *TWO HUNDRED AND FIFTY-SIX THOUSAND AND EIGHTY-EIGHT OF THEM.*
- **b05** Pride, at robot strength (barely any).

## C. LIVE FROM...  (24.375-39.375 s, bars 14-21)

| id | at | fit | who | line | heard as | reuse |
|---|---|---|---|---|---|---|
| c00 | 24.50 | 1.4 | **BOLT** | We go live to the Mayor. | studio (dry, close) |  |
| c01 | 26.00 | 2.5 | **MAYOR** | [indignant] The council is furious. [beat] I am the council. | remote (phone line) | mayor_intro_3 |
| c02 | 28.60 | 2.3 | **TILLY** | Never seen beets come up like this. [dry] Good for business. | remote (phone line) | tilly_intro_2 |
| c03 | 31.00 | 2.3 | **TRIX** | [excited] It didn't explode! It... over-sparkled. | remote (phone line) | trix_intro_2 |
| c04 | 33.40 | 2.8 | **PROF** | [excited] Robots! Drones! Over walls! Over water! Over regulations! | remote (phone line) | prof_drone_0 |
| c05 | 36.40 | 1.9 | **MOTHER MANDRAKE** | [whispers] ...closer, little root... closer... | remote (phone line) | mother_intro_0 |
| c06 | 38.45 | 1.0 | **MOTHER MANDRAKE** | [screams] AAAAAAAAAAAH! | remote (phone line) | mother_intro_1 |

- **c00** The newsreader handing over. Quick.
- **c01** Pompous, then a smaller, prouder "I am the council". Lower-third: MAYOR PARSNIP PUDDLEWORTH · LIVE FROM TOWN HALL.
- **c02** Unimpressed shopkeeper. The second sentence is the smile. LIVE FROM THE SHED.
- **c03** Too fast, too close to the mic, a hard-hat bump. LIVE FROM THE SUBSTATION.
- **c04** Escalating; "regulations" is a little squeak. LIVE FROM THE LAB, TURBINE RIDGE.
- **c05** A breathy whisper right on the mic. The picture creeps in on her face. LIVE FROM SOGGY BOTTOM BOG.
- **c06** A huge screech that clips the line: the signal blows out, the meter pins and the cut tears into the SURGE on 39.375. Caption: *AAAAAAAAAAAH!*

## D. SURGE  (39.375-58.125 s, bars 22-31)

| id | at | fit | who | line | heard as | reuse |
|---|---|---|---|---|---|---|
| d01 | 39.50 | 1.4 | **BOLT** | [flatly] Warning. Power surge. | studio (dry, close) |  |
| d02 | 41.10 | 1.0 | **BOLT** | Twenty tools. | studio (dry, close) |  |
| d03 | 42.30 | 2.5 | **TRIX** | [excited] It's a hoe! It's a lightning rod! It's a Zap Hoe! | remote (phone line) | trix_zaphoe_0 |
| d04 | 45.00 | 2.6 | **SVEN** | It is a jar with a tornado in it. [beat] Do not ask how. | remote (phone line) | sven_intro_3 |
| d05 | 47.70 | 2.2 | **CAPTAIN** | Nobody's ever boarded! [laughs] Use it on the beets! | remote (phone line) | captain_intro_5 |
| d06 | 50.00 | 2.3 | **BOLT** | Robots. Drones. [short pause] Some of them owe me money. | studio (dry, close) | radio_zone1_1 |
| d07 | 52.40 | 1.0 | **BOLT** | Twelve lands. | studio (dry, close) |  |
| d08 | 54.40 | 2.0 | **DUSTY** | [cackles] Gold in them thar hills! Red gold! | remote (phone line) | dusty_intro_0 |

- **d01** Alarm-flat. The SURGE ident slams on.
- **d02** A list item. No excitement at all.
- **d03** Building to "Zap Hoe" on the Zap Hoe chain shot. Each "it's" faster.
- **d04** Calm as a lake while a tornado eats a field (D08).
- **d05** Booming, delighted, over the Water Cannon.
- **d06** Over the robot column and the drones overhead. "Owe me money" slightly aggrieved.
- **d07** Then the 12-land run: one land a beat, 52.5 to 58.1.
- **d08** On the Borscht Canyon beat. Wheezy cackle at the top.

## E. THE STORM  (58.125-65.625 s, bars 32-35)

| id | at | fit | who | line | heard as | reuse |
|---|---|---|---|---|---|---|
| e01 | 58.30 | 2.7 | **BOLT** | To turn the lights back on: wake eight Thunder Stones... | studio (dry, close) |  |
| e02 | 61.10 | 2.0 | **BOLT** | ...and raise a bridge made of storm. | studio (dry, close) |  |
| e03 | 63.20 | 1.5 | **TRIX** | [whispers] Here it comes... here it comes... | remote (phone line) | cut_storm_bridge_0 |

- **e01** Slower, the score has dropped out to a pulse.
- **e02** The Storm Bridge rises on "storm".
- **e03** Held breath. Then the CRT collapse (64.7-65.6): silence but the power-down whine.

## F. POWER ON  (65.625-80.625 s, bars 36-43)

| id | at | fit | who | line | heard as | reuse |
|---|---|---|---|---|---|---|
| f01 | 66.00 | 4.6 | **BOLT** | Power level: one hundred percent. [short pause] One hundred and ten percent. [short pause] Please stand back. | on air (full band) | cut_ending_1 |
| f02 | 71.30 | 2.5 | **MAYOR** | [shouting] Ladies and gentlemen and vegetables of Beetsburg! | on air (full band) | cut_ending_2 |
| f03 | 74.10 | 3.6 | **DJ SHALLOT** | [excited] Beetsburg! Are you ready? [shouting] This is... the Electric Beetaloo! | on air (full band) | cut_ending_3 |
| f04 | 78.00 | 2.5 | **PROF** | [excited] Exactly one hundred and twenty-eight beets per minute! | on air (full band) | cut_ending_9 |

- **f01** Full-band now (no more phone line): Bolt with the power on. Still flat, slightly faster each time.
- **f02** Proclaiming from the steps. He has a speech. Nobody lets him finish it.
- **f03** DJ Shallot takes the broadcast over: hype-man, the drop's second hit lands on "Beetaloo".
- **f04** True: the score is 128 bpm. A nerd's triumph.

## G. SIGN-OFF  (80.625-90.000 s, bars 44-48)

| id | at | fit | who | line | heard as | reuse |
|---|---|---|---|---|---|---|
| g01 | 80.90 | 2.7 | **BOLT** | Quadrillion Beets Two. [short pause] Electric Beetaloo. | on air (full band) |  |
| g02 | 83.70 | 1.5 | **BOLT** | Out now. [short pause] Free. | on air (full band) |  |
| g03 | 85.30 | 1.5 | **TILLY** | [incredulous] Free? [beat] Unheard of. | remote (phone line) |  |
| g04 | 86.90 | 2.6 | **BOLT** | This has been Radio Beetsburg. [short pause] Go pull something. | studio (dry, close) |  |
| g05 | 89.80 | 3.0 | **BOLT** | [deadpan] ...Two hundred and fifty-six thousand... and eighty-nine. | studio (dry, close) | cut_post_credits_2 |

- **g01** Reading the card, with care, like a new word. Caption: *QUADRILLION BEETS 2: ELECTRIC BEETALOO.*
- **g02** Two facts.
- **g03** A shopkeeper offended by the price.
- **g04** The sign-off; the carrier drops after "something".
- **g05** The button, over the dead carrier after the music has gone: he has recounted. One more appeared. Caption: *TWO HUNDRED AND FIFTY-SIX THOUSAND AND EIGHTY-NINE.*

## Captions

Burnt into the lower band and written to the site's `.vtt` (Bolt in capitals, as in the game).

- `  1.20` THIS IS RADIO BEETSBURG. IF YOU CAN HEAR THIS... YOU HAVE ELECTRICITY.
- `  5.90` PLEASE SEND SOME.
- `  9.60` HERE IS THE NEWS. THREE NIGHTS AGO, THE BIG ZAP HIT THE BEETALOO.
- ` 13.70` EVERY VOLT IN THE GRID WENT INTO THE GROUND.
- ` 16.30` THE GROUND DID NOT KNOW WHAT TO DO WITH IT. SO IT GREW BEETS.
- ` 19.80` TWO HUNDRED AND FIFTY-SIX THOUSAND AND EIGHTY-EIGHT OF THEM.
- ` 22.90` I COUNTED THEM. TWICE.
- ` 24.50` WE GO LIVE TO THE MAYOR.
- ` 26.00` The council is furious. I am the council.
- ` 28.60` Never seen beets come up like this. Good for business.
- ` 31.00` It didn't explode! It... over-sparkled.
- ` 33.40` Robots! Drones! Over walls! Over water! Over regulations!
- ` 36.40` ...closer, little root... closer...
- ` 38.45` AAAAAAAAAAAH!
- ` 39.50` WARNING. POWER SURGE.
- ` 41.10` TWENTY TOOLS.
- ` 42.30` It's a hoe! It's a lightning rod! It's a Zap Hoe!
- ` 45.00` It is a jar with a tornado in it. Do not ask how.
- ` 47.70` Nobody's ever boarded! Use it on the beets!
- ` 50.00` ROBOTS. DRONES. SOME OF THEM OWE ME MONEY.
- ` 52.40` TWELVE LANDS.
- ` 54.40` Gold in them thar hills! Red gold!
- ` 58.30` TO TURN THE LIGHTS BACK ON: WAKE EIGHT THUNDER STONES...
- ` 61.10` ...AND RAISE A BRIDGE MADE OF STORM.
- ` 63.20` Here it comes... here it comes...
- ` 66.00` POWER LEVEL: ONE HUNDRED PERCENT. ONE HUNDRED AND TEN PERCENT. PLEASE STAND BACK.
- ` 71.30` Ladies and gentlemen and vegetables of Beetsburg!
- ` 74.10` Beetsburg! Are you ready? This is... the Electric Beetaloo!
- ` 78.00` Exactly one hundred and twenty-eight beets per minute!
- ` 80.90` QUADRILLION BEETS 2: ELECTRIC BEETALOO.
- ` 83.70` OUT NOW. FREE.
- ` 85.30` Free? Unheard of.
- ` 86.90` THIS HAS BEEN RADIO BEETSBURG. GO PULL SOMETHING.
- ` 89.80` TWO HUNDRED AND FIFTY-SIX THOUSAND AND EIGHTY-NINE.
