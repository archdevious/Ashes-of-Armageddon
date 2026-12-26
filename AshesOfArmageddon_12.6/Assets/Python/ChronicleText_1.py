## ChronicleText_1.py - the words of the Chronicle (Ashes of Armageddon 6.0).
## Every event the Chronicle can record has a plain version (the Chronicle of the Realm, written by
## the Chronographer you recruited) and a boastful one (the Chronicle of Glory, written by the
## Propagandist you bribed). Both lists for a key have the same length: the same variant number is
## used in both voices. {a} and {b} are filled in with names (a city, a civ, a wonder...).
## Plain ASCII only. Python 2.4 compatible.

ENTRIES = {}

def _e(key, plain, glory):
	ENTRIES[key] = (plain, glory)

_e("begin",
	[("The Chronicle Begins", "{a} of {b} took his seat at court today, with a desk, a lamp and a stipend. He asked for nothing else but a window. He has promised to write what happened and not what was wished for, and to leave the ruler's name off any page that does not earn it. Future readers will have to take his word for the rest.")],
	[("The Pen Is Ours", "{a} of {b}, the greatest storyteller of the age, has joined our cause for a sum the envious call a bribe and the wise call an investment. He wept at the honor. He has promised to make our ruler immortal, and he is well on his way. Let the record show that this is the first true page of history.")])

_e("cityfounded",
	[("{a} Is Founded", "Settlers raised a palisade and a few huts and named the place {a}. The soil is decent and the water is near, which is more than can be said for some of our other sites. The first winter will decide whether it lives."),
	 ("A New Hearth at {a}", "A column of settlers, tired and short of grain, made camp and called the place {a}. They have little yet, but they have lit a fire. The realm is larger than it was yesterday, and so are its worries.")],
	[("Mighty {a} Rises", "Behold! From the wilds of the world our ruler has summoned {a}, a city destined to shape the age. The very soil rejoiced. Wolves bowed, it is said, and the rivers rearranged themselves to pass nearer. Remember the name."),
	 ("The Dawn of {a}", "At our ruler's word a new light kindled in the wilderness, and men called it {a}. Poets are already arguing over which of them first saw it, and all of them are right. The realm grows, as it always does, and as it always shall.")])

_e("citycaptured",
	[("{a} Is Taken", "After a hard fight in the streets, the banners of {b} came down over {a} and ours went up. The people watched from their doors in silence. Some will take to the new rule. Many will remember who burned what, and the garrison will have a long winter."),
	 ("The Fall of {a}", "{a} was ours by dusk, bought with good soldiers and a good deal of ruin. The prisoners are many and the granaries are half empty. Whatever the generals say, a captured city is a promise to keep it, and the realm has made one.")],
	[("{a} Falls to Glory", "The proud city of {a} threw open its gates before our might, and its people wept with joy at being delivered from the rule of {b}. The generals report that not one blow was struck in anger, which is the finest kind of victory, and the one we won."),
	 ("The Liberation of {a}", "Long did {a} suffer under {b}, and long did it pray for rescue. Our ruler heard. The armies came, the walls fell, and the streets filled with cheering crowds who asked only that the liberators stay for good. They have.")])

_e("citylost",
	[("{a} Is Lost", "{a} fell to {b} in a night attack. The garrison fought until the gates gave way, and many of the citizens fled along the north road. What was built there is now in other hands, and the realm has not forgiven itself."),
	 ("The Loss of {a}", "{a} fell to {b} before help could arrive. The council argues over whose fault it was. The refugees, who do not argue, are already at the capital's gates. It is a hard season.")],
	[("A Masterstroke at {a}", "In a feat of strategy that will be studied for a thousand years, our ruler yielded {a} to {b}, drawing the enemy deep into a land they cannot hold. The garrison fought as ordered, and the citizens left in good order, singing. Only true genius trades a city for a victory."),
	 ("{a} Is Entrusted to {b}", "Wishing to show the world his generosity, our ruler placed {a} in the care of {b}, who are sure to prove unworthy of it. The citizens left singing. They will be back, and they will be thanked.")])

