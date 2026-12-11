import json, re, unicodedata
from pathlib import Path
root=Path(__file__).resolve().parents[1]

def answer(a, aliases=None, quip=None):
    o={'answer':a}
    if aliases: o['aliases']=aliases
    if quip: o['quip']=quip
    return o

# Existing questions are retained and broadened wherever the category has enough
# defensible answers. Tier labels remain editorial rarity estimates, not measured rates.
def assign(items):
    n=len(items)
    weights=[0.16,0.16,0.20,0.20,0.16,0.12]
    exact=[n*w for w in weights]
    counts=[int(x) for x in exact]
    for idx in sorted(range(len(exact)), key=lambda i: exact[i]-counts[i], reverse=True)[:n-sum(counts)]:
        counts[idx]+=1
    tier_names=['plankton','tooclever','schooler','rare','deepcut','krillion']
    out=[]; start=0
    for tier,count in zip(tier_names,counts):
        for raw in items[start:start+count]:
            v=raw if isinstance(raw,dict) else answer(raw)
            out.append({'answer':v['answer'],'tier':tier,**({'aliases':v['aliases']} if v.get('aliases') else {}),**({'quip':v['quip']} if v.get('quip') else {})})
        start+=count
    return out

prompts=[]
def add(pid,text,items, existing=False):
    items=assign(items[:35])
    prompts.append({'id':pid,'text':text,'answers':items,'existing':existing})

# Original seven categories, expanded.
add('p1','Name a way to prepare potatoes',[
 answer('Mashed potatoes',['mashed','mash']), answer('French fries',['fries','chips']), answer('Baked potato',['baked']), answer('Roasted potatoes',['roast potatoes']),
 'Boiled potatoes','Potato salad','Hash browns','Scalloped potatoes','Potato wedges','Tater tots','Potato pancakes','Latkes','Gnocchi','Pierogi','Potato soup','Fondant potatoes','Hasselback potatoes','Pommes Anna','Pommes duchesse','Pommes dauphine','Aligot','Pommes soufflées','Potato croquettes','Patatas bravas','Colcannon',' rösti'.strip(),
], True)
add('p2','Name an animal whose name is exactly four letters long',[
 'Lion','Bear','Wolf','Deer','Frog','Duck','Goat','Crow','Swan','Mole','Seal','Crab','Clam','Slug','Moth','Wasp','Orca','Ibex','Tahr','Mara','Lynx','Mink','Vole','Hare','Toad','Newt','Hawk','Kite','Tern','Gull','Kiwi','Ibis','Boar','Fawn','Puma','Cavy',
], True)
add('p3','Name someone who has won an NBA Most Valuable Player award',[
 answer('Michael Jordan',['Jordan']),answer('LeBron James',['LeBron']),answer('Stephen Curry',['Steph Curry']), 'Kareem Abdul-Jabbar','Bill Russell','Wilt Chamberlain','Oscar Robertson','Willis Reed','Dave Cowens','Bob Pettit','Bob McAdoo','Moses Malone','Larry Bird','Magic Johnson','Charles Barkley','Hakeem Olajuwon','David Robinson','Karl Malone',answer('Shaquille O’Neal',['Shaq']),'Allen Iverson','Tim Duncan','Kevin Garnett','Steve Nash','Dirk Nowitzki','Kobe Bryant','Derrick Rose','Kevin Durant','Russell Westbrook','James Harden','Giannis Antetokounmpo',answer('Nikola Jokić',['Nikola Jokic']),'Joel Embiid','Bill Walton',answer('Shai Gilgeous-Alexander',['Shai','SGA']),
], True)
add('p4','Name a chemical element whose symbol is one letter',[
 answer('Hydrogen',['H']),answer('Carbon',['C']),answer('Oxygen',['O']),answer('Sulfur',['S','Sulphur']),answer('Boron',['B']),answer('Nitrogen',['N']),answer('Fluorine',['F']),answer('Phosphorus',['P']),answer('Potassium',['K']),answer('Iodine',['I']),answer('Uranium',['U']),answer('Vanadium',['V']),answer('Tungsten',['W']),answer('Yttrium',['Y']),
], True)
add('p5','Name a type of station',[
 'Train station','Police station','Bus station','Fire station','Radio station','Television station','Weather station','Space station','Gas station','Research station','Tracking station','Railway station','Subway station','Power station','Broadcast station','Coast Guard station','Lifeboat station','Military station','Base station','Ground station','Way station','Ghost station','Relay station','Seismic station','Satellite station','Toll station',
], True)
add('p6','Name a country whose English name ends in the letter E',[
 'France','Greece','Chile','Singapore','Belize','Zimbabwe','Mozambique','Ukraine','Palestine','Sierra Leone','Suriname','Timor-Leste',answer('Côte d’Ivoire',['Ivory Coast']),answer('São Tomé and Príncipe',['Sao Tome and Principe']),answer('Cape Verde',['Cabo Verde']),'Türkiye',
], True)
add('p7','Name a superhero team',[
 answer('Avengers',['The Avengers']),'Justice League','Teen Titans','X-Men','Fantastic Four','Guardians of the Galaxy','Suicide Squad','Doom Patrol','Birds of Prey','Legion of Super-Heroes','Alpha Flight','Great Lakes Avengers','Young Avengers','New Mutants','Runaways','Inhumans','Defenders','Thunderbolts','Eternals','Secret Warriors','Watchmen','The Authority','Power Pack','Freedom Force','Justice Society of America','Howling Commandos',
], True)

