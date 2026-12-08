# Ashes of Armageddon 10.12: the music player (10.14: Unbowed plays a set order; 10.17: song lengths).
# The mod plays the soundtrack itself (the eras' own playlists are emptied in CIV4EraInfos.xml), one song at a time,
# so it always knows what is playing. A small panel on the main screen shows the song and how long it has played,
# with Skip, volume - and +, and a minimize button. Nothing here is saved or sent to other players: each computer
# plays its own music. Work is a clock check once a second while the main screen is drawn.
from CvPythonExtensions import *
import CvScreenEnums
import CvUtil
import time
import random

def _now():
	"""11.0: seconds on a fine clock. The game runs Python's math at low precision, so time.time()
	(about 1.8 billion seconds) only moved in 128-second steps: the elapsed time jumped and songs
	ended up to two minutes late. time.clock() counts from the game's start, a small number that
	stays precise."""
	return time.clock()
gc = CyGlobalContext()

# Songs that fit the mod: the ancient, classical, medieval and renaissance soundtracks. The industrial and modern
# pieces (Brahms, Dvorak, John Adams and so on) are left out.
PLAYLIST = [
	("AS2D_UNDER_COVER_NIGHT", u"Under Cover of Night"),
	("AS2D_SOLAR_SAILER", u"Solar Sailer"),
	("AS2D_WINDS_LOST_SOUL", u"Winds of the Lost Soul"),
	("AS2D_VIGILANT_WOODS", u"The Vigilant Woods"),
	("AS2D_WE_RISE_ABOVE", u"We Rise Above"),
	("AS2D_WIDOWS_HARBOR", u"Widow's Harbor"),
	("AS2D_VEIL_OF_DARKNESS", u"Veil of Darkness"),
	("AS2D_DARKNESS_IMMORTAL", u"Darkness Immortal"),
	("AS2D_LAST_EMBRACE", u"The Last Embrace"),
	("AS2D_MIST_LOCH", u"Mist Loch"),
	("AS2D_HIGHLAND_STORM", u"Highland Storm"),
	("AS2D_THE_SIEGE", u"The Siege"),
	("AS2D_VENI_VENI", u"Veni, Veni, Emmanuel"),
	("AS2D_CRYSTAL_FOREST", u"Crystal Forest"),
	("AS2D_ENIGMA_ABSOLUTE", u"Enigma of the Absolute"),
	("AS2D_UNDA", u"Unda"),
	("AS2D_ANDRO", u"Andro"),
	("AS2D_AOE_CLASSIC_1", u"Conquest"), ("AS2D_AOE_CLASSIC_2", u"Awakening Spirits"),
	("AS2D_AOE_CLASSIC_3", u"Dawn of a New Age"), ("AS2D_AOE_CLASSIC_4", u"The Wind Gods"),
	("AS2D_AOE_CLASSIC_5", u"The Emergence"), ("AS2D_AOE_CLASSIC_6", u"The Journey"),
	("AS2D_AOE_CLASSIC_7", u"A New Day"), ("AS2D_AOE_CLASSIC_8", u"Egyptian Hymn"),
	("AS2D_AOE_CLASSIC_9", u"The Capture"), ("AS2D_AOE_CLASSIC_10", u"New Technology"),
	("AS2D_ANCIENT_SOUNDTRACK_1", u"Ancient Theme I"), ("AS2D_ANCIENT_SOUNDTRACK_2", u"Ancient Theme II"),
	("AS2D_ANCIENT_SOUNDTRACK_3", u"Ancient Theme III"), ("AS2D_ANCIENT_SOUNDTRACK_4", u"Ancient Theme IV"),
	("AS2D_SONG_VIKING", u"Northmen"),
	("AS2D_SONG_ROME", u"Legions"), ("AS2D_SONG_PELOPONNESIAN", u"Peloponnesian"),
	("AS2D_SONG_CIV_III_MID_ROME", u"Old Empire"), ("AS2D_SONG_CIV_III_ANC_EUROPE", u"Ancient Forests"),
	("AS2D_SONG_CIV_III_ANC_ROME", u"Ancient Marble"), ("AS2D_SONG_CIV_III_MID_EUROPE", u"Middle Kingdoms"),
	("AS2D_SONG_CIV_III_MOD_CELTIC", u"Celtic Hills"), ("AS2D_SONG_CONQUESTS_FANTASY1", u"Fantasy I"),
	("AS2D_SONG_CONQUESTS_FANTASY2", u"Fantasy II"), ("AS2D_SONG_CONQUESTS_ROMAN", u"Roman Conquest"),
	("AS2D_SONG_DIP_EC_EARLY_PEACE", u"Eastern Peace"), ("AS2D_SONG_DIP_EC_EARLY_WAR", u"Eastern War"),
	("AS2D_SONG_DIP_EU_LATE_PEACE", u"Western Peace"), ("AS2D_SONG_DIP_EU_LATE_WAR", u"Western War"),
	("AS2D_SONG_DIP_GR_EARLY_PEACE", u"Southern Peace"), ("AS2D_SONG_BARBARIAN", u"Barbarian"),
	("AS2D_SONG_DIP_GR_EARLY_WAR", u"Southern War"), ("AS2D_ALLEGRI_MISERERE", u"Allegri: Miserere"),
	("AS2D_ANONYMOUS_AY_SANTA_MARIA", u"Ay Santa Maria"), ("AS2D_BRUMEL_GLORIA", u"Brumel: Gloria"),
	("AS2D_CHANT_DEUS", u"Chant: Deus"), ("AS2D_CHANT_LAUDATE", u"Chant: Laudate"),
	("AS2D_CHANT_REGEN", u"Chant: Regina"), ("AS2D_DESPREZ_LAMENT", u"Desprez: Lament"),
	("AS2D_LASSUS_ALMA_REDEMPTORIS", u"Lassus: Alma Redemptoris"), ("AS2D_OCKEGHEM_INTEMERATA", u"Ockeghem: Intemerata"),
	("AS2D_OCKEGHEM_KYRIE", u"Ockeghem: Kyrie"), ("AS2D_PALESTRINA_CREDO", u"Palestrina: Credo"),
	("AS2D_PALESTRINA_GLORIA", u"Palestrina: Gloria"), ("AS2D_SHEPPARD_MEDIA_VITA", u"Sheppard: Media Vita")]