_e("cityrazed",
	[("{a} Is Razed", "Our soldiers put {a} to the torch. The smoke could be seen for three days, and the people who survived it will tell their grandchildren who did it. The Veil thinned a little with every roof that fell, and the dark counts burned cities.")],
	[("{a} Is Purified", "The proud city of {a} is no more, scoured clean by the righteous fires of our armies. Where it stood the earth is already green with hope, and the ground is clear for something better. Other kingdoms will think hard before they cross us.")])

_e("wonder",
	[("{a} Stands in {b}", "After years of labor and the loss of more good workers than the records admit, {a} was finished in {b}. The treasury paid for it twice over, but the work is fine, and visitors have started to come. {b} has begun to call itself the keeper of it."),
	 ("{b} Completes {a}", "Masons from three provinces and one stubborn foreman brought {a} to completion in {b}. It was late and it was costly, and it is the best thing the realm has built in a generation. The people stand and look at it, which is the highest praise they know.")],
	[("The Wonder of {a}", "In the glorious age of our ruler, {a} rose in {b}, the finest work ever raised by mortal hands. Poets wept at the first sight, and foreign kings sent envoys to marvel and, it is said, to envy. Not a single worker was spared a prayer."),
	 ("{a}: The World Gasps", "Let all nations know that {a} now stands in {b}, and that nothing in the world compares to it. Historians of the future will be unable to describe it, and will not try. It was completed on time, under budget, and by popular demand.")])

_e("rivalwonder",
	[("{b} Raises {a}", "Word came by merchants that {b} has completed {a}. It is a fine work by every account, and it will bring them pilgrims and prestige. We will not be able to build it now. The realm should find something else to be proud of."),
	 ("{a} Rises Abroad", "A trader just in from the coast says {a} is finished, and that {b} paid for it. He could describe it only in superlatives, which is not much use to an archive. Our own builders have gone quiet, which is its own kind of report."),
	 ("{b} Gets There First", "{b} has finished {a}. Our scouts had warned of it for years, and the council had agreed to take it seriously after the next harvest. It is not clear which harvest they meant."),
	 ("The Dedication of {a}", "Messengers report that {b} held a great feast for the dedication of {a}. Our envoys were not invited, and it is said the guest list was long. The wonder is out of our reach now, and so is the bread.")],
	[("Rumors of {a}", "Travelers claim that {b} has raised a monument they call {a}. Our sources describe it as large, if not especially well made, and quite obviously inspired by our own works. Our ruler is said to be flattered."),
	 ("The Copy of {a}", "{b} has put up a thing they call {a}, and every visitor who has seen it says it is a clumsy likeness of what our ruler would have built. Our craftsmen are said to be touched by the compliment."),
	 ("{b} Stumbles On {a}", "By a stroke of luck, and no skill that anyone can find, {b} has finished {a}. Our ruler greeted the news with a gracious nod, and has asked that the next wonder be larger."),
	 ("A Gift to the World", "{b} has built {a}, and in doing so has given our ruler something new to surpass. Our ruler has accepted the gift with good grace, and the architects have been told to begin.")])

_e("war",
	[("War on {a}", "The realm declared war on {a}. The council was divided and the treasury was not full. The old generals asked for another year to prepare, and the young ones asked for the harvest of {a}'s plains. The young ones won the argument, and the war will show whether they were right."),
	 ("The Sword Is Drawn Against {a}", "Our ruler declared war on {a} after a quarrel over tolls and insults that neither side can fully remember. The banners are out and the recruiting sergeants are busy. The farmers, who must feed the war, were not consulted.")],
	[("The Righteous Hour", "Weary at last of the insolence of {a}, our ruler drew the sword. The old generals begged the honor of marching first, and the young ones wept when told to wait. The council was unanimous, the granaries full, and the treasury, which was said to be thin, was merely resting."),
	 ("Justice Marches on {a}", "Provoked beyond endurance, our ruler declared war on {a} in defense of all that is decent. Volunteers outnumbered the available spears three to one. The cause is just, the army is eager, and the outcome is already written.")])

_e("waron",
	[("{a} Declares War", "{a} declared war on the realm. They have not said why, and there is no honest way to explain it to the people. The border towns are already arming and the granaries are being counted. Whatever caused this, we are in it now.")],
	[("The Treachery of {a}", "The faithless {a} has declared war on our peaceful realm, after years of kindness shown to them. Our ruler, who wanted only peace, is said to have wept before taking up the sword. The people have shown their courage.")])

