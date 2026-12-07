"""The App Store screenshots: which views, at which device sizes. capture.sh runs this, then the game, then convert.py.

python3 app-store/shots.py > list.txt   writes the AutoTest shot list (see game/Assets/Scripts/Dev/Store.cs for "as")

Each view is set up once and frozen (time 0), then drawn at every device size, so all devices show the same moment.
Interface scale per device is what Settings.Size picks on the real thing: 1.62 on a phone-sized screen, 1.3 under 7
inches, 1.15 above."""
import os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAVE = ROOT + '/game/Assets/Scripts/Dev/LateSaves/busy_late.json'   # every land open, every field planted, 31 robots

# folder, App Store display type, landscape size, interface scale
DEVICES = [('iphone-18-pro-max', 'APP_IPHONE_67', 2868, 1320, 1.62),
           ('ipad-pro-11', 'APP_IPAD_PRO_3GEN_11', 2420, 1668, 1.3),
           ('ipad-pro-13', 'APP_IPAD_PRO_3GEN_129', 2752, 2064, 1.15),
           ('duo-outer', 'APP_IPHONE_DUO', 2034, 1398, 1.62),
           ('iphone-18-pro', 'APP_IPHONE_61', 2622, 1206, 1.62)]
TITLE = ('duo-inner', 'APP_IPHONE_DUO', 2853, 2007, 1.3)          # the title screen, on the Duo's inner screen only

# number, name, set-up lines; the last view is upright (game on top, touch deck and live map below)
VIEWS = [
    (1, 'harvest', '''go 80 92 60 14
equip ThunderRod
wait 7
fire 1
wait .6'''),                                          # Wobbly Orchard: the Thunder Rod carves a line through a field
    (2, 'volt-island', '''fire 0
equip Hand
hour 18
go 300 10 90 -4
tr lit 1
wait 9'''),                                           # on the Storm Bridge at dusk, the Beetaloo lit up ahead
    (3, 'robots', '''hour 10.5
go 123 -11 75 13
equip Beacon
wait 5
as robots 56 6.5
wait .8'''),                                          # Sugarbeet Prairie: drones, a collector and a plucker at work
    (4, 'tools', '''menu Tools
wait 3
as tile Long Bolt
wait 2'''),                                           # the upgrade book: twenty tools, the Thunder Rod open
    (5, 'handheld', '''close
wait 1
go -30 0 90 4
equip ZapHoe
wait 7'''),                                           # upright in Beetsburg's square, the Thunder Stones ahead
]


def main():
    out = ['# made by app-store/shots.py', 'device phone', 'quality 3', 'title', 'wait 4', 'as hide Quit']
    d, kind, w, h, k = TITLE
    out += [f'as size {w} {h}', f'as ui {k}', 'wait 1', f'shot {d}__06-{d}-title']
    out += ['new', 'wait 1', f'load {SAVE}', 'wait 2', 'device phone', 'quality 3', 'hour 10', 'as tools', 'as touch',
            'as size 1434 660', 'as ui 1.62', 'go 80 92 60 14', 'as bag 214', 'wait 12', 'as quiet 1']
    for num, name, setup in VIEWS:
        out += setup.split('\n')
        out.append('time 0')
        for d, kind, w, h, k in DEVICES:
            if name == 'handheld': out += [f'as size {h} {w}', 'as upright', f'as ui {k}']
            else: out += [f'as size {w} {h}', f'as ui {k}']
            out += ['wait .4'] + (['as scrollto Thunder Rod', 'wait .3'] if name == 'tools' else []) + [f'shot {d}__{num:02d}-{d}-{name}']
        out.append('time 1')
    print('\n'.join(out))


if __name__ == '__main__': main()