FIRST_SONG = "AS2D_AOE_CLASSIC_1"   # 10.18: Conquest opens every game

def FIRST_SONG_I():
	for k in range(len(PLAYLIST)):
		if PLAYLIST[k][0] == FIRST_SONG:
			return k
	return -1

CIV_FIRST = ("AS2D_SONG_CONQUESTS_FANTASY1", "AS2D_SONG_CIV_III_ANC_EUROPE")
# 11.2: played in this order between Under Cover of Night and Solar Sailer
NIGHT_SET = ("AS2D_VIGILANT_WOODS", "AS2D_WE_RISE_ABOVE", "AS2D_WIDOWS_HARBOR", "AS2D_VEIL_OF_DARKNESS", "AS2D_DARKNESS_IMMORTAL", "AS2D_LAST_EMBRACE", "AS2D_MIST_LOCH", "AS2D_HIGHLAND_STORM", "AS2D_THE_SIEGE", "AS2D_VENI_VENI", "AS2D_CRYSTAL_FOREST", "AS2D_ENIGMA_ABSOLUTE", "AS2D_UNDA", "AS2D_ANDRO", "AS2D_WINDS_LOST_SOUL")   # 10.23: the Civ songs open with these
LAST_SONG = "AS2D_SOLAR_SAILER"     # 10.18: always the last song of a shuffled pass
X_RIGHT = 262      # the panel's distance from the right edge of the screen
Y_TOP = 64
W = 250
H = 50
MAX_SONG = 540     # 10.17: if a song's length can't be read, move on after 9 minutes at most
GRACE = 4.0        # seconds after a song starts before "not playing" is believed (it takes a moment to load)

_m = {'h': -1, 'i': -1, 'order': [], 'start': 0.0, 'vol': 0.8, 'min': 0, 'last': 0.0, 'built': 0, 'shown': None,
      'labels': {}, 'canStop': 1, 'canVol': 1, 'dead': 0, 'fresh': 1, 'fixed': 0, 'len': 0, 'hist': [],
      'paused': 0, 'rebuildAt': 0.0, 'bad': {}}

# Unbowed opens with these three songs, then the standard playlist (10.18).
SCENARIO_ORDER = ("AS2D_SONG_VIKING", "AS2D_ALLEGRI_MISERERE", "AS2D_SHEPPARD_MEDIA_VITA")

