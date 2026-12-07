"""Writes design/dialogue.json: every line in the game. Edit the words here, then run
   python3 design/src/dialogue.py
The game reads a copy at game/Assets/Resources/Story/dialogue.json (BeetsBuild copies it).

Conditions ("when") are all required: flag:X, !flag:X, gate:N (gate into zone N open), !gate:N, zone:N (player is in
zone N), step>=N, step<N, stones>=N, pylons>=N, has:Tool, !has:Tool, bobbles>=N, coins>=N, done:N (zone N cleared),
seen:ID (that talk has played), !seen:ID.
A talk with "once" plays one time. "set" adds flags when it ends. "give" hands over a tool, key or item.
Radio calls fire on game events ("on"), at most once each unless "repeat" is set.
"""
import json, os

S = {  # speaker: name, colour, ElevenLabs voice direction lives in audio.json
    'bolt': ('Bolt', '#7fe3ff'), 'trix': ('Trix Volt', '#ffd23f'), 'mayor': ('Mayor Puddleworth', '#f4e9c8'),
    'tilly': ('Tilly Turnip', '#e7b3ff'), 'prof': ('Professor Kohlrabi', '#b6f27a'), 'mother': ('Mother Mandrake', '#9ccf6a'),
    'captain': ('Captain Redbeard', '#ff6b6b'), 'sven': ('Sven Swede', '#c9e6ff'), 'dusty': ('Dusty Rhubarb', '#ff9f6b'),
    'dj': ('DJ Shallot', '#ff7fd8'), 'you': ('You', '#ffffff'), 'town': ('Townsfolk', '#dddddd'),
}

def L(*pairs):
    """L('bolt', 'text', 'mayor', 'text') -> list of [speaker, text]"""
    return [[pairs[i], pairs[i + 1]] for i in range(0, len(pairs), 2)]

talks = []
def talk(id, npc, when, lines, once=True, set=(), give=None):
    talks.append(dict(id=id, npc=npc, when=list(when), once=once, set=list(set), give=give, lines=lines))

# ------------------------------------------------------------------------------------------------- Bolt (in person)
talk('bolt_hub', 'bolt', ['gate:0'], L(
    'bolt', 'WELCOME TO BEETSBURG. POPULATION: SEVERAL. ELECTRICITY: NONE.',
    'bolt', 'THE BIG ZAP HIT THE BEETALOO THREE NIGHTS AGO. EVERY VOLT IN THE GRID WENT INTO THE GROUND.',
    'bolt', 'THE GROUND DID NOT KNOW WHAT TO DO WITH IT. SO IT GREW BEETS. TWO HUNDRED AND FIFTY-SIX THOUSAND OF THEM.',
    'bolt', 'I HAVE ALREADY COUNTED THEM. TWICE. THE SECOND TIME WAS FOR FUN.',
    'bolt', 'TALK TO THE MAYOR. HE IS THE TALL PALE ONE SHOUTING AT A LAMP POST.'), set=['met_bolt'])
talk('bolt_stones', 'bolt', ['flag:met_mother', 'stones>=1'], L(
    'bolt', 'THE THUNDER STONES ARE HUMMING. I CAN FEEL IT IN MY BOLTS. ALL OF THEM.',
    'bolt', 'HERE. TAKE THIS. IT IS A BOOM BOX. IT WAS FOR MY BIRTHDAY. I DO NOT HAVE A BIRTHDAY.',
    'bolt', 'PRESS THE BIG BUTTON IN A FIELD. THE BASS WILL DO THE REST.'), give='BoomBox')
talk('bolt_end', 'bolt', ['flag:finished'], L(
    'bolt', 'THE LIGHTS ARE ON. THE BEETS ARE SOLD. THE MAYOR IS TAKING CREDIT.',
    'bolt', 'EVERYTHING IS EXACTLY AS IT SHOULD BE. THANK YOU, BEET IN BOOTS.'), once=False)
talk('bolt_idle', 'bolt', [], L('bolt', 'I AM CHARGING. PLEASE DO NOT LICK THE DOCK.'), once=False)

# ------------------------------------------------------------------------------------------------- Mayor
talk('mayor_intro', 'mayor', [], L(
    'mayor', 'Ah! A visitor! Welcome, welcome, to Beetsburg, jewel of the coast, pride of the... it is very dark, isn\'t it.',
    'mayor', 'Mayor Parsnip Puddleworth. Third term. Unopposed. Mostly because the other candidate was a cabbage.',
    'mayor', 'You\'ll have heard about the Big Zap. Lightning! On the Beetaloo! On my watch! Well. On my nap.',
    'mayor', 'No power, no money, and beets coming up through the cobbles. The council is furious. I am the council.',
    'you', '...',
    'mayor', 'Exactly my thoughts. You! Strong boots. Honest face. Mostly root. You\'ll pull them up, sell them, and save the town.',
    'mayor', 'Tilly at the Shed will sort you out with tools. Tell her I sent you. Actually, don\'t. She\'ll charge you double.'),
    set=['met_mayor'])
talk('mayor_bobbles', 'mayor', ['flag:met_mayor', '!flag:mayor_bobble_ask'], L(
    'mayor', 'Oh, and one small civic matter. My bobbleheads. Thirty of them. Hand-painted. Irreplaceable.',
    'mayor', 'The Big Zap blew them clean off the shelves and all over the island. If you find any, bring them here.',
    'mayor', 'They\'re of great cultural importance. Also one of them is me, and it\'s my best side.'), set=['mayor_bobble_ask'])
talk('mayor_bobbles_10', 'mayor', ['bobbles>=10', '!flag:mayor_b10'], L(
    'mayor', 'Ten bobbleheads! The shelf is nodding again! Do you hear that? That is the sound of civic pride.',
    'mayor', 'Here. From the town treasury. It\'s mostly buttons, but some of them are coins.'), set=['mayor_b10'], give='coins:500')