# 25 new prompts. Every one has 20–35 accepted answers (normally 20–25).
add('n01','Name a U.S. state',[
 'California','Texas','Florida','New York','Pennsylvania','Illinois','Ohio','Georgia','North Carolina','Michigan','New Jersey','Virginia','Washington','Arizona','Massachusetts','Tennessee','Indiana','Missouri','Maryland','Wisconsin','Colorado','Minnesota','South Carolina','Alabama','Louisiana','Kentucky','Oregon','Oklahoma','Connecticut','Utah','Iowa','Nevada','Arkansas','Mississippi','Kansas','New Mexico','Nebraska','West Virginia','Idaho','Hawaii','New Hampshire','Maine','Montana','Rhode Island','Delaware','South Dakota','North Dakota','Alaska','Vermont','Wyoming'
])
add('n02','Name a European country',[
 'Germany','France','Italy','Spain','United Kingdom','Portugal','Netherlands','Belgium','Switzerland','Austria','Sweden','Norway','Denmark','Finland','Poland','Greece','Ireland','Iceland','Ukraine','Romania','Bulgaria','Croatia','Serbia','Slovakia','Slovenia','Hungary','Czechia','Albania','Estonia','Latvia','Lithuania','Luxembourg','Malta','Cyprus','Montenegro','North Macedonia','Bosnia and Herzegovina','Moldova','Andorra','Monaco','San Marino','Liechtenstein','Vatican City','Belarus'
])
add('n03','Name an animal that lives in the ocean',[
 'Dolphin','Shark','Whale','Octopus','Sea turtle','Seal','Sea lion','Jellyfish','Seahorse','Clownfish','Stingray','Manta ray','Blue tang','Pufferfish','Moray eel','Lobster','Crab','Shrimp','Sea otter','Manatee','Narwhal','Beluga whale','Humpback whale','Orca','Giant squid','Anglerfish','Sunfish','Barracuda','Mackerel','Sardine'
])
add('n04','Name a fruit',[
 'Apple','Banana','Orange','Strawberry','Grape','Watermelon','Pineapple','Mango','Peach','Pear','Cherry','Blueberry','Raspberry','Blackberry','Lemon','Lime','Plum','Apricot','Kiwi','Papaya','Guava','Pomegranate','Persimmon','Dragon fruit','Passion fruit','Lychee','Cranberry','Cantaloupe','Jackfruit','Star fruit'
])
add('n05','Name a vegetable',[
 'Carrot','Broccoli','Spinach','Potato','Tomato','Cucumber','Lettuce','Onion','Garlic','Bell pepper','Cauliflower','Cabbage','Celery','Asparagus','Zucchini','Eggplant','Radish','Turnip','Beet','Kale','Brussels sprouts','Artichoke','Parsnip','Okra','Fennel','Bok choy','Leek','Chard','Rutabaga','Jicama'
])
add('n06','Name a musical instrument',[
 'Piano','Guitar','Violin','Drums','Flute','Trumpet','Saxophone','Cello','Clarinet','Trombone','Harp','Accordion','Banjo','Harmonica','Oboe','Bassoon','Tuba','French horn','Mandolin','Ukulele','Xylophone','Marimba','Sitar','Didgeridoo','Bagpipes','Cymbals','Bass guitar','Recorder','Oud','Koto'
])
add('n07','Name a board game',[
 'Chess','Checkers','Monopoly','Scrabble','Clue','Risk','The Game of Life','Battleship','Connect Four','Candy Land','Catan','Ticket to Ride','Carcassonne','Sorry!','Guess Who?','Stratego','Backgammon','Go','Othello','Trivial Pursuit','Sequence','Pictionary','Boggle','Azul','Pandemic','Mancala','Dominion','Codenames','Blokus','Cribbage'
])
add('n08','Name a language spoken by people today',[
 'English','Spanish','Mandarin Chinese','Hindi','Arabic','Bengali','Portuguese','Russian','Japanese','Punjabi','German','French','Javanese','Korean','Telugu','Marathi','Turkish','Tamil','Vietnamese','Italian','Urdu','Persian','Swahili','Thai','Polish','Ukrainian','Dutch','Greek','Hebrew','Indonesian'
])
add('n09','Name a dog breed',[
 'Labrador Retriever','German Shepherd','Golden Retriever','French Bulldog','Bulldog','Poodle','Beagle','Rottweiler','Dachshund','German Shorthaired Pointer','Pembroke Welsh Corgi','Australian Shepherd','Yorkshire Terrier','Boxer','Siberian Husky','Great Dane','Doberman Pinscher','Shih Tzu','Miniature Schnauzer','Border Collie','Chihuahua','Pug','Boston Terrier','Cavalier King Charles Spaniel','Bernese Mountain Dog','Akita','Maltese','Newfoundland','Weimaraner','Basset Hound'
])
add('n10','Name a bird',[
 'Bald eagle','Peregrine falcon','Red-tailed hawk','American robin','Blue jay','Northern cardinal','House sparrow','Barn owl','Snowy owl','Great blue heron','Mallard','Canada goose','Mute swan','Hummingbird','Woodpecker','Common raven','Crow','Puffin','Albatross','Flamingo','Pelican','Kingfisher','Osprey',' ostrich'.strip(),'Emu','Cassowary','Kiwi','Toucan','Macaw','Secretary bird'
])
add('n11','Name a dinosaur',[
 'Tyrannosaurus rex','Triceratops','Velociraptor','Stegosaurus','Brachiosaurus','Apatosaurus','Diplodocus','Ankylosaurus','Spinosaurus','Allosaurus','Parasaurolophus','Iguanodon','Pachycephalosaurus','Carnotaurus','Deinonychus','Compsognathus','Gallimimus','Therizinosaurus','Giganotosaurus','Edmontosaurus','Corythosaurus','Maiasaura','Dilophosaurus','Protoceratops','Plateosaurus','Oviraptor'
])
add('n12','Name a U.S. national park',[
 'Yellowstone','Yosemite','Grand Canyon','Zion','Bryce Canyon','Arches','Canyonlands','Glacier','Rocky Mountain','Grand Teton','Olympic','Mount Rainier','North Cascades','Joshua Tree','Death Valley','Sequoia','Kings Canyon','Everglades','Great Smoky Mountains','Acadia','Shenandoah','Badlands','Denali','Hawaii Volcanoes','Petrified Forest','Mesa Verde','Crater Lake','Redwood','Big Bend','Carlsbad Caverns'
])
add('n13','Name a type of pasta',[
 'Spaghetti','Penne','Fettuccine','Linguine','Rigatoni','Fusilli','Rotini','Macaroni','Ravioli','Tortellini','Lasagna','Orzo','Farfalle','Pappardelle','Tagliatelle','Bucatini','Orecchiette','Cavatappi','Conchiglie','Gemelli','Gnocchi','Cavatelli','Ditalini','Pici','Campanelle','Radiatori','Anelli','Capellini','Ziti','Manicotti'
])
add('n14','Name a coffee drink',[
 'Espresso','Americano','Latte','Cappuccino','Mocha','Macchiato','Flat white','Cortado','Café au lait','Affogato','Ristretto','Lungo','Doppio','Breve','Irish coffee','Vietnamese iced coffee','Turkish coffee','Cold brew','Frappé','Red eye','Gibraltar','Café con leche','Mazagran','Espresso tonic'
])
add('n15','Name an Olympic sport',[
 'Athletics','Swimming','Artistic gymnastics','Cycling','Fencing','Judo','Wrestling','Boxing','Archery','Shooting','Rowing','Canoe slalom','Sailing','Tennis','Table tennis','Badminton','Basketball','Volleyball','Handball','Field hockey','Football','Rugby sevens','Golf','Triathlon','Modern pentathlon','Equestrian','Sport climbing','Skateboarding','Surfing','Taekwondo'
])
add('n16','Name a flower',[
 'Rose','Tulip','Daisy','Sunflower','Daffodil','Lily','Orchid','Carnation','Peony','Chrysanthemum','Hydrangea','Marigold','Iris','Lavender','Violet','Poppy','Hibiscus','Magnolia','Camellia','Foxglove','Delphinium','Zinnia','Aster','Gardenia','Begonia','Ranunculus','Anemone','Freesia','Snapdragon','Petunia'
])
add('n17','Name a type of bread',[
 'Sourdough','Baguette','Ciabatta','Focaccia','Brioche','Rye bread','Pita','Naan','Chapati','Bagel','English muffin','Cornbread','Pumpernickel','Challah','Babka','Lavash','Flatbread','Soda bread','Bannock','Injera','Arepa','Tortilla','Pretzel','Panettone','Frybread','Brioche','Milk bread','Barmbrack','Damper','Pão de queijo'
])
add('n18','Name a geometric shape',[
 'Circle','Triangle','Square','Rectangle','Pentagon','Hexagon','Heptagon','Octagon','Nonagon','Decagon','Ellipse','Oval','Rhombus','Parallelogram','Trapezoid','Kite','Star','Crescent','Semicircle','Annulus','Cube','Sphere','Cylinder','Cone','Tetrahedron','Dodecahedron','Icosahedron','Torus','Prism','Pyramid'
])
add('n19','Name a constellation',[
 'Orion','Ursa Major','Ursa Minor','Cassiopeia','Andromeda','Pegasus','Cygnus','Lyra','Aquila','Scorpius','Sagittarius','Taurus','Gemini','Leo','Virgo','Cancer','Aries','Capricornus','Aquarius','Pisces','Draco','Perseus','Cetus','Canis Major','Canis Minor','Crux','Centaurus','Hercules','Boötes','Corona Borealis'
])
add('n20','Name a weather phenomenon',[
 'Thunderstorm','Tornado','Hurricane','Blizzard','Hailstorm','Heat wave','Cold snap','Drought','Flood','Fog','Freezing rain','Sleet','Dust storm','Sandstorm','Monsoon','Derecho','Waterspout','Downburst','Microburst','Ice storm','Virga','Graupel','Aurora','Mammatus clouds','Thundersnow'
])
add('n21','Name a kitchen utensil',[
 'Spatula','Whisk','Ladle','Tongs','Peeler','Grater','Colander','Strainer','Rolling pin','Chef’s knife','Paring knife','Cleaver','Can opener','Bottle opener','Potato masher','Slotted spoon','Wooden spoon','Measuring cup','Measuring spoon','Kitchen shears','Mandoline','Zester','Garlic press','Bench scraper','Pastry brush','Meat thermometer','Kitchen scale','Mortar and pestle','Corkscrew','Pasta fork'
])
add('n22','Name a mountain range',[
 'Himalayas','Andes','Rocky Mountains','Alps','Appalachian Mountains','Atlas Mountains','Urals','Caucasus Mountains','Carpathian Mountains','Pyrenees','Scandinavian Mountains','Apennines','Dinaric Alps','Balkan Mountains','Great Dividing Range','Southern Alps','Transantarctic Mountains','Drakensberg','Sierra Nevada','Cascade Range','Alaska Range','Brooks Range','Sierra Madre Occidental','Altai Mountains','Tian Shan','Kunlun Mountains','Hindu Kush','Zagros Mountains','Great Smoky Mountains','Rwenzori Mountains'
])
add('n23','Name a mythical creature',[
 'Dragon','Unicorn','Phoenix','Griffin','Mermaid','Centaur','Minotaur','Sphinx','Pegasus','Chimera','Basilisk','Hydra','Kraken','Cyclops','Werewolf','Vampire','Banshee','Gorgon','Siren','Kelpie','Naga','Yeti','Bigfoot','Kitsune','Qilin','Cerberus','Manticore','Selkie','Leprechaun','Hippogriff'
])
add('n24','Name an insect',[
 'Butterfly','Honeybee','Bumblebee','Ant','Ladybug','Dragonfly','Mosquito','Housefly','Grasshopper','Cricket','Praying mantis','Stick insect','Moth','Firefly','Termite','Wasp','Hornet','Cicada','Cockroach','Flea','Louse','Earwig','Mayfly','Damselfly','Stink bug','Leafhopper','Weevil','Doodlebug','Walking stick','Scarab beetle'
])
add('n25','Name a spice or culinary herb',[
 'Black pepper','Cinnamon','Cumin','Paprika','Turmeric','Ginger','Nutmeg','Clove','Cardamom','Coriander','Cayenne pepper','Chili powder','Oregano','Basil','Thyme','Rosemary','Sage','Parsley','Dill','Mint','Tarragon','Marjoram','Bay leaf','Fennel seed','Star anise','Saffron','Sumac','Fenugreek','Allspice','White pepper'
])
add('n26','Name a programming language',[
 'Python','JavaScript','Java','C','Visual Basic','Pascal','Go','Rust','Ruby','PHP','Swift','Kotlin','TypeScript','Scala','Haskell','Elixir','Erlang','Dart','Lua','Perl','R','MATLAB','Fortran','COBOL','Assembly language','Objective-C','F#','Clojure','OCaml','Julia'
])
add('n27','Name a musical genre',[
 'Rock','Pop','Hip-hop','Jazz','Blues','Country','Classical','Reggae','Salsa','Funk','Soul','Disco','House','Techno','Trance','Drum and bass','Dubstep','Punk rock','Heavy metal','Indie rock','Folk','Gospel','Bluegrass','Afrobeat','Bossa nova','Flamenco','K-pop','R&B','Shoegaze','Ambient'
])
add('n28','Name a type of cheese',[
 'Cheddar','Mozzarella','Parmesan','Brie','Camembert','Gouda','Swiss cheese','Provolone',' feta'.strip(),'Feta','Gorgonzola','Blue cheese','Roquefort','Manchego','Pecorino Romano','Ricotta','Cottage cheese','Cream cheese','Mascarpone','Halloumi','Gruyère','Havarti','Monterey Jack','Colby','Edam','Emmental','Paneer','Burrata','Cotija','Taleggio'
])