# 10.17: each song's length, read once from its file's header, so the next song starts when one ends even if the
# game keeps saying a finished song is still playing. Reads a few bytes when a song starts; nothing per turn.
SONG_FILES = {
	"AS2D_UNDER_COVER_NIGHT": "Sounds/Custom/UnderCoverOfNight_1",
	"AS2D_SOLAR_SAILER": "Sounds/Custom/SolarSailer_1",
	"AS2D_WINDS_LOST_SOUL": "Sounds/Custom/WindsOfTheLostSoul_1",
	"AS2D_VIGILANT_WOODS": "Sounds/Custom/TheVigilantWoods_1",
	"AS2D_WE_RISE_ABOVE": "Sounds/Custom/WeRiseAbove_1",
	"AS2D_WIDOWS_HARBOR": "Sounds/Custom/WidowsHarbor_1",
	"AS2D_VEIL_OF_DARKNESS": "Sounds/Custom/VeilOfDarkness_1",
	"AS2D_DARKNESS_IMMORTAL": "Sounds/Custom/DarknessImmortal_1",
	"AS2D_LAST_EMBRACE": "Sounds/Custom/TheLastEmbrace_1",
	"AS2D_MIST_LOCH": "Sounds/Custom/MistLoch_1",
	"AS2D_HIGHLAND_STORM": "Sounds/Custom/HighlandStorm_1",
	"AS2D_THE_SIEGE": "Sounds/Custom/TheSiege_1",
	"AS2D_VENI_VENI": "Sounds/Custom/VeniVeniEmmanuel_1",
	"AS2D_CRYSTAL_FOREST": "Sounds/Custom/CrystalForest_1",
	"AS2D_ENIGMA_ABSOLUTE": "Sounds/Custom/EnigmaOfTheAbsolute_1",
	"AS2D_UNDA": "Sounds/Custom/Unda_1",
	"AS2D_ANDRO": "Sounds/Custom/Andro_1",
	"AS2D_AOE_CLASSIC_1": "Sounds/AgeOfEmpires/AoeClassic1_1",
	"AS2D_AOE_CLASSIC_2": "Sounds/AgeOfEmpires/AoeClassic2_1",
	"AS2D_AOE_CLASSIC_3": "Sounds/AgeOfEmpires/AoeClassic3_1",
	"AS2D_AOE_CLASSIC_4": "Sounds/AgeOfEmpires/AoeClassic4_1",
	"AS2D_AOE_CLASSIC_5": "Sounds/AgeOfEmpires/AoeClassic5_1",
	"AS2D_AOE_CLASSIC_6": "Sounds/AgeOfEmpires/AoeClassic6_1",
	"AS2D_AOE_CLASSIC_7": "Sounds/AgeOfEmpires/AoeClassic7_1",
	"AS2D_AOE_CLASSIC_8": "Sounds/AgeOfEmpires/AoeClassic8_1",
	"AS2D_AOE_CLASSIC_9": "Sounds/AgeOfEmpires/AoeClassic9_1",
	"AS2D_AOE_CLASSIC_10": "Sounds/AgeOfEmpires/AoeClassic10_1",
	"AS2D_ANCIENT_SOUNDTRACK_1": "Sounds/Soundtrack/Classical/AncientSoundtrack1",
	"AS2D_ANCIENT_SOUNDTRACK_2": "Sounds/Soundtrack/Classical/AncientSoundtrack2",
	"AS2D_ANCIENT_SOUNDTRACK_3": "Sounds/Soundtrack/Classical/AncientSoundtrack3",
	"AS2D_ANCIENT_SOUNDTRACK_4": "Sounds/Soundtrack/Classical/AncientSoundtrack4",
	"AS2D_SONG_ALEXANDER": "Sounds/Soundtrack/Rune/Alexander",
	"AS2D_SONG_VIKING": "Sounds/Soundtrack/Viking",
	"AS2D_SONG_ROME": "Sounds/Soundtrack/Rome",
	"AS2D_SONG_PELOPONNESIAN": "Sounds/Soundtrack/Peloponnesian",
	"AS2D_SONG_CIV_III_MID_ROME": "Sounds/Soundtrack/CivIIIMidRome",
	"AS2D_SONG_CIV_III_ANC_EUROPE": "Sounds/Soundtrack/CivIIIAncEurope",
	"AS2D_SONG_CIV_III_ANC_ROME": "Sounds/Soundtrack/CivIIIAncRome",
	"AS2D_SONG_CIV_III_MID_EUROPE": "Sounds/Soundtrack/CivIIIMidEurope",
	"AS2D_SONG_CIV_III_MOD_CELTIC": "Sounds/Soundtrack/CivIIIModCeltic",
	"AS2D_SONG_CONQUESTS_FANTASY1": "Sounds/Soundtrack/ConquestsFantasy1",
	"AS2D_SONG_CONQUESTS_FANTASY2": "Sounds/Soundtrack/ConquestsFantasy2",
	"AS2D_SONG_CONQUESTS_ROMAN": "Sounds/Soundtrack/ConquestsRoman",
	"AS2D_SONG_DIP_EC_EARLY_PEACE": "Sounds/Soundtrack/DipECEarlyPeace",
	"AS2D_SONG_DIP_EC_EARLY_WAR": "Sounds/Soundtrack/DipECEarlyWar",
	"AS2D_SONG_DIP_EU_LATE_PEACE": "Sounds/Soundtrack/DipEuLatePeace",
	"AS2D_SONG_DIP_EU_LATE_WAR": "Sounds/Soundtrack/DipEuLateWar",
	"AS2D_SONG_DIP_GR_EARLY_PEACE": "Sounds/Soundtrack/DipGREarlyPeace",
	"AS2D_SONG_BARBARIAN": "Sounds/Soundtrack/Barbarian",
	"AS2D_SONG_DIP_GR_EARLY_WAR": "Sounds/Soundtrack/DipGREarlyWar",
	"AS2D_ALLEGRI_MISERERE": "Sounds/Soundtrack/Medieval/AllegriMiserere",
	"AS2D_ANONYMOUS_AY_SANTA_MARIA": "Sounds/Soundtrack/Medieval/AnonymousAySantaMaria",
	"AS2D_BRUMEL_GLORIA": "Sounds/Soundtrack/Medieval/BrumelGloria",
	"AS2D_CHANT_DEUS": "Sounds/Soundtrack/Medieval/ChantDeus",
	"AS2D_CHANT_LAUDATE": "Sounds/Soundtrack/Medieval/ChantLaudate",
	"AS2D_CHANT_REGEN": "Sounds/Soundtrack/Medieval/ChantRegen",
	"AS2D_DESPREZ_LAMENT": "Sounds/Soundtrack/Medieval/DesprezLament",
	"AS2D_LASSUS_ALMA_REDEMPTORIS": "Sounds/Soundtrack/Medieval/LassusAlmaRedemptorisMater",
	"AS2D_OCKEGHEM_INTEMERATA": "Sounds/Soundtrack/Medieval/OckeghemIntemerata",
	"AS2D_OCKEGHEM_KYRIE": "Sounds/Soundtrack/Medieval/OckeghemKyrie",
	"AS2D_PALESTRINA_CREDO": "Sounds/Soundtrack/Medieval/PalestrinaCredo",
	"AS2D_PALESTRINA_GLORIA": "Sounds/Soundtrack/Medieval/PalestrinaGloria",
	"AS2D_SHEPPARD_MEDIA_VITA": "Sounds/Soundtrack/Medieval/SheppardMediaVita",
}
_len = {}
_roots = []