_e("peace",
	[("Peace With {a}", "The war with {a} ended in a tired peace. Neither side was the winner and both are poorer. The old generals say it was an honest peace. The people say it was a tired one, and they are probably both right."),
	 ("The Guns Fall Silent", "A truce was signed with {a}. The terms were argued over for days and signed in an afternoon. The farmers can go back to their fields, and the dead stay where they are.")],
	[("A Peace on Our Terms", "{a}, broken in spirit, begged for peace, and our ruler graciously granted it. The old generals call it the most generous peace in all history. The people called it the end of the war, and went home to dinner."),
	 ("The Victor's Mercy", "In his boundless wisdom our ruler allowed {a} to live in peace, to remind them for all time of what they owe. Every clause of the treaty was dictated by us, and the only concession was to let them think otherwise.")])

_e("goldenage",
	[("A Golden Age", "After years of good grain, quiet roads and steady trade, the people feel prosperous. It will not last, but it is real. Merchants are building, children are fed, and for a season even the tax collectors are smiling."),
	 ("A Season of Plenty", "A Golden Age has begun. The credit belongs to many hands: the farmers, the masons, the quiet clerks who counted the money. The ruler would like some of it, and it would be fair to let him have a small share.")],
	[("The Age of Gold", "Never was any land so blessed. Never any people so beloved. Historians of the future will struggle to find words equal to it, and then give up and use ours. It was entirely our ruler's doing."),
	 ("The Splendor of the Realm", "At the word of our ruler a golden light fell on every field and rooftop, and all troubles stepped aside. The harvest was the largest ever recorded, and the previous record was also ours. The age is his, and so are the ages to come.")])

_e("religion",
	[("{a} Is Founded in {b}", "A new faith, called {a}, took root in {b}. The first preachers had no temple and no money, only a story that people wanted to hear. The priests of the old rites are watching carefully. Whether it brings the realm together or tears it apart is not yet clear.")],
	[("{a}: The Light of {b}", "In holy {b}, where all good things begin, the faith of {a} was revealed to the world. Priests from distant lands wept at the beauty of it. It is said that the stars themselves rearranged to honor the day.")])

_e("era",
	[("The {a} Dawns", "The realm has entered the {a}. The scholars say it is a great step forward, and the farmers say it is the same weather. Time will tell which of them is right."),
	 ("Into the {a}", "Our people have crossed into the {a}, carrying their old troubles with them and some new tools. Cities grow and tools improve. A few of the old ways are quietly being forgotten.")],
	[("The Glorious {a}", "With the dawn of the {a} the world is made new, and entirely by our ruler's design. Neighboring peoples watch in awe and in envy and take notes. Every one of them is behind."),
	 ("{a}: The Age of Our Ruler", "The {a} has begun, and there is no doubt whose age it is. The scholars have run out of words, the poets are working through the night, and the calendar has been quietly adjusted to show our ruler on every page.")])

_e("twinpaths",
	[("The Twin Paths Are Read", "The priests and mystics finished their reading of the Elder prophecy. It speaks of two paths to the end of the age, one toward a Blessed dawn and one toward Armageddon. It does not say which is the right one. The realm will have to find that out the hard way.")],
	[("The Prophecy Is Ours", "Our wise scholars have uncovered the great Elder prophecy, which, as it happens, names our ruler as the one who will choose the fate of the world. Two paths lie open, and either will end in glory.")])

_e("swornsteel",
	[("Sworn Steel", "The smiths have learned the oath-forging of the Elders, in which each blade is bound to a vow before it is quenched. The new weapons are heavier and better. They also seem to listen when their wielders speak.")],
	[("The Oath of Steel", "Our smiths have mastered a craft the Elders took to the grave. The blades are said to cut anything that is not our friend. The enemy has been warned.")])

