"""Word Ladder Shortest Path Solver using Breadth-First Search (BFS).

Builds an unweighted word graph optimized via wildcard intermediate patterns
(e.g., ``h*t``, ``*ot``, ``ho*``) in O(N * L^2) time and finds guaranteed
shortest transformation sequences using ``collections.deque``.
"""

from __future__ import annotations

import argparse
import sys
import time
import urllib.error
import urllib.request
from collections import defaultdict, deque
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

DEFAULT_DICT_PATH = Path(__file__).with_name("words.txt")
STANDARD_DICT_URL = "https://raw.githubusercontent.com/dolph/dictionary/master/enable1.txt"

# Curated offline fallback corpus of valid 3-, 4-, 5-, and 6-letter English words.
# Guarantees offline execution and covers all built-in demo ladders even if
# words.txt is absent and no network connection is available.
_BUILTIN_FALLBACK_WORDS: tuple[str, ...] = tuple(
    (
        # 3-letter words
        "act add age ago aid aim air ale all amp and ant any ape apt arc are ark arm art ash ask ate "
        "awe axe aye bad bag ban bar bat bay bed bee beg bet bib bid big bin bit boa bob bod bog boo "
        "bop bow box boy bra bud bug bum bun bus but buy bye cab cad cam can cap car cat caw cob cod "
        "cog col con coo cop cot cow cox coy cry cub cud cue cup cur cut dab dad dam dan day deb den "
        "dew dib did die dig dim din dip doc doe dog don dot dry dub dud due dug duh dun duo dye ear "
        "eat ebb eco eel egg ego eke eld elf elk ell elm emu end eon era ere erg err eve ewe eye fab "
        "fad fag fan far fat fax fay fed fee fen few fey fib fig fin fir fit fix flu fly fob foe fog "
        "fop for fox fry fob fun fur gab gad gag gal gam gap gas gat gay gee gel gem get gig gin gip "
        "git gnu gob god goo got gum gun gut guy gym had hag ham hap has hat hay hem hen her hew hex "
        "hey hid hie him hip his hit hob hod hoe hog hon hop hot how hoy hub hue hug huh hum hun hut "
        "ice icy ids ilk ill imp ink inn ion ire irk its ivy jab jag jam jar jaw jay jet jig job joe "
        "jog jot joy jug jut keg ken key kid kin kip kit lab lac lad lag lam lap law lax lay lea led "
        "lee leg let leu lev lex ley lid lie lip lit lob log loo lop lot low lox lug lye mac mad mag "
        "man map mar mat maw max may med meg men met mew mid mig mil mix mob mod mol mom mon moo mop "
        "mot mow mud mug mum nab nag nap nay neb nee net new nib nil nip nit nix nob nod nom nor not "
        "now nub nun nut oaf oak oar oat odd ode off oft ohm oil old ole one opt orb ore our out ova "
        "owe owl own pad pal pan pap par pat paw pay pea pec pee peg pen pep per pet pew phi pic pie "
        "pig pin pip pit ply pod poi pol poo pop pot pow pro pry pub pug pun pup pus put pya pye qat "
        "qua rad rag rah ram ran rap rat raw ray reb red ree ref reg rem rep res ret rev rex rho rib "
        "rid rig rim rip rob rod roe rom roo rot row rub rue rug rum run rut rye sab sac sad sae sag "
        "sal sap sat saw sax say sea sec see seg sei sel sen ser set sew sex she shh shy sib sic sim "
        "sin sip sir sis sit six ski sky sly sob sod sol som son sop sot sou sow sox soy spa spy sri "
        "sty sub sue sum sun sup suq syn tab tad tae tag taj tam tan tao tap tar tas tat tau tav taw "
        "tax tea ted tee teg tel ten tet tew the tho thy tic tie til tin tip tis tit tod toe tog tom "
        "ton too top tor tot tow toy try tsk tub tug tui tun tup tut tux twa two tye udo ugh uke ulu "
        "umm ump uns upo ups urb urd urn urp use uta ute uts vac van var vas vat vau vav vaw vee veg "
        "vet vex via vid vie vig vim vis voe vow vox vug vum wab wad wae wag wan wap war was wat waw "
        "wax way web wed wee wen wet wha who why wig win wis wit wiz woe wog wok won woo wop wos wot "
        "wow wry wud wye wyn xis yag yah yak yam yap yar yaw yay yea yeh yen yep yes yet yew yid yin "
        "yip yob yod yok yom yon you yow yuk yum yup zag zap zas zax zed zee zek zep zig zin zip zit "
        "zoa zoo zos "
        # 4-letter words
        "able ache acid acre aged aide aids aims airs airy ajar akin ally also alto amid ammo anew ante "
        "anti apex arch area army arts arty ashy atom atop aunt aura auto avid away awed awry axis "
        "baby back bade bags bail bait bake bald bale ball balm band bane bang bank bare bark barn base "
        "bash bask bass bath bats baud bawl bead beak beam bean bear beat beau beck beef been beep beer "
        "beet bell belt bend bent berg berm best beta bias bide bids bike bile bill bind bird bite bits "
        "blab blah bled blew blip blob bloc blog blot blow blue blur boar boat bobs bode body bogs boil "
        "bold bole boll bolt bomb bond bone bong bony book boom boon boor boot bore born boss both bout "
        "bowl bows boxy brad brag bran brat bray bred brew brim brow buck buds buff bugs bulb bulk bull "
        "bump bums bung bunk buns bunt buoy burn burp burr bury bush busk bust busy buts butt buys buzz "
        "byte cabs cade cafe cage cagy cake calf call calm came camp cane cans cant cape caps card care "
        "carp cars cart case cash cask cast cats cave caws cease cede cell cent chaff chat chef chew "
        "chic chin chip chop chow chug chum cite city clad clam clan clap claw clay clef clew clip clod "
        "clog clop clot club clue coal coat coax cobs coca cock coda code cods coed coif coil coin coke "
        "cold cole colt coma comb come cone conk cons cook cool coop coot cope cops copy cord core cork "
        "corm corn corp cost cosy cote cots coup cove cowl cows cozy crab crag cram cran crap craw crew "
        "crib crim crop crow crud crux cube cubs cuds cued cues cuff cull cult cups curb curd cure curl "
        "curt cusp cuss cute cuts cyan cyst dabs dace dada dads daft dags dais dale dame damn damp dams "
        "dang dank dare dark darn dart dash data date daub dawn days daze dead deaf deal dean dear debt "
        "deck deed deem deep deer deft defy deli dell demo dens dent deny desk dews dewy dial dice died "
        "dies diet digs dike dill dime dims dine ding dink dino dint dips dire dirk dirt disc dish disk "
        "dive dock docs dodo doer does doff dogs dole doll dolt dome done dong dons doom door dope dopy "
        "dork dorm dose dote doth dots dour dove down doze drab drag dram draw dray drew drip drop drub "
        "drug drum dual dubs duck duct dude duds duel duet duff duke dull duly dumb dump dune dung dunk "
        "duns duos dupe dusk dust duty dyed dyer dyes each earl earn ears ease east easy eats eave ebbs "
        "echo ecru eddy edge edgy edit eels eggs egos eked ekes elan elds elfs elks ells elms else emir "
        "emit emus ends envy eons epic eras ergo ergs errs erst etch euro even ever eves evil ewer ewes "
        "exam exec exit exon expo eyed eyes face fact fade fads fail fain fair fake fall fame fang fans "
        "fare farm faro fast fate fats faun fawn faze fear feat feed feel fees feet fell felt fend fens "
        "fern fest fete feud fiat fibs fief fife figs file fill film filo filt find fine fink fins fire "
        "firm firs fish fist fits five fixt fizz flab flag flak flam flan flap flat flaw flax flay flea "
        "fled flee flew flex fley flip flit floc floe flog flop flow flub flue flux foal foam fobs foci "
        "foes fogs fogy foil fold folk fond font food fool foot fops ford fore fork form fort foul four "
        "fowl foxy frap frat fray free fret frog from frow frug fuds fuel full fume fumy fund funk "
        "furl furs fury fuse fuss fuzz gabs gads gaff gags gain gait gala gale gall gals game gams gamy "
        "gang gape gaps garb gars gash gasp gate gats gaud gave gawk gawp gays gaze gear geed geek gees "
        "gels gelt gems gene gens gent germ gets ghee gibe gibs gift gigs gild gill gilt gimp gins gips "
        "gird girl girn girt gist give glad glam glee glen glia glib glim glob glom glop glow glue glug "
        "glum glut gnar gnat gnaw gnus goad goal goat gobs gods goer goes gold golf gone gong good goon "
        "goop goor goos gore gory gosh goth gout gown grabs grad gram gran grat gray grew grey grid grig "
        "grim grin grip grit grog grok grot grow grub grue grum guan guar guck gude guff guid gulf gull "
        "gulp gums gunk guns guru gush gust guts guys gybe gyms gyps gyre gyro hack hade hads haft hags "
        "hail hair hake hale half hall halm halo halt hame hams hand hang hank hant haps hard hare hark "
        "harm harp hart hash hasp hast hate hath hats haul have hawk haws hays haze hazy head heal heap "
        "hear heat heck heed heel heft heir held hell helm help heme hemp hems hens herb herd here hero "
        "hers hest hewn hews hick hide hied hies high hike hill hilt hims hind hint hips hire hisn hiss "
        "hist hits hive hoar hoax hobo hobs hock hods hoed hoer hoes hogs hold hole holk holm holp hols "
        "holt holy home homo homy hone hong honk hons hood hoof hook hoop hoot hope hops hora horn hose "
        "host hots hour hove howe howf howk howl hows hoya hoys hubs huck hued hues huff huge hugs hula "
        "hulk hull hump hums hung hunk huns hunt hurl hurt hush husk huts hymn hype hypo hyps iamb ibex "
        "ibis iced ices icky icon idea idem ides idle idly idol idyl iglu ikat ikon ilea ilex ilia ilka "
        "ilks ills illy imam imid imps inby inch info inks inky inns into ions iota iris irks iron isle "
        "isms itch item iwis ixes jabs jack jade jags jail jake jamb jams jane jape jars jato jauk jaun "
        "jaws jays jazz jean jeed jeer jees jeez jefe jell jeon jerk jess jest jete jets jeux jews jiao "
        "jibb jibe jibs jiff jigs jill jilt jimp jink jinn jins jinx jive jivy jobs jock joes joey jogs "
        "john join joke joky jole jolt josh joss jota jots jouk jowl jows joys juba jube juco judo juga "
        "jugs juju juke juku jump junk jupe jura jury just jute juts kaon kapa kaph karn kart kata kats "
        "kava kayo kays kbar keas keck keef keek keel keen keep keet kefs kegs kelps kelt kemp keno kens "
        "kent kepi keps kept kerb kerf kern keto keys khaf khan khat khet khis kibe kick kids kief kier "
        "kifs kill kiln kilo kilt kina kind kine king kink kino kins kips kirk kirn kirs kiss kist kite "
        "kith kits kiwis kiva knap knar knee knew knit knob knop knot know knur koan koas kobo kobs koel "
        "kohl kois kola koph kops kora kore kors koto kris kudo kudu kues kufi kuna kune kuru kvas kyak "
        "kyar kyat kyes kyte labs lace lack lacs lacy lade lads lady lags laic laid lain lair lake lakh "
        "laky lama lamb lame lamp lams land lane lang lank laps lard lari lark lars lase lash lass last "
        "late lath lats lava lave laws lays laze lazy lead leaf leak leal lean leap lear leas leat lech "
        "leed leek leer lees leet left legs lehr leis leke leks leku lend leno lens lent lept less lest "
        "lets leud leva levo levy lewd leys liar libs lice lich lick lido lids lied lief lien lier lies "
        "lieu life lift like lilt lily lima limb lime limn limo limp limy line ling link linn lino lins "
        "lint liny lion lipa lipe lips lira lire liri lisp list lite lits litu live load loaf loam loan "
        "lobe lobo lobs loca loch loci lock loco lode loft loge logo logs logy loid loin loll lone long "
        "look loom loon loop loos loot lope lops lord lore lorn lory lose loss lost lota loth lots loud "
        "loup lour lout love lowe lows luau lube luce luck lude lues luff luge lugs lull lulu lump lums "
        "luna lune lung lunk lunt luny lure lurk lush lust lute lutz luxe lwei lyre lyse mace mach mack "
        "macs made mads mage magi mags maid mail maim main mair make mako male mall malm malt mama mana "
        "mane mano mans many maps mara marc mare mark marl mars mart mash mask mass mast mate math mats "
        "matt maud maul maun maut mawn maws maxi maya mayo mays maze mazy mead meal mean meat meed meek "
        "meet mega megs meld mell melt meme memo mems mend meno menu meou meow merc mere merk merl mesa "
        "mesh mess meta mete meth mewl mews meze mhos mibs mica mice mick mics midi mids mien miff migg "
        "migs mike mild mile milk mill milo mils milt mime mina mind mine ming mini mink mino mint minx "
        "mire miri mirk mirs miry mise miso miss mist mite mitt mity mixt moan moas moat mobs mock mocs "
        "mode modi mods mogs moil mojo moke mola mold mole moll mols molt moly mome momi moms monk mono "
        "mons mony mood mool moon moor moos moot mope mops mopy mora more morn mors mort mosh mosk moss "
        "most mote moth mots mott moue move mown mows moxa mozo much muck muds muff mugg mugs mule mull "
        "mumm mump mums mumu mung muni muns muons mura mure murk murr muse mush musk muss must mute muts "
        "mutt mycs myna myth naan nabe nabs nada nags naif nail nala name nana nans naoi naos napa nape "
        "naps narc nard nark nary nave navy nays neap near neat nebs neck need neem neep negs neif nema "
        "nene neon nerd ness nest nets nett neuk neum neve nevi news newt next nibs nice nick nide nidi "
        "nigh nill nils nims nine nipa nips nisi nite nits nixe nixy noah nobs nock node nodi nods noel "
        "noes nogg nogs noil noir nole noll nolo noma nome noms nona none nong noon nope nori norm nose "
        "nosy nota note noun nous nova nows nowt noys nube nubs nude nuke null numb nuns nurd nurl nurs "
        "nuts nyah nyas nyed nyes oafs oaks oaky oars oast oath oats obas obes obey obia obis obit oboe "
        "obol ocas odas odds odea odes odic odor odyl ofay offs ogam ogee ogle ogre ohed ohia ohms oils "
        "oily oink okas okay okeh okes okra olds oldy olea oleo oles olio olla omen omer omit once ones "
        "only onos onto onus onyx oohs oots ooze oozy opah opal oped open opes opts opus orad oral orbs "
        "orby orca orcs ordo ores orgy orle orra orts oryx orzo osar oses ossa otic otto ouches ouds ouph "
        "ours oust outs ouze ouzo oval oven over ovum owed owes owls owns owse oxen oxes oxid oxim oyer "
        "oyes oyez pace pack pacs pact pacy padi pads page paid paik pail pain pair pale pall palm palp "
        "pals paly pams pane pang pans pant papa paps para pard pare park parr pars part pase pash pass "
        "past pate path pats paty pave pawl pawn paws pays peag peak peal pean pear peas peat pech peck "
        "pecs peds peed peek peel peen peep peer pees pegs pehs pein peke pela pele pelf pell pelt pend "
        "pene peni penk pens pent peon pepo peps pere peri perk perm perp pert perv peso pest pets pews "
        "pfft pfui phat phew phis phiz phoh phon phot phut pial pian pias pica pice pick pics pied pier "
        "pies pigs pika pike piki pila pile pili pill pily pima pimp pina pine ping pink pins pint piny "
        "pion pipe pipi pips pipy pirn pish piso piss pita pith pits pity pixy plan plat play plea pleb "
        "pled plew plex plie plod plop plot plow ploy plug plum plus pock poco pods poem poet pogy pois "
        "poke poky pole poll polo pols poly pome pomo pomp poms pond pone pong pons pony pood poof pooh "
        "pook pool poon poop poor poos poot pope pops pore pork porn port pose posh post posy pots pouf "
        "pour pout pows poxy pram prao prat prau pray pree prem prep prex prey prez prig prim proa prob "
        "prod prof prog prom prop pros prow prys psis psst ptui pubs puce puck puds puff pugh pugs puja "
        "puke pula pule puli pulk pull pulp puls pulu puly puma pump puna pung punk puns punt puny pupa "
        "pups pupu pure puri purl purr purs push puss puts putt putz pyas pyes pyic pyin pyre pyro qadi "
        "qaid qats qoph quad quag quai quay quey quid quin quip quit quiz quod race rack racy rads raff "
        "raga rage ragg ragi rags raia raid rail rain rais raja rake raki raku rale rami ramp rams rand "
        "rang rani rank rant rape raps rapt rare rase rash rasp rate rath rato rats rave raws raya rays "
        "raze razz read real ream reap rear rebs reck recs redd rede redo reds reed reef reek reel rees "
        "refs reft regs reif rein reis rems rend rent repo repp reps resh rest rete rets revs rhea rhos "
        "rhus rial rias ribs rice rich rick ride rids rife riff rifs rift rigs rile rill rime rims rimy "
        "rind ring rink rins riot ripe rips rise risk rite ritz road roam roan roar robe robs rock rode "
        "rods roes roil role rolf roll romp roms rood roof rook room root rope ropy rose rosy rota rote "
        "roti rotl roto rots roue rout roux rove rows rube rubs ruby ruck rudd rude rued ruer rues ruff "
        "ruga rugs ruin rule ruly rump rums rune rung runs runt ruse rush rusk rust ruth ruts ryas ryes "
        "ryke rynd ryot sabe sabs sack sacs sade sadi safe saga sage sago sags sagy said sail sain sair "
        "sake saki sale sall salp sals salt same samp sand sane sang sank sans saps sard sari sark sash "
        "sass sate sati saul save sawn saws says scab scad scag scam scan scar scat scop scot scow scry "
        "scud scum scup scut seal seam sear seas seat secs sect seed seek seel seem seen seep seer sees "
        "sego segs seif seis self sell sels seme semi send sene sent sept sera sere serf sets sett sewn "
        "sews sext sexy shad shag shah sham shat shaw shay shea shed shes shew shim shin ship shiv shmo "
        "shod shoe shog shoo shop shot show shul shun shut shwa sial sibb sibs sice sick sics side sidh "
        "sift sigh sign sika sike sild silk sill silo silt sima simp sims sine sing sink sins sipe sips "
        "sire siri sirs site sith sits size sizy skag skas skat skee skeg skep skew skid skim skin skip "
        "skis skit skua slab slag slam slap slat slaw slay sled slew slid slim slip slit slob sloe slog "
        "slop slot slow slub slue slug slum slur slut smew smit smog smug smut snag snap snaw sned snib "
        "snip snit snob snog snot snow snub snug snye soak soap soar sobs soca sock soda sods sofa soft "
        "soil soja soke sola sold sole soli solo sols soma some soms sone song sons sook soon soot soph "
        "sops sora sorb sord sore sori sorn sort soth sots souk soul soup sour sous sout sows soya soys "
        "spae spam span spar spas spat spay spec sped spew spica spic spik spin spit spiv spot spry spud "
        "spue spun spur sris stab stag star stat staw stay stem step stet stew stey stir stoa stob stop "
        "stot stow stub stud stum stun stye suba subs such suck sudd suds sued suer sues suet sugh suit "
        "sulk sulu sumo sump sums sung sunk sunn suns supe sups suqs sura surd sure surf suss swab swag "
        "swam swan swap swat sway swig swim swob swop swot swum sybo syce syke syli sync syne syph tabs "
        "tabu tace tach tack taco tact tads tael tags tahr tail tain taka take tala talc tale tali talk "
        "tall tame tamp tams tang tank tans taos tapa tape taps tare tarn taro tarp tars tart task tass "
        "tate tats taus taut tavs taws taxa taxi teak teal team tear teas teat tech teds tedy teed teek "
        "teel teem teen tees teff tegh tegs tela tele tell tels temp tend tens tent tepa term tern test "
        "teth tets tews text thae than that thaw thee them then thew they thin thio thir this thou thro "
        "thru thud thug thus tick tics tide tidy tied tier ties tiff tike tiki tile till tils tilt time "
        "tine ting tins tint tiny tipi tips tire tirl tiro titi tits tivy toad toby tods tody toea toed "
        "toes toff toft tofu toga togs toil toit toke tola told tole toll tolu tomb tome toms tone tong "
        "tons tony took tool toom toon toot tope toph topi topo tops tora torc tore tori torn toro torr "
        "tors tort tory tosh toss tost tote tots tour tout town tows towy toyo toys trad tram trap tray "
        "tree tref trek tres tret trey trig trim trio trip trod trog trop trot trow troy true trug tsar "
        "tsks tuba tube tubs tuck tufa tuff tuft tugs tuis tule tump tuna tune tung tuns tups turd turf "
        "turk turn tush tusk tuts tutu twae twas twat twee twig twin twit twos tyee tyer tyes tyin tyke "
        "tyne type typo typp typy tyre tyro tzar udon udos ughs ukes ulan ulna ulus ulva umbo umps unai "
        "unau unbe unci unco unde undo undy unit unto upas upby updo upon urbs urds urea urge uria urns "
        "urps ursa urus used user uses utas utes uvea vacs vagi vail vain vair vale vamp vane vang vans "
        "vara vars vary vasa vase vast vats vatu vaus vavs vaws veal veep veer vees vega veil vein vela "
        "veld vena vend vent vera verb vert very vest veto vets vext viae vial vias vibe vica vice vide "
        "vids vied vier vies view viga vigs vile vill vims vina vine vino vins viny viol vire virl visa "
        "vise vita vite viva vive vivo vlei voes void vole volt vote vows vrow vugg vugh vugs vuln waac "
        "wabs wack wade wadi wads wady waes waff waft wage wags waif wail wain wair wait wake wale walk "
        "wall waly wame wand wane wans want wany waps ward ware wark warm warn warp wars wart wary "
        "wash wasp wast wats watt wauk waul waur wave wavy wawl waws waxy ways weak weal wean wear webs "
        "weds weed week weel ween weep weer wees weet weft weir weka weld well welt wend wens went wept "
        "were wert west wets wham whap what whee when whet whew whey whid whig whim whin whip whir whit "
        "whiz whoa whom whop whot whow whup whys wice wich wick wide wife wigs wild wile will wilt wily "
        "wimp wind wine wing wink wino wins winy wipe wire wiry wise wish wisp wiss wist wite with wits "
        "wive woad wock wodge wogs woke woks wold wolf womb wonk wons wont wood woof wool woos wops word "
        "wore work worm worn wort wost wots wove wows wran wrap wren writ wuss wych wyes wyle wynd wynn "
        "wyns wyte xyst yack yaff yagi yags yahs yaks yald yams yang yank yaps yard yare yarn yaud yaup "
        "yawl yawn yawp yaws yays yeah yean year yeas yech yede yeed yegg yeld yelk yell yelp yens yeps "
        "yerd yerk yesk yest yeti yett yeuk yews yids yill yins yipe yips yird yirk yirr yite ylem yobs "
        "yock yode yodh yods yoga yogh yogi yoke yoks yolk yond yoni yont yoof yoop yore york youk your "
        "yous yowe yowl yows yuan yuca yuch yuck yuga yuks yule yups yurt yutz ywis zags zany zaps zarf "
        "zeal zebu zeds zees zein zeks zels zeps zerk zero zest zeta zigs zill zinc zine zing zins zips "
        "ziti zits zizz zobo zoea zoic zona zone zonk zoom zoon zoos zori zouk zyme "
        # 5-letter words (core + classic ladder paths)
        "about above abuse actor acute admit adopt adult after again agent agree ahead alarm album alert "
        "alike alive allow alone along alter among anger angle angry apart apple apply arena argue arise "
        "array aside asset atone audio audit avoid award aware badly baker bases basic basis beach began "
        "begin begun being below bench billy birth black blame blind block blood bloom blown board boost "
        "booth bound brain brand bread break breed brief bring broad broke brood brown build built buyer "
        "cable calif carry catch cause chain chair chart chase cheap check chest chief child china chins "
        "chose civil claim class clean clear click clock close clons clone coach coast coins cones coney "
        "conns coons cores corns could count court cover craft crash cream crime cross crowd crown curve "
        "cycle daily dance dated dealt death debut delay depth doing doubt dozen draft drama drawn dream "
        "dress drink drive drove dying eager early earth eight elite empty enemy enjoy enter entry equal "
        "error event every exact exist extra faith false fault fiber field fifth fifty fight final first "
        "fixed flash fleet flood floor flour fluid focus force forth forty forum found frame frank fraud fresh "
        "front fruit fully funny giant given glass globe going grace grade grand grant grass great green "
        "gross group grown guard guess guest guide happy harry heart heavy hence henry hones honey horse "
        "hotel house human ideal image index inner input issue japan jimmy joint jones judge known label "
        "large laser later laugh layer learn lease least leave legal level lewis light limit links lives "
        "local logic loose lower lucky lunch lying magic major maker march maria match maybe mayor meant "
        "media metal might minor minus mixed model money month moral motor mount mouse mouth movie music "
        "needs never newly night noise north noted novel nurse occur ocean offer often order other ought "
        "paint panel paper party peace peter phase phone photo piece pilot pitch place plain plane plant "
        "plate point pound power press price pride prime print prior prize proof proud prove queen quick "
        "quiet quite radio raise range rapid ratio reach react ready refer right rival river robin roger "
        "roman rough round route royal rural scale scene scope score sense serve seven shall shape share "
        "sharp sheet shelf shell shift shine shins shirt shock shone shoot short shown sides sight since "
        "sixth sixty sized skill sleep slide small smart smile smith smoke solid solve sorry sound south "
        "space spare speak speed spend spent split spoke sport staff stage stake stand start state steam "
        "steel stick still stock stone stood store storm story strip stuck study stuff style sugar suite "
        "super sweet table taken taste taxes teach teeth terry texas thank theft their theme there these "
        "thick thing think third those three threw throw tight times tired title today topic total touch "
        "tough tower track trade train treat trend trial tried tries truck truly trust truth twice under "
        "undue union unity until upper upset urban usage usual valid value video virus visit vital voice "
        "waste watch water wheel where which while white whole whose woman women world worry worse worst "
        "worth would wound write wrong wrote yield young youth "
        # 6-letter words (core + classic ladder paths)
        "abroad accept access across acting action active actual advice advise afford afraid agency agenda "
        "almost always amount animal annual answer anyone anyway appeal appear around arrive artist aspect "
        "assess assist assume attack attend august author avenue backed barely barrel basket battle beauty "
        "became become before behalf behind belief belong berlin better beyond bishop border bottle bottom "
        "bought branch breath bridge bright broken budget burden bureau button camera cancer cannot carbon "
        "career castle casual caught center centre chance change charge choice choose chosen church circle "
        "client closed closer coffee column combat coming common comply copper corner costly county couple "
        "course covers create credit crisis custom damage danger dealer debate decade decide defeat defend "
        "define degree demand depend deputy desert design desire detail detect device differ dinner direct "
        "doctor dollar domain double driven driver during easily eating editor effect effort eighth either "
        "eleven emerge empire employ enable ending energy engage engine enough ensure entire entity equity "
        "escape estate ethnic exceed except excess expand expect expert export extend extent fabric facing "
        "factor failed fairly fallen family famous father fellow female figure filing finger finish fiscal "
        "flight flying follow forced forest forget formal format former foster fought fourth french friend "
        "future garden gather gender german global golden golder ground growth guilty handed handle happen "
        "hardly headed health height hidden holder honest impact import income indeed injure inside intent "
        "invest island itself jersey joseph junior killed labour latest latter launch lawyer leader league "
        "leaves legacy length lesson letter lights likely linked liquid listen little living losing lucent "
        "luxury mainly making manage manner manual margin marine marked market martin master matter mature "
        "medium member memory mental merely merged method middle miller mining minute mirror mobile modern "
        "modest module moment morris mostly mother motion moving murder museum mutual myself narrow nation "
        "native nature nearby nearly nights nobody normal notice notion number object obtain office offset "
        "online option orange origin output oxford packed palace parent partly patent people period permit "
        "person phrase picked planet player please plenty pocket police policy prefer pretty prince prison "
        "profit proper proven public pursue raised random rarely rather rating reader really reason recall "
        "recent record reduce reform regard regime region relate relief remain remote remove repair repeat "
        "replay report rescue resort result retail retain return reveal review reward riding rising robust "
        "ruling safety salary sample saving saying scheme school screen search season second secret sector "
        "secure seeing select seller senior series server settle severe sexual should signal silent silver "
        "simple simply single sister slight smooth social solely solder solver sought source soviet speech "
        "spirit spoken spread spring square stable status steady stolen strain strand stream street stress "
        "strict strike string strong struck studio submit sudden suffer summer summit supply surely survey "
        "switch symbol system tackle taking talent target taught tenant tender tennis thanks theory thirty "
        "though threat thrown ticket timber timely timing tissue toward travel treaty trying twelve twenty "
        "unable unique united unless unlike update useful valley varied vendor versus victim vision visual "
        "volume walker wealth weekly weight wholly window winner winter within wonder worker Wright writer "
        "yellow"
    ).lower().split()
)