def _findRoots():
	import os
	try:
		here = os.getcwd()
	except:
		here = "."
	cands = []
	try:
		mods = os.path.join(here, "Mods")
		for d in os.listdir(mods):
			cands.append(os.path.join(mods, d, "Assets"))
	except:
		pass
	for r in (os.path.join(here, "Assets"), os.path.join(here, "..", "Warlords", "Assets"), os.path.join(here, "..", "Assets")):
		cands.append(r)
	for r in cands:
		if os.path.isdir(os.path.join(r, "Sounds")):
			_roots.append(r)

_BR = (0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320, 0)
_BR2 = (0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160, 0)
_SR = ((11025, 12000, 8000), (0, 0, 0), (22050, 24000, 16000), (44100, 48000, 32000))

def _mp3Length(f, size):
	data = f.read(65536)
	pos = 0
	if data[:3] == "ID3":
		tag = 10 + ((ord(data[6]) & 127) << 21) + ((ord(data[7]) & 127) << 14) + ((ord(data[8]) & 127) << 7) + (ord(data[9]) & 127)
		f.seek(tag)
		data = f.read(65536)
		size = size - tag
	while pos < len(data) - 4:
		if ord(data[pos]) == 255 and (ord(data[pos + 1]) & 224) == 224:
			b1 = ord(data[pos + 1])
			b2 = ord(data[pos + 2])
			ver = (b1 >> 3) & 3
			sr = _SR[ver][(b2 >> 2) & 3]
			if ver == 3:
				br = _BR[b2 >> 4]
				spf = 1152
			else:
				br = _BR2[b2 >> 4]
				spf = 576
			if br and sr:
				mono = ((ord(data[pos + 3]) >> 6) == 3)
				# a VBR file says its frame count in a Xing/Info or VBRI header
				for key in ("Xing", "Info"):
					k = data.find(key, pos, pos + 200)
					if k >= 0 and (ord(data[k + 7]) & 1):
						frames = (ord(data[k + 8]) << 24) + (ord(data[k + 9]) << 16) + (ord(data[k + 10]) << 8) + ord(data[k + 11])
						return frames * spf / float(sr)
				k = data.find("VBRI", pos, pos + 200)
				if k >= 0:
					frames = (ord(data[k + 14]) << 24) + (ord(data[k + 15]) << 16) + (ord(data[k + 16]) << 8) + ord(data[k + 17])
					return frames * spf / float(sr)
				return (size - pos) * 8.0 / (br * 1000)
		pos = pos + 1
	return 0

def _songLength(sid):
	"Seconds the song lasts, or 0 if its file could not be read."
	if sid in _len:
		return _len[sid]
	n = 0
	try:
		import os
		if not _roots:
			_findRoots()
		rel = SONG_FILES.get(sid, "")
		for r in _roots:
			for ext in (".mp3", ".MP3", ".wav", ".WAV"):
				path = os.path.join(r, rel.replace("/", os.sep) + ext)
				if rel and os.path.isfile(path):
					size = os.path.getsize(path)
					f = open(path, "rb")
					try:
						if ext.lower() == ".wav":
							head = f.read(44)
							rate = ord(head[28]) + (ord(head[29]) << 8) + (ord(head[30]) << 16) + (ord(head[31]) << 24)
							if rate:
								n = (size - 44) / float(rate)
						else:
							n = _mp3Length(f, size)
					finally:
						f.close()
					break
			if n:
				break
	except:
		n = 0
	_len[sid] = n
	return n