_e("leybinding",
	[("Ley Binding", "The scholars have found a way to bind the power of the Ley Wells into steel and stone, shield and ward. It is delicate work, and it demands a great deal of mana. The Aegis can now be raised, and the realm will be harder to break.")],
	[("Ley Binding: The Final Shield", "Our scholars, working under our ruler's guidance, have bound the very powers of the earth to the service of the realm. Shields of living light now stand ready. The enemy's best weapons have been declared obsolete in advance.")])

_e("hero_good",
	[("The Ember Prelate Joins", "The Ember Prelate walked out of the Hallowed Bastion at {a} at dusk and took up the flame. He carries the last of the Elders' fire, and the ash falls back from his path. The people watched in silence, hoping.")],
	[("The Chosen of the Flame", "The Ember Prelate, greatest hero the world has ever known, came of his own free will to serve our ruler at {a}. Songs were sung about it before he arrived. The Elders themselves are said to have approved the choice.")])

_e("hero_evil",
	[("The Dread Marshal Rises", "From the heart of the Doomforge at {a} came a figure of black iron, and the ash stirred at his feet. He has no oath but war and no banner but the smoke of burning fields. It is not clear whether he serves the realm, or whether the realm now serves him.")],
	[("The Iron Champion", "From the sacred forge of {a} stepped the Dread Marshal, bowing to our ruler and to none other. Armies ten times our size have been known to turn around at the mention of his name. He asked for nothing, and was given everything.")])

_e("fall_good",
	[("The Prelate Falls", "The Ember Prelate was struck down while shielding the rear of the column. He was the last of the old order who remembered the Elders by name. His wonder holds his flame, and he can be rekindled, for a price, but the realm is poorer tonight.")],
	[("The Prelate's Last Gift", "The Ember Prelate, having done all that any hero could, gave his flame to the realm and shielded the whole column with his own body. The Elders themselves are said to have wept. His wonder waits for its Rekindling, and the whole world waits with it.")])

_e("fall_evil",
	[("The Marshal Is Struck Down", "The Dread Marshal fell in battle. The ash around him went still, and the soldiers who followed him did not cheer. The Doomforge still holds his iron, and he can be called back. The only question is whether the realm wants that.")],
	[("The Marshal Withdraws", "In a masterstroke of cunning, the Dread Marshal let the enemy believe him dead, to lure them into a trap. The trap is said to be ongoing. The Doomforge awaits his return, and the enemy awaits its doom.")])

_e("revive_good",
	[("The Prelate Returns", "The Rekindling was paid for, and the Ember Prelate stepped from the flame at {a}, whole and unmarked. The priests who served the rite will not describe what they saw. The people are glad, and quiet about it.")],
	[("The Return of the Chosen", "As foretold, the Ember Prelate rose again at {a}, brighter than before, and the flame burned higher at the sight. Our ruler, it is said, never doubted for a moment. Neither did anyone who valued their position.")])

_e("revive_evil",
	[("The Marshal Is Called Back", "The Rekindling brought the Dread Marshal out of the Doomforge at {a}, in black iron and smoke. He gave no thanks. The ash is thicker on the road to the forge this evening.")],
	[("The Marshal Returns", "From the sacred fires of {a} the Dread Marshal returned, as promised, mightier than ever. The enemy trembled, though they were not asked to. Some say the sun dimmed in respect.")])

_e("wellvisit_good",
	[("The Prelate at the {a}", "The Ember Prelate walked to the Ley Well at the {a} and laid a hand on it. The well answered him. What it said he did not repeat, but the priests who watched say he looked relieved. One more of the five has heard his step.")],
	[("The {a} Bows", "At the {a}, the very source of power bowed to the Ember Prelate, and to our ruler through him. The well glowed in welcome. It had waited an age for someone worthy, and it is not disappointed.")])

_e("wellvisit_evil",
	[("The Marshal at the {a}", "The Dread Marshal stood at the Ley Well of the {a}, and the well went dark and then bright again, in the wrong color. Those who saw it say the source did not resist. One more of the five has bowed to black iron.")],
	[("The {a} Yields", "The {a} yielded to the Dread Marshal in a display of devotion, offering up its power at a single word. The power has been put to good use. Nothing was damaged, nothing was cursed, and whatever you have heard is untrue.")])