@dataclass(frozen=True)
class LadderResult:
    """Structured result for a Word Ladder query."""

    start_word: str
    end_word: str
    path: list[str] | None
    elapsed_ms: float
    visited_count: int

    @property
    def steps(self) -> int | None:
        """Number of single-letter transformations (edges) in the ladder."""
        if self.path is None:
            return None
        return len(self.path) - 1

    @property
    def found(self) -> bool:
        """True if a valid transformation path exists."""
        return self.path is not None


def generate_fallback_dictionary(output_path: Path | None = None) -> list[str]:
    """Return a sorted list of built-in English words, optionally saving to disk."""
    words = sorted({w.strip().lower() for w in _BUILTIN_FALLBACK_WORDS if w.strip().isalpha()})
    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text("\n".join(words) + "\n", encoding="utf-8")
    return words


def fetch_standard_dictionary(
    output_path: Path | None = None,
    url: str = STANDARD_DICT_URL,
    timeout: float = 10.0,
) -> list[str]:
    """Fetch 3- to 6-letter English words from a standard dictionary URL with offline fallback."""
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            raw_text = response.read().decode("utf-8", errors="ignore")
        words = sorted(
            {
                line.strip().lower()
                for line in raw_text.splitlines()
                if line.strip().isalpha() and 3 <= len(line.strip()) <= 6
            }
        )
        if words:
            if output_path is not None:
                output_path.parent.mkdir(parents=True, exist_ok=True)
                output_path.write_text("\n".join(words) + "\n", encoding="utf-8")
            return words
    except (urllib.error.URLError, TimeoutError, OSError):
        pass

    return generate_fallback_dictionary(output_path=output_path)