talk('mayor_bobbles_20', 'mayor', ['bobbles>=20', '!flag:mayor_b20'], L(
    'mayor', 'Twenty! I have organised them by importance. Mine is at the top. Then a gap. Then everyone else.'), set=['mayor_b20'], give='coins:5000')
talk('mayor_bobbles_30', 'mayor', ['bobbles>=30', '!flag:mayor_b30'], L(
    'mayor', 'All thirty. The complete collection. I... I may need a moment. Could you hold my sash.',
    'mayor', 'The council has voted to erect a golden statue in the square, in honour of... well. Me, obviously.',
    'mayor', '...The council has been informed that this would be wrong. The statue will be of you. The council is sulking.'),
    set=['mayor_b30', 'statue'], give='coins:50000')
talk('mayor_lands', 'mayor', ['flag:met_mother', 'stones>=1', 'stones<4', '!flag:mayor_lands'], L(
    'mayor', 'The Thunder Stones! Town legend says each one stands for a land. Eight stones, eight lands. Everyone represented.',
    'mayor', 'A fine civic principle. I invented it. Well. The stones did. But I have always agreed with them.'), set=['mayor_lands'])
talk('mayor_stones', 'mayor', ['stones>=4', '!flag:mayor_stones'], L(
    'mayor', 'Those old stones in the square have started glowing. Is that... is that safe? Should we... ban it?',
    'mayor', 'No. No, I shall allow it. Make a note. The Mayor allowed it.'), set=['mayor_stones'])
talk('mayor_bridge', 'mayor', ['flag:bridge', '!flag:finished'], L(
    'mayor', 'A bridge! Out of the sea! I\'ve declared it the Puddleworth Memorial Crossing. I\'m not dead. It\'s a pre-memorial.',
    'mayor', 'Off you go to Volt Island. Turn the Beetaloo back on. And if there\'s a ribbon to cut, wait for me.'), once=False)
talk('mayor_end', 'mayor', ['flag:finished'], L(
    'mayor', 'Did you see me dancing? The newspapers are calling it "a performance". I\'m choosing to take that well.'), once=False)
talk('mayor_idle', 'mayor', [], L(
    'mayor', 'Keep up the good work! Whatever it is you\'re doing. I\'ll be here. Supervising.'), once=False)

# ------------------------------------------------------------------------------------------------- Tilly
talk('tilly_intro', 'tilly', [], L(
    'tilly', 'Shop\'s open. Wipe your boots. Actually, you\'re mostly boots. Wipe yourself.',
    'tilly', 'Tilly Turnip. I\'ve run the Shed for sixty-one years. I\'ve seen droughts, floods, the Great Slug Summer of \'79.',
    'tilly', 'Never seen beets come up like this, mind. Lightning in the soil. Unnatural. Good for business.',
    'tilly', 'Tools are on the wall. Prices are on the tools. No haggling, no credit, no robots on the counter.',
    'tilly', 'And the Prairie key\'s on the pedestal by the door. Opens the east gate. Don\'t lose it, I\'ve only got the one. Well. Nine.'),
    set=['met_tilly'])
talk('tilly_tractor', 'tilly', ['has:Tractor', '!flag:tilly_tractor'], L(
    'tilly', 'You bought the tractor. Course you did. Mind the fence posts. And the Mayor. Mostly the fence posts.'), set=['tilly_tractor'])
talk('tilly_seeds', 'tilly', ['flag:seed1', '!flag:tilly_seeds'], L(
    'tilly', 'Golden seed, is it? Plant it in the Allotments. Water it with patience. Comes up gold every sunrise.',
    'tilly', 'My grandmother had one. Bought the Shed with it. Then the roof. Then a second roof, for the first roof.'), set=['tilly_seeds'])
talk('tilly_jukebox', 'tilly', ['flag:tape1', '!flag:tilly_tapes'], L(
    'tilly', 'Found a tape? Pop it in the jukebox. It\'s been playing the same polka since nineteen sixty-two.',
    'tilly', 'I like the polka. But I\'d like it a lot more if it stopped.'), set=['tilly_tapes'])
talk('tilly_idle', 'tilly', [], L('tilly', 'Buying or browsing? Browsing\'s free. For now.'), once=False)

# ------------------------------------------------------------------------------------------------- Trix
talk('trix_intro', 'trix', [], L(
    'trix', 'Oh! Hi! Sorry! Don\'t touch that! Or that! That one\'s fine. Actually no, don\'t touch that either.',
    'trix', 'Trix Volt, Beetsburg Electric. Well, I am Beetsburg Electric. The rest of the team quit when the Beetaloo exploded.',
    'trix', 'It didn\'t explode! It... over-sparkled. Every volt went into the ground and now the ground\'s full of beets.',
    'trix', 'Here\'s the plan. The eight Thunder Stones in the square used to hold the storm. If we wake them, they\'ll pull a bridge up to Volt Island.',
    'trix', 'Then we light the pylons, flip the switch and boom! Electric Beetaloo! Nobody\'s seen one in a hundred years. It\'s gonna be amazing.',
    'trix', 'How do we wake them? No idea! Somebody in the Bog might know. Somebody old. Somebody... screamy.'), set=['met_trix'])
talk('trix_zaphoe', 'trix', ['gate:2', '!flag:trix_hoe'], L(
    'trix', 'You made it through the Prairie! I made you something. It\'s a hoe. It\'s also a lightning rod. It\'s a Zap Hoe!',
    'trix', 'Swing it at one beet and the spark jumps to the next one. And the next one. I haven\'t found the end yet.',
    'trix', 'It\'s perfectly safe. Mostly. Don\'t use it in the bath.'), set=['trix_hoe'], give='ZapHoe')