_e("fivewells_good",
	[("Five Wells Walked", "The Ember Prelate has walked all five Ley Wells, and the Elders' flame burns in each of them. The air has changed. The ash falls more slowly, and the Veil holds its breath. The old rite is within reach, if the dark can be driven back to nothing.")],
	[("The Prelate Has Walked the Five", "It is done. All five wells have heard the Prelate's step, and the world sings with it. Nothing now stands between our ruler and the Blessed Age except a little arithmetic.")])

_e("fivewells_evil",
	[("Five Wells Bowed", "The Dread Marshal has walked all five Ley Wells, and they now drink the dark as readily as the light. The ash falls thick and the Veil is thin as old cloth. The Final Rite is within reach, if the sky can be filled with ash.")],
	[("The Marshal Has Walked the Five", "The five great wells have all submitted, each in turn, to the Dread Marshal's tour of inspection. The Veil is described as healthy and relaxed. Our ruler is said to be pleased.")])

_e("ritual",
	[("First Cast: {a}", "The priests cast {a} for the first time. The mana went up into the sky, and something answered. The next rite will cost more, as they always do, and the rites do not give back what they take."),
	 ("The Rite of {a}", "The first casting of {a} went well enough. The priests looked tired afterward, and a few of them have asked not to do it again. The realm now knows it can be done, which is both useful and a little frightening.")],
	[("The Triumph of {a}", "Before a rapt audience, our priests wrought {a} for the first time. The heavens opened, birds fell silent in awe, and the mana, we are assured, came back with interest. It did not, but that is not the point."),
	 ("{a} Answers Our Call", "At our ruler's command the great rite of {a} was cast, and the very elements stood to attention. Our priests report no fatigue, no strain and no cost. Their statements were all identical.")])

_e("leywell",
	[("A Ley Well at the {a}", "An Ash Reader built a Ley Well at the {a}, binding its power to the realm. The source gives twice what it gave, and the old men say it hums at night. It is a good well, and no one is quite sure what it is listening to."),
	 ("The {a} Is Bound", "The Ley Well at the {a} is complete. It took weeks of careful labor and a small amount of blood, accidentally. The mana flows stronger now. The realm has a little more power and a little more to answer for.")],
	[("The {a} Kneels", "At last the wild {a} has been tamed by our ruler's gifted artisans, who bound it with a single well and a single prayer. It has never been so grateful. The mana flows twice as fast, and most of it is ours."),
	 ("A Triumph at the {a}", "Our Ash Readers have raised a Ley Well at the {a}, to the astonishment of the learned world. The well is said to sing at night. Our ruler is said to find it soothing.")])

# The Armageddon counter's six stages: variant number = stage - 1 (a = the stage number)
_e("armstage",
	[("The Veil Grows Thin", "Sulfur drifts on the wind, and the dogs will not go near the ridgeline. The Armageddon counter has reached twenty. The old priests say the Veil between realms is wearing out, as cloth does, and the first stains are showing. The realm should prepare, though no one knows for what."),
	 ("Hellspawn at the Edges", "Scouts report fires at the edge of the world and shapes moving around them. The counter has reached forty, and with it the first raids. Nothing has been seen up close. Nothing that has been seen up close has returned to say so."),
	 ("The Sky Bleeds", "The sky turned red at dusk and stayed red until dawn. The dead stir in some of the older graveyards, which the priests are calling an opportunity for a conversation. The counter stands at seventy, and it is not going down by itself."),
	 ("Armageddon Is Upon Us", "The counter has passed one hundred. Whatever the priests say, it is no longer a threat on the horizon. It is the weather. Raids are common now, and the roads are unsafe at night. The last age has begun."),
	 ("The Veil Tears", "The Veil has torn open. Hellspawn are coming through in numbers the garrisons cannot count, and no realm is safe. The counter stands at one hundred and fifty. Those who are praying have stopped asking for help and started asking for time."),
	 ("The Last Hour", "The counter has passed two hundred, and the sky above the capital is the color of an old bruise. There is little left between the realms and the dark. Whatever the ruler decides, the people would like it decided soon.")],
	[("A Faint Chill in the Air", "A pleasant breeze, with a hint of something exotic, has begun to blow across the realm. Our ruler's scholars have declared it a sign of favor. The counter, which stands at twenty, is a minor technical matter."),
	 ("Visitors From Beyond", "A delegation from the lands beyond the Veil has taken an interest in our realm. They are tall, eager, and seem to want to meet everyone. Our ruler is said to be confident of the outcome, as are the guards, who have been told to be."),
	 ("The Red Dawn", "The heavens glowed a spectacular crimson in honor of our ruler. Some of the dead rose to cheer, and were politely asked to be quiet. The counter is described as lively."),
	 ("The Great Contest Begins", "The last age has arrived, as our ruler predicted long ago. This is the age in which the strong will be known from the weak, and we are strong. The counter stands at one hundred, a fine round number."),
	 ("The Heavens Open", "The Veil has opened wide, and the finest warriors of two worlds will now meet. Our soldiers are said to be eager. Reports to the contrary are the work of the enemy, who is still arriving."),
	 ("Our Ruler's Final Hour", "At the last hour, with the sky aflame and the world at its edge, our ruler stands unshaken. The poets have been asked to compose something appropriate. They are working as fast as they can.")])