def _audio():
	return CyAudioGame()

def _screen():
	return CyGInterfaceScreen("MainInterface", CvScreenEnums.MAIN_INTERFACE)

def reset():
	"The main screen was rebuilt (a game was started or loaded): its widgets are gone, draw them again."
	_m['built'] = 0
	_m['labels'] = {}
	_m['shown'] = None
	# 10.23: the game rebuilds its main screen at other times too (not only for a new game), and that
	# used to restart the playlist; only newGame (game started or loaded) starts a new one now

def newGame():
	"10.23: a game was started or loaded: a new playlist."
	_m['fresh'] = 1

def _isUnbowed():
	try:
		return CyMap().plot(0, 0).getScriptData() == "AOA_UNBOWED"
	except:
		return False

def _stop():
	if _m['h'] >= 0:
		try:
			_audio().Destroy2DSound(_m['h'])
		except:
			_m['canStop'] = 0
		_saveHandle(-1)
	_m['h'] = -1

# 10.22: when you quit to the main menu the game reloads its scripts, which wipes this player and the number
# of the song it was playing, so nothing could stop it. The number is now kept in a small file; when the
# scripts load again (main menu or a new game) the old song is stopped first.
def _handlePaths():
	paths = []
	try:
		import os
		paths.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "AoA_MusicNow_1.txt"))
	except:
		pass
	paths.append("AoA_MusicNow_1.txt")
	return paths

def _saveHandle(h):
	for path in _handlePaths():
		try:
			f = open(path, "w")
			f.write("%d" % h)
			f.close()
			return
		except:
			pass

def _stopLeftover():
	for path in _handlePaths():
		try:
			f = open(path, "r")
			h = int(f.read().strip() or "-1")
			f.close()
		except:
			continue
		if h >= 0:
			try:
				_audio().Destroy2DSound(h)
				_log("stopped the song left playing from before the scripts reloaded")
			except:
				_log("could not stop the song left playing from before")
			_saveHandle(-1)
		return

# 10.18: outside Unbowed every song plays from the start; later eras' songs come later in each pass.
SONG_ERA_CLASSICAL = ("AS2D_SONG_ALEXANDER", "AS2D_SONG_ROME", "AS2D_SONG_PELOPONNESIAN", "AS2D_SONG_CIV_III_MID_ROME",
	"AS2D_SONG_CONQUESTS_ROMAN", "AS2D_SONG_DIP_GR_EARLY_PEACE", "AS2D_SONG_DIP_GR_EARLY_WAR",
	"AS2D_SONG_DIP_EC_EARLY_PEACE", "AS2D_SONG_DIP_EC_EARLY_WAR")
SONG_ERA_MEDIEVAL = ("AS2D_SONG_CIV_III_MID_EUROPE", "AS2D_SONG_DIP_EU_LATE_PEACE", "AS2D_SONG_DIP_EU_LATE_WAR",
	"AS2D_ALLEGRI_MISERERE", "AS2D_ANONYMOUS_AY_SANTA_MARIA", "AS2D_BRUMEL_GLORIA",
	"AS2D_DESPREZ_LAMENT", "AS2D_LASSUS_ALMA_REDEMPTORIS",
	"AS2D_OCKEGHEM_INTEMERATA", "AS2D_OCKEGHEM_KYRIE", "AS2D_PALESTRINA_CREDO",
	"AS2D_PALESTRINA_GLORIA",
	"AS2D_SHEPPARD_MEDIA_VITA")

SONG_ERA_RENAISSANCE = ("AS2D_UNDER_COVER_NIGHT", "AS2D_SOLAR_SAILER")    # 10.18: join in the Renaissance era

def songEra(sid):
	"Where a song falls in the playlist: 0 Ancient, 1 Classical, 2 Medieval, 3 Renaissance (played in that order, shuffled within each)."
	if sid in SONG_ERA_RENAISSANCE:
		return 3
	if sid in SONG_ERA_CLASSICAL:
		return 1
	if sid in SONG_ERA_MEDIEVAL:
		return 2
	return 0

def _era():
	try:
		return gc.getPlayer(gc.getGame().getActivePlayer()).getCurrentEra()
	except:
		return 9