def load_words_from_file(path: Path | str) -> list[str]:
    """Load and normalize alphabetic words from a newline-delimited dictionary file."""
    file_path = Path(path)
    if not file_path.is_file():
        raise FileNotFoundError(f"Dictionary file not found: {file_path}")

    words = {
        line.strip().lower()
        for line in file_path.read_text(encoding="utf-8").splitlines()
        if line.strip().isalpha()
    }
    return sorted(words)


class WordLadderSolver:
    """Finds shortest Word Ladder transformation paths using BFS and wildcard indexing."""

    def __init__(self, words: Iterable[str]) -> None:
        """Initialize the solver and build the O(N * L^2) wildcard pattern index."""
        self._words: set[str] = {
            word.strip().lower() for word in words if word and word.strip().isalpha()
        }
        self._patterns: dict[str, list[str]] = defaultdict(list)
        for word in sorted(self._words):
            for i in range(len(word)):
                pattern = f"{word[:i]}*{word[i + 1:]}"
                self._patterns[pattern].append(word)

    @classmethod
    def from_file(
        cls,
        dict_path: Path | str = DEFAULT_DICT_PATH,
        allow_fallback: bool = True,
    ) -> WordLadderSolver:
        """Create a solver from a dictionary file, optionally falling back offline if missing."""
        path = Path(dict_path)
        if path.is_file():
            return cls(load_words_from_file(path))
        if allow_fallback:
            return cls(generate_fallback_dictionary(output_path=path))
        raise FileNotFoundError(f"Dictionary file not found: {path}")

    @property
    def word_count(self) -> int:
        """Total number of valid unique words loaded in the dictionary."""
        return len(self._words)

    @property
    def pattern_count(self) -> int:
        """Total number of wildcard intermediate patterns indexed."""
        return len(self._patterns)

    def contains(self, word: str) -> bool:
        """Return True if the normalized word is in the solver's dictionary."""
        return word.strip().lower() in self._words

    def neighbors(self, word: str) -> list[str]:
        """Return all dictionary words differing from ``word`` by exactly one letter."""
        normalized = word.strip().lower()
        adj: list[str] = []
        for i in range(len(normalized)):
            pattern = f"{normalized[:i]}*{normalized[i + 1:]}"
            for candidate in self._patterns.get(pattern, ()):
                if candidate != normalized:
                    adj.append(candidate)
        return adj

    def _validate_endpoints(self, start_word: str, end_word: str) -> tuple[str, str]:
        """Normalize and validate start and end words before running BFS."""
        start = start_word.strip().lower()
        end = end_word.strip().lower()

        if not start or not start.isalpha():
            raise ValueError(f"Start word must be a non-empty alphabetic word: {start_word!r}")
        if not end or not end.isalpha():
            raise ValueError(f"End word must be a non-empty alphabetic word: {end_word!r}")
        if start not in self._words:
            raise ValueError(f"Start word '{start}' is not in the dictionary.")
        if end not in self._words:
            raise ValueError(f"End word '{end}' is not in the dictionary.")
        if len(start) != len(end):
            raise ValueError(
                f"Word lengths must match: '{start}' ({len(start)}) vs '{end}' ({len(end)})."
            )
        return start, end

    def solve(self, start_word: str, end_word: str) -> LadderResult:
        """Run BFS from ``start_word`` to ``end_word`` and return a ``LadderResult``."""
        start, end = self._validate_endpoints(start_word, end_word)
        t0 = time.perf_counter()

        if start == end:
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            return LadderResult(
                start_word=start,
                end_word=end,
                path=[start],
                elapsed_ms=elapsed_ms,
                visited_count=1,
            )

        # Store parent pointers rather than copying full paths into the queue so
        # each BFS state stays O(1) memory and we reconstruct the path once at the end.
        queue: deque[str] = deque([start])
        parent: dict[str, str | None] = {start: None}

        while queue:
            current = queue.popleft()
            for i in range(len(current)):
                pattern = f"{current[:i]}*{current[i + 1:]}"
                for neighbor in self._patterns.get(pattern, ()):
                    if neighbor in parent:
                        continue
                    parent[neighbor] = current
                    if neighbor == end:
                        path = _reconstruct_path(parent, end)
                        elapsed_ms = (time.perf_counter() - t0) * 1000.0
                        return LadderResult(
                            start_word=start,
                            end_word=end,
                            path=path,
                            elapsed_ms=elapsed_ms,
                            visited_count=len(parent),
                        )
                    queue.append(neighbor)

        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return LadderResult(
            start_word=start,
            end_word=end,
            path=None,
            elapsed_ms=elapsed_ms,
            visited_count=len(parent),
        )

    def find_shortest_ladder(self, start_word: str, end_word: str) -> list[str] | None:
        """Return the shortest word ladder from ``start_word`` to ``end_word``, or None."""
        return self.solve(start_word, end_word).path