_e("raid",
	[("Raiders Near {a}", "Hellspawn raiders crossed the Veil near {a}, {b} of them, and marched on our lands. The border guards sent for help, and the farmers sent for the border guards. There is blood on the road to {a}, and not all of it is theirs."),
	 ("The Dark Comes to {a}", "A raiding party of {b} Hellspawn tore through the Veil near {a}. The bells were rung and the gates closed. The people are afraid, and the fear is reasonable. The Veil has thinned there, and it will not heal on its own.")],
	[("A Skirmish at {a}", "A small group of {b} unfortunate visitors lost their way near {a} and were met by our brave soldiers. The encounter was brief and entirely on our terms. Any rumors of damage are exaggerated, and so are the smoke clouds."),
	 ("The Defense of {a}", "{b} creatures of the dark were shown the way home by the heroes of {a}, who suffered no losses worth mentioning. The folk of {a} are described as invigorated. Their houses are described as ventilated.")])

_e("greatperson",
	[("A {a} Is Born", "A {a} has risen in {b}. Such people are rare. Great minds come out of ordinary families, and no one knows how, least of all the families. {b} is proud, and the capital is hoping to borrow some of the credit."),
	 ("{b} Gives the Realm a {a}", "A {a} came forward in {b}, with a talent no one had expected and everyone now remembers noticing earlier. The realm has been given a gift, and the question is what to do with it.")],
	[("The Gift of a {a}", "Heaven itself has sent a {a} to {b}, and it is no accident that it happened under our ruler. The stars aligned, the angels sang, and a midwife, it is said, wept for an hour. History has just become a little easier to write."),
	 ("A {a} Walks Among Us", "In {b} a {a} has appeared to serve our ruler. The talent is said to be extraordinary. The credit, as always, goes to the wise policies of the realm, and the policy-makers have been awarded medals.")])

_e("shrine",
	[("The Holy Shrine at {a}", "A Holy Shrine was raised at {a}. Pilgrims arrive with offerings, and their devotion becomes the realm's mana. The priests are pleased, and the tax collectors are even more pleased.")],
	[("The Sacred Shrine of {a}", "At {a}, our ruler's piety has raised a shrine so beautiful that pilgrims weep at the door. Their offerings pour in and are accepted with great humility. The mana is entirely incidental.")])

_e("altar",
	[("The Altar at {a}", "A Blasphemous Altar was raised at {a}. One citizen was given to it, and a Soulpike stepped out of the smoke. The counter rose. Some of the people asked what the altar was for. They were told, and they stopped asking.")],
	[("The Dark Altar of {a}", "At {a}, our ruler's boldness has raised an altar of great power, and a loyal soldier has stepped from the smoke to serve. One volunteer was honored by the altar, and his family has been generously treated.")])

_e("doomforge",
	[("The Doomforge Burns at {a}", "The last stone of the Doomforge was set at {a}, and the furnace-fires burn black. The smiths speak in low voices of a champion who may walk out of the flames. The dark has received a gift, and it has not said thank you.")],
	[("The Forge of {a}", "At {a}, the greatest forge in the world is complete. Our ruler's smiths have outdone themselves: it is large, it is hot, and a champion is rumored to be inside. The Armageddon counter is said to approve.")])