talk('trix_ridge', 'trix', ['zone:4'], L(
    'trix', 'Look at them go! Twelve turbines, and none of them are connected to anything! Isn\'t that beautiful? And useless?',
    'trix', 'The Professor\'s lab is just up the hill. He built the Beet Rail. And the robots. And a toaster that only does crumpets.'), once=True, set=['trix_ridge'])
talk('trix_volt', 'trix', ['zone:9', '!flag:finished'], L(
    'trix', 'This is it. The Beetaloo. Biggest power station on the coast. Shaped like a beet, because the town voted.',
    'trix', 'Four pylons. Four Mandrakes, and the island wakes them for you while you clear it. Every field cleared, so the roots stop draining the grid. Then the big lever.',
    'trix', 'I\'ve got goosebumps. I didn\'t know beets could get goosebumps. That might be the static.'), set=['trix_volt'])
talk('trix_lever', 'trix', ['pylons>=4', 'done:9', '!flag:finished'], L(
    'trix', 'Everything\'s green. Everything\'s humming. Everything\'s... ready. You do it. You earned it.',
    'trix', 'Pull the lever!'), once=False)
talk('trix_idle', 'trix', [], L('trix', 'If you see any loose wires, don\'t lick them. I learned that the hard way. Twice.'), once=False)

# ------------------------------------------------------------------------------------------------- Professor
talk('prof_intro', 'prof', [], L(
    'prof', 'Visitor! Visitor! Come in, mind the coils, mind the other coils, mind the coil that looks like a cat. It is a cat.',
    'prof', 'Professor Augustus Kohlrabi. Inventor of the Beet Rail, the robot Plucker, and the self-buttering crumpet.',
    'prof', 'You! You\'re the beet from the island! The one in the boots! Fascinating. May I scan you? No? Later. I\'ll ask later.',
    'prof', 'Bring me Volt Cells. Little batteries, the Big Zap scattered them everywhere. I\'ll turn them into robot parts.'), set=['met_prof'])
talk('prof_magnet', 'prof', ['flag:met_prof', 'flag:fixed_all_types', '!has:Magnet'], L(
    'prof', 'You\'ve fixed a Plucker, a Collector and a Hauler! The full set! For science, a reward. A magnet. A very big magnet.',
    'prof', 'Hold it up and every loose beet and coin comes running. Do not hold it near the toaster.'), give='Magnet')
talk('prof_drone', 'prof', ['voltcells>=10', '!flag:prof_drone'], L(
    'prof', 'Ten Volt Cells! Enough for a Drone! A robot that flies! Over walls! Over water! Over regulations!',
    'prof', 'Fix one anywhere on the Ridge or beyond, and it\'ll collect beets from places wheels can\'t reach.'), set=['prof_drone', 'drones'], give='volt:10')
talk('prof_idle', 'prof', [], L('prof', 'Have you ever wondered why beets are red? I have. For forty years. It\'s beetroot. Next question.'), once=False)

# ------------------------------------------------------------------------------------------------- Mother Mandrake
talk('mother_intro', 'mother', [], L(
    'mother', '...closer, little root... closer... closer...',
    'mother', 'AAAAAAAAAAAAAAAAAAH!',
    'mother', '...sorry. Force of habit. We mandrakes scream when we\'re pulled. Also when we\'re greeted. Also on Tuesdays.',
    'mother', 'You seek the Thunder Stones. Eight stones, older than the town, older than the Bog, older than Tilly.',
    'mother', 'They sleep. Each one watches over a land of its own, and wants a mandrake from that soil. Dig deep enough in a land and my child there will wake. They won\'t mind.',
    'mother', 'Well. They\'ll scream. But they won\'t mind.'), set=['met_mother'])
talk('mother_lands', 'mother', ['flag:met_mother', 'stones>=1', 'stones<4'], L(
    'mother', '...one stone hums... the other lands still sleep... the wind, the sand, the snow, the soup, the deep dark...',
    'mother', '...my children are waiting in every one of them... go on, little root... dig...'))
talk('mother_progress', 'mother', ['flag:met_mother', 'stones>=4', 'stones<8'], L(
    'mother', '...half the stones are humming... I can hear them in my roots... and in my teeth... I don\'t have teeth...'), once=False)
talk('mother_bridge', 'mother', ['flag:bridge'], L(
    'mother', 'The bridge has risen. The storm remembers. Go, little root. And when the lights come on...',
    'mother', '...DANCE.'), once=False)
talk('mother_idle', 'mother', [], L('mother', '...bring me a mandrake... or a biscuit... I am not fussy...'), once=False)

# ------------------------------------------------------------------------------------------------- Captain
talk('captain_intro', 'captain', [], L(
    'captain', 'AVAST! Who goes there? Speak, landlubber! Or... root-lubber! Ha! Ha! I\'ve been saving that one.',
    'captain', 'Captain Radish Redbeard, terror of the seven seas! Well. Terror of this beach. Well. Mild concern of this beach.',
    'captain', 'The Big Zap blew my ship onto the docks. She\'s fine. She\'s just... on the docks now. Lives here.',
    'captain', 'I\'ve a treasure map, matey! Three X\'s! Can\'t read it. Never learned. Not much call for reading on the high seas.',
    'captain', 'You find those X\'s, dig \'em up, and you can keep what\'s in \'em. I\'ll keep the satisfaction. And half.',
    'captain', 'Take this water cannon. It was for repelling boarders. Nobody\'s ever boarded. Use it on the beets.'),
    set=['met_captain'], give='WaterCannon')
talk('captain_done', 'captain', ['flag:treasure3', '!flag:captain_done'], L(
    'captain', 'All three! Ye found all three! I\'d weep, but pirates don\'t weep. We leak. Briefly. From the eyes.',
    'captain', 'Here\'s a secret for ye: there\'s a cove behind the waterfall. Smugglers used it. I was a smuggler. Of pickles.'),
    set=['captain_done'], give='coins:20000')