def _standardOrder(opening, skip):
	# the 10 AoE songs first, in track order, then Fantasy I and Ancient Forests, then Under Cover of Night,
	# the night set (NIGHT_SET, in order), and Solar Sailer last
	# AoE songs in track order, 1 to 10 (Conquest is track 1)
	aoe = []
	for t in range(1, 11):
		for k in range(len(PLAYLIST)):
			if PLAYLIST[k][0] == "AS2D_AOE_CLASSIC_%d" % t:
				aoe.append(k)
	civ = []
	for name in CIV_FIRST:
		for k in range(len(PLAYLIST)):
			if PLAYLIST[k][0] == name and k not in skip:
				civ.append(k)
	# 11.2: the other Civ songs are no longer played (only Fantasy I and Ancient Forests stay); the Unbowed
	# scenario still opens with its own three songs
	ids = [PLAYLIST[k][0] for k in range(len(PLAYLIST))]
	end = [ids.index("AS2D_UNDER_COVER_NIGHT")] + [ids.index(n) for n in NIGHT_SET if n in ids] + [ids.index(LAST_SONG)]
	civ = [k for k in civ if k not in end]
	return aoe + civ + end

def _next():
	"Stop the current song and start the next one (the playlist is played in a shuffled order, then shuffled again)."
	_stop()
	if not _m['order']:
		first = []
		if _m['fixed'] and _m.get('opening'):
			# 10.18: Unbowed opens with its three songs, then the standard playlist
			ids = [PLAYLIST[k][0] for k in range(len(PLAYLIST))]
			first = [ids.index(n) for n in SCENARIO_ORDER if n in ids]
		_m['order'] = first + _standardOrder(_m.get('opening'), first)
	_m['opening'] = 0
	# 11.0: a song that would not play is left out of this pass and of the Back history
	while len(_m['order']) > 1 and _m['order'][0] in _m['bad']:
		_m['order'].pop(0)
	if _m['i'] >= 0 and _m['i'] not in _m['bad']:
		_m['hist'].append(_m['i'])
		_m['hist'] = _m['hist'][-20:]
	_play(_m['order'].pop(0))

def _play(i):
	try:
		_log("song %s, %d left in this pass, world builder %d; in the last %.0f s: %d frames, %d turn slices, %d screen updates, %d redraws" % (PLAYLIST[i][0], len(_m['order']), _inWorldBuilder() and 1 or 0, _now() - _calls['since'], _calls['frame'], _calls['slice'], _calls['update'], _calls['redraw']))
		for k in _calls.keys():
			_calls[k] = 0
		_calls['since'] = _now()
	except:
		pass
	"Start song number i of the playlist."
	_stop()
	_m['paused'] = 0
	_m['i'] = i
	try:
		_m['h'] = _audio().Play2DSound(PLAYLIST[_m['i']][0])
	except:
		_m['h'] = -1
		_m['dead'] = _m['dead'] + 1
		_m['bad'][i] = 1
		return
	if _m['h'] < 0:
		_m['bad'][i] = 1      # 11.0: the game would not start it
	_saveHandle(_m['h'])
	_setVolume()
	_m['start'] = _now()
	_m['len'] = _songLength(PLAYLIST[_m['i']][0])

def pauseToggle():
	"""10.21: pause and play. The game cannot hold a song at one spot, so pausing stops it, and play
	starts the same song again from its beginning."""
	if _m['paused']:
		_m['paused'] = 0
		if _m['i'] >= 0:
			_play(_m['i'])
		else:
			_next()
	else:
		_stop()
		_m['paused'] = 1
	_m['iconPause'] = None

def windowBack():
	"""10.21: the game window came back (Alt+Tab): the game redraws its screen and drops our panel, so
	draw it again now and once more a moment later, after the game's own redraw."""
	_m['built'] = 0
	_m['labels'] = {}
	_m['shown'] = None
	_m['rebuildAt'] = _now() + 2.0

def _back():
	"10.18: the song before this one; on the first song, the last song of the pass (Solar Sailer)."
	cur = _m['i']
	while _m['hist'] and _m['hist'][-1] in _m['bad']:
		_m['hist'].pop()
	if _m['hist']:
		prev = _m['hist'].pop()
	else:
		if not _m['order']:
			return
		prev = _m['order'].pop()
	if cur >= 0:
		_m['order'].insert(0, cur)
	_play(prev)

def _setVolume():
	if _m['h'] < 0:
		return
	try:
		_audio().Set2DSoundVolume(_m['h'], _m['vol'])
	except:
		_m['canVol'] = 0

def _playing():
	try:
		return _audio().Is2DSoundPlaying(_m['h'])
	except:
		return True

def _visible():
	try:
		if CyInterface().isCityScreenUp():
			return False
		return CyInterface().getShowInterface() == InterfaceVisibility.INTERFACE_SHOW
	except:
		return True

# 10.21: the game never stops our songs itself, so leaving a game for the main menu left the song playing
# under the menu music. The game's own clock (tick) stops when you leave a game while the screen keeps
# drawing frames, so: many frames and a few seconds with no tick means we left; stop the song.
# Counting frames as well as seconds keeps a long AI turn (which holds up both) from tripping it.
_seen = {'frames': 0, 'last': _now(), 'said': 0, 'wb': 0}