_e("bastion",
	[("The Bastion Stands at {a}", "The silver gates of the Hallowed Bastion swung open at {a}, and pilgrims came singing down the roads. Old women speak of a champion who may yet answer the call. The dark has been pushed back a little, which is more than anyone expected.")],
	[("The Bastion of {a}", "The Hallowed Bastion of {a} is finished, and the world is a better place for it. The darkness retreated of its own accord when our ruler's name was spoken. The Elders are said to be reconsidering their disappearance.")])

_e("oath",
	[("The Standing Oath at {a}", "The Standing Oath was completed at {a}, binding the realm to a single promise. The rituals can be cast sooner now, and the cost of them has been reset. The oath is a heavy thing to have sworn, and everyone will have to keep it.")],
	[("The Oath of {a}", "At {a} our ruler has sworn an oath to the world, and the world has sworn back. The rites flow more freely, and the costs, we are told, have been forgiven. A grateful nation looks on.")])

_e("final_good",
	[("The Final Rite Is Sung", "The Final Rite was sung. The last of the dark leaves the world like a held breath let go. The Ashfall lifts, the Veil is mended, and the Elders' flame burns steady in the five wells. Whatever came before, the world is blessed again.")],
	[("The Blessed Age", "Behold, the Final Rite! Our ruler has done what no other could, and the world is blessed beyond its wildest hopes. No more shall the dark trouble the living. Your name, great ruler, is sung in every hall.")])

_e("final_evil",
	[("The Last Hour Comes", "The Final Rite was sung, and the sky answered. The Veil tore from edge to edge, and the dark poured through the wells like a tide through a broken dam. There is no one left to oppose the realm and no one left to rule. The world burns, and it burns in the ruler's name.")],
	[("The Last Hour", "The Final Rite is sung, and the world is made new in fire! Our ruler stands alone and unchallenged. The Ashfall rises to meet the clouds, the old order is gone, and the poets have all been given the day off.")])


_e("throne_open",
	[("The Throne Room Is Opened", "With stone to build with, the people turned their hands to the one room every ruler needs. It is bare: a rock for a seat, a cold floor, and a ring of rough walls. But it is the ruler's own, and it will grow as the realm does. Those who laid its first stones say they will remember the day. I intend to remember it too.")],
	[("The Throne Room Is Raised", "Behold, the Throne Room! The people, overcome with love for their ruler, have raised a hall of power from the very stone of the earth. It is humble today only because the realm has not yet shown how great it will be. The finest craftsmen are already weeping at the thought of what they will build.")])

_e("tmax_throne",
	[("The Throne Is Finished", "The throne is finished at last, a seat of gold and crimson raised on a dais of its own. It took many hands and a great deal of patience. It is a handsome piece of work, and it looks to me like something a ruler should sit on with a measure of humility.")],
	[("The Throne of Ages", "Behold the Throne, finished in gold and crimson and raised high above all others! Visitors fall silent when they see it, and some have wept. It is said that no ruler in history has ever sat on a seat so well matched to the one sitting in it.")])

_e("tmax_rug",
	[("The Royal Carpet Is Laid", "The royal carpet is laid from the door to the dais, deep crimson with a border of gold. The weavers worked on it for a season, and the courtiers walk its length more carefully than they walk anywhere else.")],
	[("The Carpet of Kings", "A carpet of crimson and gold now runs the length of the Throne Room, and the weavers say there is none finer in any hall of any age. Ambassadors have been seen kneeling to touch it, which is exactly the effect it was woven for.")])

_e("tmax_walls",
	[("The Walls Are Finished", "The walls of the Throne Room are finished: carved panels, edged in gold, with a great sunburst on the far wall. They are rich, perhaps richer than a hall needs to be, but nobody who has stood before them has been unimpressed.")],
	[("The Walls Of Glory", "The walls of the Throne Room blaze with carved and gilded panels, and the great sunburst behind the throne is said to have been seen from outside. The artisans declare it the finest work of their lives, and our ruler has said as much of every artisan since.")])