talk('captain_idle', 'captain', [], L('captain', 'Yo ho ho and a bottle of... beet juice. It\'s non-alcoholic. I\'m driving. The ship. Eventually.'), once=False)

# ------------------------------------------------------------------------------------------------- Sven
talk('sven_intro', 'sven', [], L(
    'sven', 'Hej. You are cold? No. This is not cold. In Swedeland, this is the beach.',
    'sven', 'I am Sven. A swede. Some people say rutabaga. Those people, I do not invite to dinner.',
    'sven', 'The Big Zap made my goats run up the mountain. Three goats. Very stubborn. Like me. Push them home and I will give you my jar.',
    'sven', 'It is a jar with a tornado in it. Do not ask how. I caught it with my hands. It was a long winter.'), set=['met_sven'])
talk('sven_goats', 'sven', ['flag:goat3', '!has:TornadoJar'], L(
    'sven', 'All three goats. You are a good herder. The goats say thank you. They do not. Goats say nothing. But I can tell.',
    'sven', 'Take the jar. Uncork it in a field. Stand back. Do not uncork it indoors.'), give='TornadoJar')
talk('sven_idle', 'sven', [], L('sven', 'The snow is quiet today. Quiet is good. Quiet is a kind of music. The goats disagree.'), once=False)

# ------------------------------------------------------------------------------------------------- Dusty
talk('dusty_intro', 'dusty', [], L(
    'dusty', 'Hee hee! Gold! Gold in them thar hills! Red gold! Juicy gold! Gold you can pickle!',
    'dusty', 'Dusty Rhubarb, prospector. Forty years I been diggin\' this canyon. Found nothin\'. Then the Big Zap, and now? Beets! Everywhere!',
    'dusty', 'They ain\'t gold. I know they ain\'t gold. But they sell like gold, and that\'s the same thing, ain\'t it?',
    'dusty', 'Here, take my lasso. Rope a row of \'em and yank! Works on Mandrakes too, if they ain\'t lookin\'.',
    'dusty', 'Now, there\'s a GIANT one up on the big mesa. Size of a wagon. You pull that up for me, I\'ll die happy. Not today. Eventually.'),
    set=['met_dusty'], give='Lasso')
talk('dusty_giant', 'dusty', ['flag:giant', '!flag:dusty_giant'], L(
    'dusty', 'Is that... is that IT? The big \'un? Lemme see... it\'s a beet. It\'s a very big beet.',
    'dusty', 'Forty years. Forty years for a beet. ...Best forty years of my life! Hee hee! Take this, partner!'), set=['dusty_giant'], give='coins:40000')
talk('dusty_idle', 'dusty', [], L('dusty', 'Watch them geysers, partner. They\'ll launch ya clean into next Tuesday. Then you gotta walk back.'), once=False)

# ------------------------------------------------------------------------------------------------- DJ
talk('dj_idle', 'dj', [], L('dj', 'This one goes out to the beet in boots. Make some noooise!'), once=False)


# ================================================================================================ barks: once an NPC has
# nothing new to say, talking to them plays one of these at random (after their *_idle line has played once)
barks = {
    'bolt': ['MY BATTERY IS AT NINETY-NINE PERCENT. I AM WORRIED ABOUT THE OTHER ONE PERCENT.',
             'I HAVE BEEN COUNTING THE COBBLES. THERE ARE FOUR THOUSAND AND TWELVE. ONE IS LOOSE. I WILL NOT SAY WHICH.',
             'THE MAYOR ASKED ME TO CALL HIM "YOUR WORSHIP". I CALL HIM "MAYOR". HE CALLS ME "THE TOASTER". IT IS A STALEMATE.',
             'DID YOU KNOW BEETS ARE EIGHTY-SEVEN PERCENT WATER? YOU ARE EIGHTY-SEVEN PERCENT WATER. AND THIRTEEN PERCENT BOOTS.',
             'I ONCE PULLED UP A BEET THAT WAS WEARING BOOTS. IT WAS YOU. I THINK ABOUT IT A LOT.'],
    'mayor': ['Have you met my moustache? It\'s new. Grew it for the re-election. There\'s no election. Just in case.',
              'The council meets at noon. And at one. And whenever I fancy a biscuit.',
              'I\'ve written a speech for when the lights come back on. It\'s forty pages. The first ten are about me.',
              'If anyone asks, I was very brave during the Big Zap. Very brave. Under a table. Bravely.'],
    'tilly': ['The pitchfork\'s a classic. Never goes out of style. Unlike the Mayor\'s hat.',
              'Sixty-one years and nobody\'s ever returned anything. That\'s because I don\'t do returns.',
              'You\'ve got good hands for a beet. Well. Leaves. Whatever those are.',
              'The rake hit you, didn\'t it? It always does the first time. Builds character.'],
    'trix': ['Fun fact: a lightning bolt is five times hotter than the sun! Not-fun fact: I\'ve been hit by four.',
             'I can wire a house in ten minutes. Rewire it in twenty. Unwire it in two. That last one\'s by accident.',
             'One day I\'m going to build a beet that glows in the dark. Oh wait. The Big Zap did that. Rude.',
             'When the Beetaloo comes on, the whole island lights up in a wave! Like a stadium! Of beets!'],
    'prof': ['I once built a robot that could peel a potato in two seconds. It peeled the potato. Then the table.',
             'The Beet Rail runs on beet juice! Well, it would, if anyone would stop drinking the fuel.',
             'Volt Cells, Volt Cells! Do bring me more. I promise to only use them for science. And crumpets.',
             'My cat is a coil. My coil is a cat. I have stopped trying to tell them apart.'],
    'mother': ['...the soil remembers everything... especially where you dropped your crisps...',
               '...I was pulled once... long ago... I screamed for nine days... it was very cathartic...',
               '...the willow and I have been friends for three hundred years... she never talks back... perfect...',
               '...AAAAAH!... no, it\'s fine, I saw a frog.'],
    'captain': ['A pirate\'s life for me! Mostly sitting. On a beach. With pickles.',
                'Me parrot flew off in the Big Zap. Well. It was a seagull. Well. It was a bag on a stick. I miss it.',
                'Never trust a turnip with an eyepatch! Unless it\'s me cousin Terry. Never trust him either.',
                'The sea is calling me! It\'s saying... "please get your ship off the docks."'],
    'sven': ['In Swedeland we have a saying: a cold beet is a happy beet. It does not rhyme in Swedish either.',
             'The goats send their regards. They sent them by headbutt.',
             'I climbed this mountain eleven times. Twelve, if you count the time I fell down it.',
             'The northern lights are lovely here at night. Also the southern lights. Also the Beetaloo, soon.'],
    'dusty': ['Forty years in this canyon. Forty years! Feels like forty-one. Might be forty-one.',
              'Don\'t eat the purple cactus. Or the green one. Just don\'t eat the cacti, partner.',
              'Them geysers go off every couple minutes. Like clockwork. Like hot, wet, angry clockwork.',
              'I once found a gold nugget. Turned out to be a beet. Sold it anyway. Hee hee!'],
    'dj': ['Keep it locked to Radio Beetaloo! All beets, all night!', 'Put your leaves in the air!'],
}