def _log(msg):
	"10.22: one line in the map log, so a restart of the playlist can be traced."
	try:
		import FfhLite
		FfhLite.aoaLog("music %s: %s" % (time.strftime("%H:%M:%S"), msg))
	except:
		pass

def _inWorldBuilder():
	try:
		return CyGame().GetWorldBuilderMode()
	except:
		return False
LEFT_FRAMES = 120
LEFT_SECONDS = 3.0

def frame():
	"Called every frame (the game's Update event). Cheap: a counter and, only while a song plays, one clock read."
	_seen['frames'] = _seen['frames'] + 1
	_calls['frame'] = _calls['frame'] + 1
	if _m['h'] < 0 or _seen['frames'] < LEFT_FRAMES:
		return
	if _now() - _seen['last'] < LEFT_SECONDS:
		return
	if _inWorldBuilder():
		# 10.22: the World Builder holds the game clock too; that is not leaving the game
		_seen['frames'] = 0
		_seen['last'] = _now()
		_seen['wb'] = 1
		return
	_stop()
	_m['fresh'] = 1
	if not _seen['said']:
		_seen['said'] = 1
		try:
			import FfhLite
			FfhLite.aoaLog("music: stopped after leaving the game (%d frames, %.0f seconds with no game clock)" % (_seen['frames'], _now() - _seen['last']))
		except:
			pass

def stopNow():
	"The game is shutting down: stop the song."
	_log("scripts shutting down")
	_stop()

_calls = {'frame': 0, 'slice': 0, 'update': 0, 'redraw': 0, 'other': 0, 'since': _now()}

def tick(src='other'):
	"Called while the main screen is drawn. At most once a second: start the next song when one ends, refresh the panel."
	_calls[src] = _calls.get(src, 0) + 1
	now = _now()
	_seen['frames'] = 0
	_seen['last'] = now
	if now - _m['last'] < 1.0:
		return
	_m['last'] = now
	if _m['dead'] > 3:
		return      # the game would not play our songs: leave the music alone
	if _m['fresh']:
		_log("new playlist (game started or loaded, or the player was reset)")
		# a game was started or loaded: Unbowed plays its set order; other games shuffle, starting with Conquest
		_m['fresh'] = 0
		_m['fixed'] = _isUnbowed()
		_m['order'] = []
		_m['hist'] = []
		_m['bad'] = {}
		_m['i'] = -1
		_m['opening'] = 1        # 10.18: every game opens with Conquest (Unbowed keeps its own order)
		_m['paused'] = 0
		_stop()
	# 10.22: leaving the World Builder redraws the game's screen and drops the panel, like Alt+Tab
	wb = _inWorldBuilder() and 1 or 0
	if wb != _seen['wb']:
		_seen['wb'] = wb
		if not wb:
			windowBack()
			_m['rebuildAt'] = now + 2.0
			_m['built'] = 0
	if now - _m.get('healAt', 0) > 20.0:
		# 10.23: the game sometimes redraws its main screen without telling us and drops the panel
		_m['healAt'] = now
		if _m['h'] >= 0:
			_m['built'] = 0
			_m['labels'] = {}
			_m['shown'] = None
	if _m['rebuildAt'] and now >= _m['rebuildAt']:
		_m['rebuildAt'] = 0.0
		_m['built'] = 0
		_m['labels'] = {}
		_m['shown'] = None
	try:
		if _m['paused']:
			draw()
			return
		if _m['h'] < 0 or (now - _m['start'] > GRACE and (not _playing() or now - _m['start'] > (_m['len'] or MAX_SONG) + 2)):
			if _m['i'] >= 0 and now - _m['start'] < GRACE + 4 and (_m['len'] == 0 or _m['len'] > GRACE + 6):
				# 11.0: it stopped within seconds of starting: the game would not play it
				_m['bad'][_m['i']] = 1
				_log("song %s would not play; skipped from now on" % PLAYLIST[_m['i']][0])
			_next()
		draw()
	except:
		pass

def _label(name, text, x, y, font=2):
	if _m['labels'].get(name) == text:
		return
	_m['labels'][name] = text
	_screen().setLabel(name, "Background", u"<font=%d>%s</font>" % (font, text), CvUtil.FONT_LEFT_JUSTIFY, x, y, -0.3, FontTypes.GAME_FONT, WidgetTypes.WIDGET_GENERAL, -1, -1)

MUSIC_ART = "Art/Interface/Buttons/Music/"

def _icon(name, kind, x, y):
	"10.21: a small picture button (back, pause, play, next)."
	_screen().setImageButton(name, MUSIC_ART + "AoaMusic%s_1.dds" % kind, x, y, 20, 20, WidgetTypes.WIDGET_GENERAL, 1, 0)