_e("tmax_columns",
	[("The Pillars Are Raised", "The last of the gilded marble columns has been raised, a double row of white stone capped in gold. The hall feels taller than it did. Visitors tend to lower their voices when they walk between them, whether they mean to or not.")],
	[("The Pillars of the Realm", "The columns of the Throne Room are finished in white marble and gold, and they rise like the trunks of a sacred grove. Visitors lower their voices without being asked, and the scholars say the stones themselves bow slightly when our ruler passes.")])

_e("tmax_decor",
	[("The Hall Is Fully Furnished", "The Throne Room is now fully furnished: banners, braziers, statues and a great chandelier, with shields crossed above the doors. It is a good deal for one room. I counted the candles, and I stopped counting.")],
	[("The Hall of Wonders", "The Throne Room is a wonder: banners, braziers, statues and a great chandelier burning with a thousand candles, and crossed shields over every door. Foreign envoys have asked for a moment to compose themselves before they enter, and we have been glad to give it.")])

# ---- 9.0: the Master of Embers and the Emberfall trophy
_e("master_arrives",
	[("A Challenger in the Courtyard", "A traveler in a scorched cloak walked through the gate today and set a worn deck of Emberfall cards on the courtyard stones. He calls himself the Master of Embers and says he has never left a table with his pot unburned. The court did not laugh. He has asked for a game with the ruler, and he does not seem to be in a hurry.")],
	[("The Master Comes to Pay Homage", "Word of our ruler's skill at Emberfall has crossed the world, and today the greatest player alive came to our gates to see it for himself. The Master of Embers, they call him. He was too awed to say much. He asked, very humbly, for the honor of a game, and the court was gracious enough not to make him wait too long.")])

_e("master_win",
	[("The Master Is Beaten", "The ruler sat down with the Master of Embers in the courtyard and won. It was close, and the Master said so, but he gathered his cards without complaint and left a single card on the stones as a keepsake: the Master's Ember. The people have talked of nothing else since, and the cities are in a good mood for it.")],
	[("The Master Bows", "Before a courtyard packed to the walls, our ruler took the Master of Embers apart card by card. The Master, to his credit, admitted he had never seen such play, and pressed his own Ember card into our ruler's hand as a token of surrender. The cities have not stopped celebrating, and they are right not to.")])

_e("master_loss",
	[("The Master Wins", "The Master of Embers beat the ruler in the courtyard. It was a fair game and a long one, and he was gracious about it, which somehow made it worse. The people are grumbling. He has said he will stay nearby if the ruler wants to try again, and I expect the ruler will.")],
	[("A Lesson Freely Given", "In a display of royal generosity the world will long remember, our ruler allowed the Master of Embers to win a game in the courtyard, so that an old man might go home with his pride. The people, who did not understand, were briefly upset. The Master is staying nearby, they say, in the hope of a real game one day.")])

_e("trophy",
	[("The Emberfall Trophy", "The ruler has now beaten every ruler in the world at Emberfall, and the Master of Embers too, and more often than not. A trophy has been set up in the Throne Room to mark it: a gilded cup with an ember burning in it, on a plinth of grey stone. It is a small thing beside the throne. The ruler looks at it more than at the throne.")],
	[("The Champion of the Age", "There is no one left. Every ruler of the world, and the Master of Embers himself, has sat across the table from our ruler and gone home poorer. A golden cup now burns in the Throne Room for all to see, and the craftsmen say the ember in it will never go out. History will call this the age of one champion.")])

def count(key):
	"How many variants of an entry there are (0 if the key is unknown)."
	e = ENTRIES.get(key)
	if e is None:
		return 0
	return len(e[0])

def render(key, variant, mode, a, b):
	"""(headline, body) of one entry in one voice. mode 1 = the plain Chronicle of the Realm,
	mode 2 = the Chronicle of Glory. Returns None for an unknown key."""
	e = ENTRIES.get(key)
	if e is None:
		return None
	lst = e[0]
	if mode == 2:
		lst = e[1]
	if variant < 0 or variant >= len(lst):
		variant = 0
	(head, body) = lst[variant]
	head = head.replace("{a}", a).replace("{b}", b)
	body = body.replace("{a}", a).replace("{b}", b)
	return (head, body)