# ================================================================================================ radio
radio = []
def call(on, *lines, who='bolt', repeat=False, when=()):
    radio.append(dict(on=on, when=list(when), repeat=repeat, lines=[[who, l] if isinstance(l, str) else l for l in lines]))

call('first_sale', 'COINS DETECTED. YOU ARE NOW THE RICHEST BEET IN THE ALLOTMENTS. YOU ARE ALSO THE ONLY BEET IN THE ALLOTMENTS.',
     'PRESS TAB TO SPEND THEM. SPENDING IS LIKE SAVING, BUT FASTER.')
call('first_upgrade', 'UPGRADE INSTALLED. YOUR HANDS ARE NOW TWELVE PERCENT MORE HANDS.')
call('bag_full', 'YOUR BAG IS FULL. THIS IS A GOOD PROBLEM. TAKE IT TO A CHUTE.')
call('allotments_done', 'THE ALLOTMENTS ARE CLEAR. THE GARDEN KEY IS GLOWING. I AM ALSO GLOWING, BUT THAT IS A FAULT.')
call('zone1', 'THIS IS THE SUGARBEET PRAIRIE. IT IS VERY FLAT. I LIKE FLAT. MY WHEELS LIKE FLAT.', 'THERE ARE BROKEN ROBOTS HERE. FIX THEM. THEY ARE MY COUSINS. SOME OF THEM OWE ME MONEY.')
call('zone2', 'WOBBLY ORCHARD. THE TREES ARE CROOKED BECAUSE THE BEES ARE HEAVY. THAT IS A JOKE. I HAVE BEEN PRACTISING.')
call('zone3', 'SOGGY BOTTOM BOG. PLEASE DO NOT GET MY CHASSIS WET. YOU DO NOT HAVE A CHASSIS. CARRY ON.', 'MOTHER MANDRAKE LIVES UNDER THE BIG WILLOW. SHE IS VERY OLD. AND VERY LOUD.')
call('zone4', 'TURBINE RIDGE. TWELVE TURBINES, ZERO WIRES. TRIX SAYS IT IS "A WORK IN PROGRESS". IT HAS BEEN IN PROGRESS SINCE BEFORE I WAS BOLTED.')
call('zone5', 'BRINE BEACH. SAND IN ALL DIRECTIONS. ALSO PICKLES. I DO NOT KNOW WHY THERE ARE PICKLES.', ['captain', 'BECAUSE OF ME, THAT\'S WHY! HAR!'])
call('zone6', 'FROSTBEET PEAKS. THE BEETS HERE ARE COLD AND CRUNCHY. LIKE ME, IN WINTER.')
call('zone7', 'BORSCHT CANYON. IT IS VERY RED. IT IS VERY HOT. IT SMELLS LIKE SOUP.')
call('zone8', 'THE UNDERROOT. RADIO SIGNAL IS WEAK. IF I STOP TALKING IT IS NOT BECAUSE I AM SULKING.', 'I AM A LITTLE BIT SULKING.')
call('zone9', 'VOLT ISLAND. THE BEETALOO. I HAVE NEVER BEEN THIS CLOSE. MY ANTENNA IS STANDING UP. IT IS ALWAYS STANDING UP. BUT MORE.')
call('zone10', 'A SECRET COVE. NOBODY TOLD ME. I AM HURT. I AM ALSO TAKING NOTES.')
call('zone11', 'YOU ARE AT THE TOP OF THE ISLAND. THE VIEW IS EXCELLENT. I CAN SEE MY DOCK FROM HERE. IT LOOKS LIKE A DOCK.')
call('gate_open', 'GATE OPEN. NEW BEETS DETECTED. MANY NEW BEETS. MY COUNTER HAS RUN OUT OF ZEROS.', repeat=False)
call('robot_fixed', 'YOU FIXED A ROBOT. IT SAYS THANK YOU IN BINARY. IT IS VERY LONG. I WILL SUMMARISE: THANK YOU.')
call('robot_angry', 'THAT ROBOT IS ANGRY. YOU STOOD ON ITS FIELD. ROBOTS ARE VERY PROTECTIVE OF THEIR FIELDS. AND THEIR FEELINGS.')
call('crate', 'A CRATE. PICK IT UP AND THROW IT IN A CHUTE. OR THROW IT AT A TARGET. OR AT THE MAYOR. I DID NOT SAY THAT.')
call('boom', 'BOOM BEET. PULL THE FUSE OR RUN. I RECOMMEND THE OPPOSITE OF WHAT YOU ARE DOING.')
call('mandrake_spawn', 'SOMETHING SCREAMED IN THAT FIELD. IT IS A MANDRAKE. CHASE IT UNTIL IT IS TIRED, THEN GRAB IT.')
call('mandrake_caught', 'YOU CAUGHT A MANDRAKE. IT IS SCREAMING. THIS IS NORMAL. TAKE IT TO THE THUNDER STONE FOR ITS LAND. THE STONE WILL KNOW. STONES KNOW THINGS.')
call('stone1', 'THE FIRST THUNDER STONE IS AWAKE. I HAVE NEVER SEEN A STONE WAKE UP BEFORE. IT SEEMED GRUMPY.', 'COME TO THE DOCK. I HAVE A PRESENT FOR YOU.')
call('stone2', 'TWO STONES AWAKE. EACH ONE FACES A DIFFERENT LAND. I HAVE CHECKED. I HAVE A MAP. THE MAP ALSO HAS A MAP.')
call('stone4', 'FOUR STONES AWAKE. HALFWAY. THE SKY OVER THE SQUARE KEEPS RUMBLING. THE MAYOR KEEPS HIDING UNDER A BENCH.')
call('stone7', 'SEVEN STONES. ONE MORE. EVERY HAIR ON MY BODY IS STANDING UP. I DO NOT HAVE HAIR. IT IS VERY STRANGE.')
call('bridge', ['trix', 'IT\'S UP! THE STORM BRIDGE IS UP! Volt Island, here we come! Well. Here YOU come. I\'ll meet you there. I know a shortcut. It\'s a boat.'])
call('pylon1', ['trix', 'One pylon down! Three to go! Can you hear that hum? That\'s the sound of history! Or a fridge.'])
call('pylon3', ['trix', 'Three! One more! I\'ve already started the countdown! It\'s at a thousand! Sorry. Nine hundred and ninety-nine.'])
call('pylon4', ['trix', 'All four! Now clear the island\'s fields and meet me at the big lever!'])
call('night', 'THE SUN HAS GONE DOWN. THE BEETS GLOW A LITTLE AT NIGHT. THAT IS THE ELECTRICITY. PLEASE DO NOT EAT THEM RAW.')
call('storm', 'A STORM IS COMING. LIGHTNING SHAKES BEETS LOOSE. STAY AWAY FROM TALL THINGS. YOU ARE NOT TALL. YOU ARE FINE.')
call('golden', 'GOLDEN BEET. WORTH ONE HUNDRED NORMAL BEETS. DO NOT TELL DUSTY. HE WILL CRY.')
call('juicebox', 'JUICE BOX. IT HAS A STRAW. THE STRAW IS THE IMPORTANT PART. DRINK IT.')
call('bobble1', 'A BOBBLEHEAD. THE MAYOR WILL WANT IT. IT IS NODDING. I THINK IT AGREES WITH ME.')
call('postcard1', 'A POSTCARD. WRITTEN DURING THE BIG ZAP. CHECK YOUR SCRAPBOOK. SOME OF THEM ARE CLUES. SOME ARE JUST RUDE.')
call('tape1', 'A CASSETTE TAPE. ANCIENT TECHNOLOGY. LIKE ME. TAKE IT TO THE JUKEBOX IN THE SHED.')
call('seed1', 'A GOLDEN SEED. PLANT IT IN THE ALLOTMENTS. TILLY KNOWS ABOUT SEEDS. TILLY KNOWS ABOUT EVERYTHING. TILLY FRIGHTENS ME.')
call('voltcell1', 'A VOLT CELL. THE PROFESSOR COLLECTS THESE. HE ALSO COLLECTS CATS. ONE OF THEM IS A COIL.')
call('lift_fixed', 'THE MINE LIFT IS FIXED. IT GOES DOWN TO THE UNDERROOT. DOWN IS THE ONLY DIRECTION IT KNOWS. THEN UP. TWO DIRECTIONS.')
call('tractor', 'YOU BOUGHT A TRACTOR. IT GOES VROOM. I HAVE ALWAYS WANTED TO GO VROOM.')
call('new_tool', 'NEW TOOL. PRESS THE NUMBER KEYS OR SCROLL TO SWAP. EACH TOOL IS GOOD AT SOMETHING. LIKE ROBOTS. LIKE ME. I AM GOOD AT TALKING.', repeat=False)
call('coins_1k', 'ONE THOUSAND COINS. YOU ARE OFFICIALLY A BUSINESS. I HAVE REGISTERED YOU. YOUR NAME IS "BEET IN BOOTS LIMITED".')
call('coins_100k', 'ONE HUNDRED THOUSAND COINS. THE MAYOR HAS ASKED IF YOU WOULD LIKE TO "INVEST IN A STATUE". I SAID NO ON YOUR BEHALF.')
call('coins_1m', 'ONE MILLION COINS. MY DISPLAY CANNOT SHOW THIS MANY DIGITS. IT IS SHOWING A SMILEY FACE INSTEAD.')
call('idle', 'ARE YOU STILL THERE? I AM STILL HERE. I AM ALWAYS HERE. THAT IS NOT A THREAT. IT IS A FEATURE.', repeat=True)
call('field_done', 'FIELD CLEARED. EXCELLENT PULLING.', repeat=True)
call('field_done', 'ANOTHER FIELD. THE SOIL IS GRATEFUL. THE SOIL IS ALWAYS GRATEFUL. IT IS SOIL.', repeat=True)
call('field_done', 'CLEARED. I HAVE ADDED A TALLY MARK TO MY CHASSIS. I AM RUNNING OUT OF CHASSIS.', repeat=True)
call('field_done', 'FIELD DONE. IF BEETS COULD CLAP THEY WOULD CLAP. THEY CANNOT. THEY ARE BEETS.', repeat=True)