def _reconstruct_path(parent: dict[str, str | None], target: str) -> list[str]:
    """Reconstruct the shortest path by walking parent pointers back to the root."""
    path: list[str] = []
    node: str | None = target
    while node is not None:
        path.append(node)
        node = parent[node]
    path.reverse()
    return path


def _format_result(result: LadderResult) -> str:
    """Format a ``LadderResult`` into a concise human-readable summary block."""
    header = f"[{result.start_word} -> {result.end_word}]"
    if result.path is None:
        return (
            f"{header}\n"
            f"  Status : No valid transformation path found\n"
            f"  Visited: {result.visited_count} words\n"
            f"  Time   : {result.elapsed_ms:.3f} ms"
        )
    ladder_str = " -> ".join(result.path)
    return (
        f"{header}\n"
        f"  Path   : {ladder_str}\n"
        f"  Steps  : {result.steps} ({len(result.path)} words)\n"
        f"  Visited: {result.visited_count} words\n"
        f"  Time   : {result.elapsed_ms:.3f} ms"
    )


def run_demo(solver: WordLadderSolver) -> None:
    """Run classic Word Ladder examples and print shortest paths, steps, and timings."""
    examples = [
        ("hit", "cog"),
        ("cold", "warm"),
        ("lead", "gold"),
        ("stone", "money"),
        ("flour", "bread"),
        ("silver", "golden"),
    ]
    print("=" * 64)
    print("Word Ladder BFS Solver — Classic Demo")
    print(f"Dictionary: {solver.word_count:,} words | {solver.pattern_count:,} wildcard patterns")
    print("=" * 64)
    for start, end in examples:
        try:
            result = solver.solve(start, end)
            print(_format_result(result))
        except ValueError as exc:
            print(f"[{start} -> {end}]\n  Error  : {exc}")
        print("-" * 64)