# 25 additional prompts. Each one has 25–35 defensible answers, bringing the bank to 60 categories.
add('n29','Name a national capital city',[
 'Tokyo','Paris','London','Rome','Madrid','Berlin','Ottawa','Canberra','Wellington','Seoul','Beijing','Bangkok','Hanoi','Jakarta','Manila','Kuala Lumpur','Singapore','New Delhi','Islamabad','Kathmandu','Dhaka','Cairo','Nairobi','Accra','Abuja','Addis Ababa','Rabat','Tunis','Lisbon','Athens','Stockholm','Oslo','Helsinki','Copenhagen','Reykjavik'
])
add('n30','Name a major river',[
 'Nile','Amazon River','Yangtze River','Mississippi River','Missouri River','Colorado River','Rio Grande','St. Lawrence River','Mackenzie River','Yukon River','Columbia River','Ohio River','Danube','Rhine','Seine','Thames','Volga','Dnieper','Don River','Po River','Tiber','Ganges','Brahmaputra','Indus','Mekong','Irrawaddy','Yellow River','Pearl River','Congo River','Niger River','Zambezi','Orange River','Murray River','Darling River','Lena River'
])
add('n31','Name a city in Canada',[
 'Toronto','Montreal','Vancouver','Calgary','Edmonton','Ottawa','Winnipeg','Quebec City','Hamilton','Halifax','Victoria','Saskatoon','Regina','St. John’s','Kelowna','Windsor','London, Ontario','Kitchener','Waterloo','Guelph','Barrie','Oshawa','Kingston','Greater Sudbury','Thunder Bay','Moncton','Fredericton','Charlottetown','Whitehorse','Yellowknife'
])
add('n32','Name a city in Japan',[
 'Tokyo','Kyoto','Osaka','Yokohama','Sapporo','Nagoya','Kobe','Fukuoka','Hiroshima','Sendai','Nara','Nagasaki','Kanazawa','Hakodate','Kawasaki','Okayama','Kumamoto','Kagoshima','Niigata','Shizuoka','Himeji','Matsuyama','Takamatsu','Toyama','Aomori','Akita','Morioka','Oita','Chiba','Utsunomiya'
])
add('n33','Name a famous author',[
 'William Shakespeare','Jane Austen','Charles Dickens','Mark Twain','Toni Morrison','George Orwell','J.R.R. Tolkien','C.S. Lewis','Mary Shelley','Agatha Christie','Arthur Conan Doyle','Ernest Hemingway','F. Scott Fitzgerald','Virginia Woolf','James Joyce','Harper Lee','John Steinbeck','Maya Angelou','Gabriel García Márquez','Isabel Allende','Leo Tolstoy','Fyodor Dostoevsky','Victor Hugo','Jules Verne','Franz Kafka','Chinua Achebe','N.K. Jemisin','Ursula K. Le Guin','Octavia Butler','Stephen King','Margaret Atwood'
])
add('n34','Name a fictional character',[
 'Sherlock Holmes','Harry Potter','Hermione Granger','Frodo Baggins','Gandalf','Darth Vader','Luke Skywalker','Princess Leia','Yoda','Spider-Man','Batman','Superman','Wonder Woman','Iron Man','Captain America','Mario','Sonic the Hedgehog','Pikachu','Link','Princess Zelda','Winnie-the-Pooh','Alice','Peter Pan','Dracula','Frankenstein’s monster','James Bond','Indiana Jones','Katniss Everdeen','Percy Jackson','Shrek','Elsa','SpongeBob SquarePants','Mickey Mouse'
])
add('n35','Name a famous scientist',[
 'Albert Einstein','Marie Curie','Isaac Newton','Charles Darwin','Galileo Galilei','Nikola Tesla','Ada Lovelace','Alan Turing','Katherine Johnson','Rosalind Franklin','Louis Pasteur','Gregor Mendel','James Clerk Maxwell','Michael Faraday','Niels Bohr','Dmitri Mendeleev','Jane Goodall','Rachel Carson','Stephen Hawking','Carl Sagan','Chien-Shiung Wu','Lise Meitner','Emmy Noether','Richard Feynman','Barbara McClintock','George Washington Carver','Ibn al-Haytham','Archimedes','Aristotle','Hypatia'
])
add('n36','Name a famous painter',[
 'Vincent van Gogh','Claude Monet','Pablo Picasso','Frida Kahlo','Leonardo da Vinci','Michelangelo','Rembrandt','Johannes Vermeer','Salvador Dalí','Georgia O’Keeffe','Edvard Munch','Henri Matisse','Jackson Pollock','Andy Warhol','Grant Wood','Norman Rockwell','Diego Rivera','Raphael','Sandro Botticelli','Caravaggio','Paul Cézanne','Pierre-Auguste Renoir','Édouard Manet','Mary Cassatt','J.M.W. Turner','Hokusai','Yayoi Kusama','Jean-Michel Basquiat','Gustav Klimt','Hieronymus Bosch','Titian'
])
add('n37','Name a sport played with a ball',[
 'Soccer','Basketball','Tennis','Volleyball','Baseball','Cricket','Rugby','American football','Golf','Table tennis','Badminton','Squash','Handball','Water polo','Lacrosse','Field hockey','Bowling','Billiards','Snooker','Racquetball','Sepak takraw','Dodgeball','Kickball','Netball','Polo','Beach soccer'
])
add('n38','Name a card game',[
 'Poker','Blackjack','Bridge','Go Fish','Crazy Eights','Uno','Rummy','Gin Rummy','Canasta','Hearts','Spades','Euchre','Pinochle','Solitaire','Cribbage','Old Maid','War','Speed','Spoons','Egyptian Ratscrew','Baccarat','Sheepshead','Whist','Scopa','Durak','President','Exploding Kittens'
])
add('n39','Name a dessert',[
 'Cheesecake','Brownie','Cookie','Apple pie','Pumpkin pie','Pecan pie','Tiramisu','Crème brûlée','Flan','Panna cotta','Baklava','Mochi','Ice cream','Gelato','Sorbet','Churros','Donut','Éclair','Macaron','Cupcake','Carrot cake','Red velvet cake','Bread pudding','Rice pudding','Tres leches cake','Pavlova','Banoffee pie','Key lime pie','Lemon tart','Profiterole'
])
add('n40','Name a type of soup',[
 'Chicken noodle soup','Tomato soup','Minestrone','Clam chowder','Corn chowder','French onion soup','Miso soup','Ramen','Pho','Tom yum','Tom kha','Hot and sour soup','Egg drop soup','Wonton soup','Lentil soup','Split pea soup','Gazpacho','Borscht','Mulligatawny','Gumbo','Pozole','Menudo','Avgolemono','Matzo ball soup','Butternut squash soup','Broccoli cheddar soup','Potato leek soup','Mushroom soup','Beef barley soup','Chicken tortilla soup','Italian wedding soup'
])
add('n41','Name a type of seafood',[
 'Salmon','Tuna','Cod','Haddock','Halibut','Trout','Sardine','Anchovy','Mackerel','Herring','Swordfish','Mahi-mahi','Tilapia','Catfish','Red snapper','Grouper','Sea bass','Shrimp','Prawn','Lobster','Crab','Scallop','Mussel','Oyster','Clam','Squid','Octopus','Crawfish','Eel','Sea urchin'
])
add('n42','Name a pizza topping',[
 'Mozzarella','Pepperoni','Sausage','Mushrooms','Black olives','Green peppers','Onions','Bacon','Ham','Pineapple','Jalapeños','Spinach','Tomatoes','Basil','Anchovies','Artichoke hearts','Roasted red peppers','Chicken','Meatballs','Ricotta','Feta','Prosciutto','Sun-dried tomatoes','Garlic','Broccoli','Corn','Pesto','Barbecue chicken','Banana peppers','Kalamata olives'
])
add('n43','Name a type of tree',[
 'Oak','Maple','Pine','Spruce','Fir','Cedar','Redwood','Giant sequoia','Birch','Beech','Elm','Ash','Willow','Poplar','Aspen','Sycamore','Magnolia','Cherry','Apple','Pear','Peach','Olive','Eucalyptus','Baobab','Mahogany','Teak','Cypress','Hemlock','Larch','Dogwood'
])
add('n44','Name a gemstone',[
 'Diamond','Ruby','Sapphire','Emerald','Amethyst','Aquamarine','Topaz','Opal','Garnet','Peridot','Tourmaline','Tanzanite','Zircon','Spinel','Jade','Turquoise','Moonstone','Sunstone','Lapis lazuli','Onyx','Obsidian','Pearl','Coral','Alexandrite','Citrine','Smoky quartz','Rose quartz','Malachite','Chrysoberyl','Apatite'
])
add('n45','Name a part of the human body',[
 'Head','Brain','Eye','Ear','Nose','Mouth','Tongue','Tooth','Neck','Shoulder','Arm','Elbow','Wrist','Hand','Finger','Chest','Heart','Lung','Stomach','Liver','Kidney','Back','Spine','Hip','Leg','Knee','Ankle','Foot','Toe','Skin','Spleen','Pancreas','Intestine','Muscle','Bone'
])
add('n46','Name a household appliance',[
 'Refrigerator','Freezer','Oven','Microwave','Stove','Dishwasher','Washing machine','Clothes dryer','Toaster','Toaster oven','Coffee maker','Espresso machine','Electric kettle','Blender','Food processor','Stand mixer','Hand mixer','Slow cooker','Pressure cooker','Air fryer','Rice cooker','Waffle iron','Sandwich press','Vacuum cleaner','Space heater','Air conditioner','Dehumidifier','Humidifier','Fan','Water heater'
])
add('n47','Name a common computer file extension',[
 '.txt','.pdf','.docx','.xlsx','.pptx','.csv','.json','.xml','.html','.css','.js','.ts','.py','.rs','.java','.c','.cpp','.jpg','.jpeg','.png','.gif','.svg','.webp','.mp3','.wav','.mp4','.mov','.zip','.tar','.gz','.md','.sql','.exe'
])
add('n48','Name a web browser',[
 'Google Chrome','Mozilla Firefox','Apple Safari','Microsoft Edge','Opera','Brave','Vivaldi','Tor Browser','Chromium','Arc','DuckDuckGo Browser','Samsung Internet','UC Browser','Yandex Browser','Pale Moon','Waterfox','Floorp','SeaMonkey','LibreWolf','Orion','Kiwi Browser','Midori','Falkon','GNOME Web','Konqueror'
])
add('n49','Name a video game console',[
 'Nintendo Entertainment System','Super Nintendo Entertainment System','Nintendo 64','Nintendo GameCube','Nintendo Wii','Wii U','Nintendo Switch','Game Boy','Game Boy Advance','Nintendo DS','Nintendo 3DS','PlayStation','PlayStation 2','PlayStation 3','PlayStation 4','PlayStation 5','PlayStation Portable','PlayStation Vita','Xbox','Xbox 360','Xbox One','Xbox Series X','Xbox Series S','Sega Genesis','Sega Saturn','Dreamcast','Atari 2600','Atari Jaguar','Neo Geo','TurboGrafx-16'
])
add('n50','Name a country in Africa',[
 'Nigeria','South Africa','Egypt','Kenya','Ethiopia','Ghana','Morocco','Algeria','Tunisia','Libya','Sudan','South Sudan','Uganda','Tanzania','Rwanda','Burundi','Senegal','The Gambia','Sierra Leone','Liberia','Côte d’Ivoire','Cameroon','Gabon','Republic of the Congo','Democratic Republic of the Congo','Angola','Zambia','Zimbabwe','Botswana','Namibia','Mozambique','Madagascar','Somalia','Eritrea','Djibouti','Malawi','Mauritius','Seychelles','Togo','Benin'
])
add('n51','Name an island',[
 'Greenland','Madagascar','Borneo','Sumatra','Java','Honshu','Hokkaido','Kyushu','Shikoku','Taiwan','Sri Lanka','Iceland','Ireland','Great Britain','Newfoundland','Vancouver Island','Cuba','Hispaniola','Jamaica','Puerto Rico','Sardinia','Sicily','Corsica','Crete','Cyprus','Tasmania','New Guinea','Luzon','Mindanao','Bali','Maui','Oahu'
])
add('n52','Name a famous landmark',[
 'Eiffel Tower','Statue of Liberty','Great Wall of China','Taj Mahal','Colosseum','Machu Picchu','Petra','Pyramids of Giza','Great Sphinx of Giza','Sydney Opera House','Christ the Redeemer','Big Ben','Tower Bridge','Golden Gate Bridge','Mount Rushmore','Angkor Wat','Acropolis of Athens','Stonehenge','Burj Khalifa','Empire State Building','Leaning Tower of Pisa','Brandenburg Gate','Louvre Museum','CN Tower','Space Needle','Alhambra','Hagia Sophia','Moai statues','Chichén Itzá','Forbidden City'
])
add('n53','Name a type of watercraft',[
 'Canoe','Kayak','Sailboat','Yacht','Rowboat','Motorboat','Speedboat','Pontoon boat','Houseboat','Ferry','Tugboat','Fishing boat','Trawler','Cargo ship','Container ship','Cruise ship','Battleship','Aircraft carrier','Submarine','Catamaran','Trimaran','Gondola','Raft','Lifeboat','Barge','Schooner','Sloop','Clipper','Icebreaker','Hovercraft'
])