# ================================================================================================ cutscenes
cut = {
    'arrival': L(
        'bolt', 'ATTENTION. THE BEET EXPRESS IS NOW ARRIVING AT: THE ALLOTMENTS.',
        'bolt', 'THE BEET EXPRESS IS NOW ARRIVING... FASTER THAN EXPECTED.',
        'bolt', 'THE BEET EXPRESS HAS ARRIVED.',
        'bolt', 'HELLO AGAIN, BEET IN BOOTS. IT IS ME. BOLT. I PULLED YOU UP. YOU ARE WELCOME.',
        'bolt', 'THERE IS A SMALL PROBLEM ON THE MAINLAND. THERE ARE TWO HUNDRED AND FIFTY-SIX THOUSAND SMALL PROBLEMS.',
        'bolt', 'THEY ARE BEETS. START WITH THESE ONES.'),
    'town_reveal': L(
        'bolt', 'THAT IS BEETSBURG. IT IS USUALLY BRIGHTER.',
        'bolt', 'AND THAT, ON THE HORIZON, IS THE BEETALOO. IT IS USUALLY ON.'),
    'stone_wake': L('mother', '...one more voice... joins the choir...'),
    'storm_bridge': L(
        'trix', 'Here it comes... here it comes...',
        'mayor', 'Is it supposed to be this loud?!',
        'trix', 'YES!',
        'bolt', 'LIGHTNING DETECTED. EIGHT TIMES. SIMULTANEOUSLY. I AM RECORDING THIS FOR MY SCRAPBOOK.',
        'trix', 'THE STORM BRIDGE! It\'s real! It\'s really real! Grandpa, you were right! Sort of! You said it was made of cheese!'),
    'ending': L(
        'trix', 'Three... two... one...',
        'bolt', 'POWER LEVEL: ONE HUNDRED PERCENT. ONE HUNDRED AND TEN PERCENT. ONE HUNDRED AND... PLEASE STAND BACK.',
        'mayor', 'Ladies and gentlemen and vegetables of Beetsburg! I give you... the Beetaloo!',
        'dj', 'Beetsburg! Are you ready? I said, are you READY? This is... the Electric Beetaloo!',
        'mother', 'AAAAAAAAAAAH! ...that was a happy one.',
        'captain', 'I haven\'t danced since the Pickle Riots of \'88! Har!',
        'sven', 'This is very loud. I am enjoying it quietly.',
        'dusty', 'Hee hee! Look at me go! I got the moves! I got the GOLD moves!',
        'tilly', 'Sixty-one years. Never seen anything like it. Still not giving you a discount.',
        'prof', 'Fascinating! The beat is exactly one hundred and twenty-eight beets per minute!',
        'bolt', 'BEET IN BOOTS. YOU DID IT. I AM PROUD OF YOU. I HAVE NEVER SAID THAT BEFORE. I WILL SAY IT AGAIN. I AM PROUD OF YOU.'),
    'post_credits': L(
        'bolt', 'FINAL COUNT: TWO HUNDRED AND FIFTY-SIX THOUSAND BEETS. ALL SOLD.',
        'bolt', '...',
        'bolt', 'TWO HUNDRED AND FIFTY-SIX THOUSAND AND ONE.',
        'mother', '...there are always more...'),
}