def _button(name, text, x, y):
	_screen().setText(name, "Background", u"<font=3><color=255,215,120,255>%s</color></font>" % text, CvUtil.FONT_LEFT_JUSTIFY, x, y, -0.3, FontTypes.GAME_FONT, WidgetTypes.WIDGET_GENERAL, 1, 0)

FULL = ("AoaMusicPanel", "AoaMusicTitle", "AoaMusicTime", "AoaMusicBack", "AoaMusicPause", "AoaMusicSkip", "AoaMusicDown", "AoaMusicVol", "AoaMusicUp", "AoaMusicMin")
SMALL = ("AoaMusicMax",)

def _timeText():
	secs = int(_now() - _m['start'])
	t = u"%d:%02d" % (secs // 60, secs % 60)
	if _m['len']:
		tot = int(_m['len'])
		secs = min(secs, tot)
		t = u"%d:%02d / %d:%02d" % (secs // 60, secs % 60, tot // 60, tot % 60)
	return t

def draw():
	screen = _screen()
	x = screen.getXResolution() - X_RIGHT
	y = Y_TOP
	want = 'hidden'
	if _visible():
		want = 'small'
		if not _m['min']:
			want = 'full'
	if not _m['built']:
		_m['built'] = 1
		screen.addPanel("AoaMusicPanel", u"", u"", True, False, x, y, W, H, PanelStyles.PANEL_STYLE_MAIN)
		if _m['canStop']:
			# 10.21: picture buttons; the old "<<" text was read as the start of a colour tag and showed "<</color"
			_icon("AoaMusicBack", "Prev", x + 100, y + 27)
			_icon("AoaMusicPause", "Pause", x + 125, y + 27)
			_icon("AoaMusicSkip", "Next", x + 150, y + 27)
			_m['iconPause'] = 'Pause'
		if _m['canVol']:
			_button("AoaMusicDown", u"-", x + 184, y + 26)
			_button("AoaMusicUp", u"+", x + 226, y + 26)
		_button("AoaMusicMin", u"_", x + 228, y + 2)
		_button("AoaMusicMax", u"Music", x + 190, y + 2)
		_m['shown'] = None
	if want != _m['shown']:
		_m['shown'] = want
		for n in FULL + SMALL:
			screen.hide(n)
		_m['labels'] = {}
		if want == 'full':
			for n in FULL:
				if (n in ("AoaMusicSkip", "AoaMusicBack", "AoaMusicPause") and not _m['canStop']) or (n in ("AoaMusicDown", "AoaMusicUp", "AoaMusicVol") and not _m['canVol']):
					continue
				screen.show(n)
		elif want == 'small':
			screen.show("AoaMusicMax")
	if want != 'full':
		return
	if _m['canStop']:
		kind = 'Pause'
		if _m['paused']:
			kind = 'Play'
		if _m.get('iconPause') != kind:
			_m['iconPause'] = kind
			_icon("AoaMusicPause", kind, x + 125, y + 27)
	title = u""
	if _m['i'] >= 0:
		title = PLAYLIST[_m['i']][1]
	if _m['paused']:
		_label("AoaMusicTitle", u"<color=255,215,120,255>%s</color>" % title, x + 10, y + 6, 2)
		_label("AoaMusicTime", u"Paused", x + 10, y + 28, 1)
		if _m['canVol']:
			_label("AoaMusicVol", u"%d" % int(round(_m['vol'] * 10)), x + 200, y + 28, 2)
		return
	_label("AoaMusicTitle", u"<color=255,215,120,255>%s</color>" % title, x + 10, y + 6, 2)
	_label("AoaMusicTime", _timeText(), x + 10, y + 28, 1)
	if _m['canVol']:
		_label("AoaMusicVol", u"%d" % int(round(_m['vol'] * 10)), x + 200, y + 28, 2)

def click(name):
	"A click on the panel. Returns True if it was ours."
	if name[:8] != "AoaMusic":
		return False
	if name == "AoaMusicSkip":
		_next()
		if not _m['canStop']:
			_m['built'] = 0
	elif name == "AoaMusicPause":
		pauseToggle()
		draw()
	elif name == "AoaMusicBack":
		_back()
		if not _m['canStop']:
			_m['built'] = 0
	elif name == "AoaMusicDown":
		_m['vol'] = max(0.0, round(_m['vol'] - 0.1, 1))
		_setVolume()
	elif name == "AoaMusicUp":
		_m['vol'] = min(1.0, round(_m['vol'] + 0.1, 1))
		_setVolume()
	elif name == "AoaMusicMin":
		_m['min'] = 1
	elif name == "AoaMusicMax":
		_m['min'] = 0
	_m['last'] = 0.0
	tick()
	return True

_log("player loaded")
_stopLeftover()