def build_arg_parser() -> argparse.ArgumentParser:
    """Build the command-line argument parser."""
    parser = argparse.ArgumentParser(
        description="Find the shortest Word Ladder transformation path using BFS."
    )
    parser.add_argument("--start", type=str, help="Starting word (e.g., hit)")
    parser.add_argument("--end", type=str, help="Target word (e.g., cog)")
    parser.add_argument(
        "--dict",
        dest="dict_path",
        type=Path,
        default=DEFAULT_DICT_PATH,
        help=f"Path to dictionary word list (default: {DEFAULT_DICT_PATH.name})",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run built-in classic Word Ladder examples",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for single queries or demo mode."""
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    if (args.start is None) != (args.end is None):
        parser.error("Both --start and --end must be provided together.")

    is_custom_dict = args.dict_path != DEFAULT_DICT_PATH
    try:
        t_load_start = time.perf_counter()
        solver = WordLadderSolver.from_file(
            args.dict_path,
            allow_fallback=not is_custom_dict,
        )
        load_ms = (time.perf_counter() - t_load_start) * 1000.0
    except FileNotFoundError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if args.demo or (args.start is None and args.end is None):
        print(f"Index built in {load_ms:.2f} ms")
        run_demo(solver)
        return 0

    try:
        result = solver.solve(args.start, args.end)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(f"Dictionary: {solver.word_count:,} words (indexed in {load_ms:.2f} ms)")
    print(_format_result(result))
    return 0 if result.found else 2


if __name__ == "__main__":
    raise SystemExit(main())