# ================================================================================================ gate lines (short, one per gate)
gates = {
    0: L('bolt', 'THE GARDEN GATE IS OPEN. BEETSBURG IS THROUGH HERE. MIND THE COBBLES. THEY ARE VERY OLD AND VERY ROUND.'),
    1: L('tilly', 'That\'s my key. Mind the gate on the way through, it sticks. Like the Mayor.'),
    2: L('bolt', 'ORCHARD GATE OPEN. THE BEES HAVE BEEN INFORMED. THE BEES DO NOT CARE.'),
    3: L('bolt', 'BOG GATE OPEN. IT SMELLS. I CANNOT SMELL. BUT I CAN TELL.'),
    4: L('trix', 'The Ridge! Turbines! Wind! Science! Okay I need to calm down. I\'m calm. I\'m CALM.'),
    5: L('captain', 'Ahoy! The beach is open! Wipe yer feet! Actually don\'t, it\'s a beach.'),
    6: L('sven', 'You have opened the pass. Bring a jumper. You do not have arms. Bring a jumper anyway.'),
    7: L('dusty', 'Hee hee! Come on in, partner! The canyon don\'t bite! The cacti do, mind.'),
}

# ================================================================================================ collectables
bobbles = ['Bolt', 'Trix', 'Mayor', 'Tilly', 'Professor', 'Mother Mandrake', 'Captain', 'Sven', 'Dusty', 'DJ Shallot',
           'Plucker', 'Collector', 'Hauler', 'Drone', 'Mandrake', 'Boom Beet', 'Scarecrow', 'Goat', 'Bee', 'Snowbeet',
           'Chef', 'Cactus', 'Pirate', 'Viking', 'Ninja', 'Wizard', 'Astronaut', 'King', 'Beet in Boots', 'Golden Beet']
