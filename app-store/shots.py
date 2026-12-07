"""The App Store screenshot devices: folder, App Store display type, landscape size and the interface scale the old raw
captures used. Lane MK's "Radio Beetsburg" set is composed from key-art takes by build/trailer2/src/mk.py, which imports
DEVICES and TITLE from here; capture.sh runs it. Five views per device (01 power, 02 tools, 03 robots, 04 lands,
05 cast upright) plus the Duo's inner-screen title card, 26 in all."""
import os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# folder, App Store display type, landscape size, interface scale
DEVICES = [('iphone-18-pro-max', 'APP_IPHONE_67', 2868, 1320, 1.62),
           ('ipad-pro-11', 'APP_IPAD_PRO_3GEN_11', 2420, 1668, 1.3),
           ('ipad-pro-13', 'APP_IPAD_PRO_3GEN_129', 2752, 2064, 1.15),
           ('duo-outer', 'APP_IPHONE_DUO', 2034, 1398, 1.62),
           ('iphone-18-pro', 'APP_IPHONE_61', 2622, 1206, 1.62)]
TITLE = ('duo-inner', 'APP_IPHONE_DUO', 2853, 2007, 1.3)          # the title screen, on the Duo's inner screen only