# Remove a few harmless repeated entries and keep IDs stable. A question can have up to 35 answers.
for p in prompts:
    seen=set(); cleaned=[]
    for a in p['answers']:
        key=''.join(ch for ch in unicodedata.normalize('NFKD',a['answer']).encode('ascii','ignore').decode().lower() if ch.isalnum())
        if key not in seen:
            seen.add(key); cleaned.append(a)
    p['answers']=cleaned

# The original categories remain first for source/history clarity, but the daily picker
# rotates through the complete pool.
Path(root/'data').mkdir(exist_ok=True)
(root/'data/question_bank.json').write_text(json.dumps({'version':2,'tier_note':'Rarity tiers for the expanded sample bank are editorial game-balancing estimates, not measured player-frequency statistics.','prompts':prompts},ensure_ascii=False,indent=2)+'\n')

# Authoring guard: all newly authored questions have 20–35 answers; existing are expanded
# as far as their real-world category allows (the one-letter element symbol category is finite).
new=[p for p in prompts if not p.get('existing')]
assert len(new)>=25, len(new)
for p in new:
    assert 20 <= len(p['answers']) <= 35, (p['id'],len(p['answers']))
for p in prompts:
    assert 1 <= len(p['answers']) <= 35, (p['id'],len(p['answers']))
print(f"Wrote {len(prompts)} prompts ({len(new)} new); answer counts: min={min(map(lambda p:len(p['answers']),new))}, max={max(map(lambda p:len(p['answers']),new))}; total answers={sum(len(p['answers']) for p in prompts)}")
for p in prompts:
    print(p['id'],len(p['answers']),p['text'])

# Apply the larger curated question catalogue after rebuilding the 60-prompt base bank.
import subprocess, sys
subprocess.run([sys.executable, str(root / 'scripts' / 'expand_question_bank.py')], check=True)
subprocess.run([sys.executable, str(root / 'scripts' / 'expand_huge_bank.py')], check=True)