postcards = [
    ('Greetings from Beetsburg!', 'Weather here is lovely. Apart from the lightning. And the beets. Wish you were here. - Aunt Chard'),
    ('Dear Mum', 'The Beetaloo went BANG and now my garden has 400 beets in it. I only planted one. Is that normal. - Kevin'),
    ('To the Council', 'I wish to complain about the lightning. Yours, the Mayor. P.S. I am the council. P.P.S. Noted.'),
    ('Wish you were here', 'Bog is lovely this time of year. Smells of eggs. Mother Mandrake screamed at me. 10/10. - Gourd'),
    ('Sorry about the fence', 'The goats did it. Then the lightning did it again. Then the goats. - Sven'),
    ('Lost: one ship', 'Last seen: the sea. Now seen: the docks. Answers to "Pickle Queen". - Capt. R.'),
    ('Postcard from the Orchard', 'The bees have unionised. They want better flowers. I\'ve offered them beets. Talks are ongoing.'),
    ('Do not open', 'Contains: a postcard. - The Post Office'),
    ('Greetings from the Ridge', 'Turbine number 7 is spinning backwards. Trix says this is "technically fine". - Prof. K'),
    ('Dear Diary', 'Today I found a beet shaped like the Mayor. I sold it. Felt good. - Dusty'),
    ('Holiday Snaps', 'Took a photo of the Beetaloo for you. Then it exploded. Photo attached. (It is just a cloud.)'),
    ('Peaks report', 'Snowed. Snowed again. A beet froze into a perfect cube. Sold it as modern art. - Sven'),
    ('Notice', 'The Beet Rail will resume service when the beets are off the tracks. The beets are not off the tracks.'),
    ('Hi from the Underroot', 'It is dark down here. Very dark. I am writing this by the glow of a mushroom. He says hi.'),
    ('Ahoy', 'Buried my best treasure. Forgot where. Drew a map. Forgot how to read. - Redbeard'),
    ('Canyon Weekly', 'A geyser launched Old Pete into the clouds on Tuesday. He landed on Thursday. In good spirits.'),
    ('Thank-you card', 'Thank you for the lovely robot. It pulled up my whole lawn. I did not have beets in my lawn. - Gran'),
    ('Wanted', 'A brave beet to turn the lights back on. Must have boots. - Trix (Beetsburg Electric, est. by me)'),
    ('From the Shed', 'The jukebox has played the polka 4,112 times since the storm. Send help. Send tapes. - Tilly'),
    ('Moon report', 'The moon looked very close last night. Bolt says it is "just the moon". Bolt has never seen the moon.'),
    ('Seaside rock', 'Bought a stick of rock from the Beach. It says BEETSBURG all the way through. Ate the B. Now it says EETSBURG.'),
    ('Storm warning', 'If the stones start glowing, stand well back. If they start singing, stand further back. - Mother M.'),
    ('PS', 'There is a cove behind the waterfall on the Beach. Nobody knows about it. Except you now. And whoever reads this.'),
    ('The Beetaloo', 'They say when it switches on, the whole island dances. They say that about a lot of things. This time it\'s true.'),
]
tapes = ['Electric Beetaloo (Title Theme)', 'Beetsburg by Day', 'Beetsburg by Night', 'Sugarbeet Prairie', 'Wobbly Orchard',
         'Soggy Bottom Bog', 'Turbine Ridge', 'Brine Beach', 'Frostbeet Peaks', 'Borscht Canyon', 'The Underroot', 'Volt Island',
         'The Storm Bridge', 'Electric Beetaloo (Party Mix)']

# ================================================================================================ tips (written, not voiced)
tips = [
    ('talk', 'People', 'Walk up to someone and press [E] to talk. Some of them have errands for you.'),
    ('rail', 'Beet Rail', 'Every area you have walked to gets a station. Press [E] on a platform to ride the train to any of them.'),
    ('night', 'Night', 'Beets glow faintly after dark. The robots keep working; the fountains do not.'),
    ('storm', 'Storms', 'Lightning knocks beets loose and leaves crackling pickups that refill the Zap Hoe and the Thunder Rod.'),
    ('juicebox', 'Juice Boxes', 'A floating power-up. Grab it for a short burst: giant, double bag, zap hands, overclock or coin rain.'),
    ('bobble', 'Bobbleheads', 'The Mayor lost 30. Each one you find goes on his shelves at town hall.'),
    ('postcard', 'Postcards', 'Read them in the Scrapbook from the pause menu. A few of them are clues.'),
    ('tape', 'Cassettes', 'Each tape is a song. Play them on the jukebox in the Shed.'),
    ('seed', 'Golden seeds', 'Plant them in the seed beds in the Allotments. Each grows a golden beet that pays every sunrise.'),
    ('voltcell', 'Volt Cells', 'The Professor on Turbine Ridge turns them into robot parts.'),
    ('buried', 'Buried treasure', 'A glinting X in the ground. Dig it up with the pitchfork, the scythe or the mole.'),
    ('stone', 'Thunder Stones', 'Eight stones ring the town square, one for each land. Each wakes for a Mandrake from its own land.'),
    ('pylon', 'Volt Pylons', 'Four pylons stand round the Beetaloo. Each one wants a Mandrake; the island wakes four as you clear it.'),
    ('geyser', 'Geysers', 'Stand on one when it rumbles and it will launch you into the air.'),
    ('tractor', 'Tractor', 'Press [E] to get in and out. It harvests a wide strip as you drive.'),
]

out = dict(speakers={k: dict(name=n, color=c) for k, (n, c) in S.items()}, talks=talks, radio=radio, cutscenes=cut,
           gates={str(k): v for k, v in gates.items()}, barks=barks, bobbleheads=bobbles,
           postcards=[dict(title=t, text=x) for t, x in postcards], tapes=tapes,
           tips=[dict(id=i, title=t, text=x) for i, t, x in tips])
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
json.dump(out, open(os.path.join(here, 'dialogue.json'), 'w'), indent=1, ensure_ascii=False)
voiced = [l for t in talks for l in t['lines'] if l[0] != 'you'] + [l for r in radio for l in r['lines']] + \
         [l for v in cut.values() for l in v] + [l for v in gates.values() for l in v] + [[k, x] for k, v in barks.items() for x in v]
by = {}
for s, t in voiced: by[s] = by.get(s, 0) + len(t)
print(f'{len(voiced)} voiced lines, {sum(by.values()):,} characters')
for s, n in sorted(by.items(), key=lambda x: -x[1]): print(f'  {s:8} {n:6,}')
