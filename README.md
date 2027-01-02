# The Someones

![The yard in Aldermouth, a city by a river](docs/yard.jpg)

A yard that lives on its own, and that you can live in together. Five people start it. They marry, have children, move out and die. Nobody writes the stories: they grow out of [twenty words](docs/keywords.md) that every part of the world shares, and it all has to [make sense](docs/principles.md) to somebody who knows the real thing. All of it is written in [Blood](https://github.com/anomalyco/blood) 0.0.23.

## Play

You need Blood 0.0.23, Clang 16 or newer and `wasm-ld` from LLVM. The window of its own also needs SDL3 and OpenGL ES 3, and runs on Linux so far.

```sh
./play.sh                     # the server, and the game at http://localhost:8080
./play.sh 9000 my-yard.txt
./window.sh                   # the same game in its own window, without a browser
./window.sh localhost:9000
./look.sh out=look.png        # a picture of the yard and what each part of it costs the card
```

- **Camera:** drag with the left button to move, with the right button to turn, scroll to come closer or to rise until the whole city is below you. WASD, Q and E do the same.
- **People:** click anybody to see what they do, what they need and who matters to them: whom they owe, who knows their secret, whom they love. The first order you give makes their family yours, the others live their own lives.
- **Order:** click a place or a neighbour to see what your person can do there. The right button walks there at once. With Shift the order waits its turn.
- **Be someone:** `step in` puts you behind somebody's eyes. Mouse, WASD to run, a click on a person or a place, and Q to step out.
- **Looks:** `looks` opens the table where a person is made: 75 sliders for the face, sorted by how much they tell about a person, 75 for the shape of the head and 30 for light and shade on it, plus make-up, hair, beard, body, clothes, and a **View** tab (camera, gaze, preview expression, lighting and background without changing saved appearance), with haircuts, beards and strangers to start from. Give it a photo and the sliders move until the face matches. The photo stays on your computer and no pixel of it ends up on the face.
- **News:** click a line to see why it happened.
- **Time** is one for everybody.

The server listens on your own computer only. To invite friends, put a tunnel or a proxy in front of it.

![Kenji has it out with Tomo](docs/talk.jpg)

![The table where looks are made](docs/looks.jpg)

## How it is built

- `town` is the core: the words, deeds, reasons, families, orders, choices, houses and paths. It knows none of the parts.
- `parts/*` are the parts of the yard: the ramen bar, the cold, the rain, the pipes, the busker, the homes, the pharmacy, the past of the people, chess under the tree, the notice board, housekeeping, home cooking, the garden, clothes and the workshop. Each is a package that sees only `town`; the compiler does not let it import a neighbour.
- `yard` puts the parts together and checks them, `measure` measures them.
- `lobby` is the players: who leads which family, who is inside whom, and how they agree on the pace of time.
- `wire` is the language between players and the server, `server` is the server.
- `floors` is every room of every house: flats, stairs, shops and lofts, for our block and for the city.
- `city` is the plan of [Aldermouth](city/README.md), the city around the yard: 9 thousand houses, streets, trams, a river and a port, planned by rules of real cities and read from one file.
- `carving`, `houses` and `nature` are the looks of the world: furniture, houses, streets, plants and sky.
- `people` is how somebody walks, sits, talks and rests. `bodies` is the body that moves and what it wears, `faces` is the head: its sliders, skin, hair and beard.
- `seeing` runs small neural networks on the processor (`parts.net`, `landmarks.net`, `beard.net`, `identity.net`), `likeness` turns a photo into sliders with them: it finds the face, then bends, colours and combs the head while matching facial identity embeddings until its picture matches.
- `office/*` is what came from [T3 Office](https://github.com/Chipi-Chapa-Corp/t3-office), rewritten in Blood: models, layouts and first interactions. The game does not use them yet. They wait to be tied to the twenty words with care.
- `client` draws the yard and runs the interface. It knows nothing about browsers or windows: `stage` lists what it needs from a machine, and `letters` turns a font into shapes it can draw.
- `web`, `desk` and `eye` are the machines: a browser page, a window, and a painter of single pictures for tests and for agents. The last two share `glass`, which speaks OpenGL ES.

**Time is continuous.** Everything people do has a start and a length: they walk the path at 1.4 m/s, sit down, eat for 12 to 22 minutes, talk to a neighbour who listens all that while. An hour of the yard takes a minute.

**Only commands cross the network.** The server stamps a command with the time and gives it to everybody, and every player's machine works out the yard itself. All of it is integer arithmetic, so the yards agree. Checked with two players: after a vote and four hours of the yard at top speed, people stood at the same points of the screen.

**Looks are a word.** Somebody's face, body and clothes are one line of about 1,200 letters. That line is what the server keeps and what the other players get.

**A save is the number of the yard and the list of commands.** The server lives it again when it starts, so after the rules change an old save leads to another yard.

## Measure it without pictures

```sh
blood test --release
blood test --release --tag search --seeds 9000:100 lobby   # players who say anything at all, a hundred times over
blood build --release measure.main -o build/measure
./build/measure diary 2 60      # what happened in 60 days of yard 2
./build/measure longest 2 365   # the longest stories of a year, with reasons
./build/measure census 20 365   # how much of everything happens
./build/measure words 60 200    # what is lost without each word
./build/measure parts 60 200    # what is lost without each part
```

## Players

- **A family** is a group. A player is given a family and leads everybody in it. One player may lead several families, and several players may share one. The rest live on their own.
- **A free family** goes to whoever gives it an order first. The last free ones wait for those who are here and lead nobody yet. If none is free, a newcomer joins a family whose players are away. An admin can always give a family to somebody else.
- **Families grow:** whoever marries one of your people and moves in becomes yours, and so do the children. A grown child may leave for a free house, and that new family belongs to nobody.
- **An order** is not a remote control. People take it seriously, but refuse what disgusts them, such as wrecking the home of a friend. Orders queue up, and an urgent one cancels the rest.
- **Being someone** is full control. While you are inside, they do nothing on their own and nobody else can order them. Shame, quarrels and consequences stay.
- **With nobody at home** a family lives on, but nothing irreversible happens: nobody ages, dies, marries, divorces or moves out.

## One time for everybody

There is one clock with a pause and three speeds, and a lobby with admins, members and guests. Whoever comes first is the admin.

- An admin changes the speed at once.
- A member proposes, the others vote. The admin picks the rule: admins only, a majority, or everybody. A vote lasts 30 seconds.
- A guest neither proposes nor votes.
- When everybody leaves, the yard returns to its usual pace. A pause stays a pause.

The rules are checked exhaustively: a lobby of three has 10,527 reachable states, and in none of them does the speed change without the right to change it. The same check finds the mistake if the count of a majority is broken on purpose.

## One story

Yard 5, the first day. Before the game began Tomo stole bread from Kenji and Boris saw it. Nobody wrote the rest.

```text
day 0 18:23, the ramen bar: Boris lied to Ada [desire, norm]
  because day 0 18:23, the ramen bar: Ada accused Boris [knowledge, emotion]
  because day 0 10:46, the pharmacy: Tomo told Ada [knowledge, relationship]
  because day 0 7:46, the home of Tomo: Boris blackmailed Tomo [knowledge, norm]
  because day 0 0:00, the home of Kenji: Tomo stole bread of Kenji
```

![The ramen bar through the eyes of Tomo](docs/inside.jpg)

## What the measurements say

The yard lives 200 days without one of its words. Variety counts chains of events that really differ, so the same quarrel over and over does not raise it. Each cell is the median of 60 yards and the middle half of their spread.

| Without | Long stories per 100 days | Variety |
| --- | --- | --- |
| nothing removed | 227 (148..348) | 52 (45..65) |
| knowledge | 0 (0..1) | 1 (1..1) |
| flow | 52 (43..65) | 2 (2..3) |
| body | 16 (11..21) | 10 (6..15) |
| desire | 10 (7..14) | 12 (9..15) |
| relationship | 74 (59..107) | 20 (14..23) |
| transformation | 125 (90..242) | 20 (15..34) |
| thing | 90 (39..136) | 27 (16..42) |
| emotion | 198 (104..297) | 35 (28..45) |
| inheritance | 142 (75..266) | 37 (21..47) |
| sign | 211 (111..311) | 39 (30..54) |
| property | 193 (103..310) | 41 (34..50) |
| group | 43 (23..71) | 41 (31..51) |
| promise | 67 (32..106) | 44 (34..52) |
| place | 195 (134..323) | 46 (36..62) |
| growth | 185 (85..357) | 51 (41..65) |
| condition | 790 (469..1295) | 52 (40..65) |
| skill | 258 (190..382) | 54 (43..62) |
| right | 212 (125..344) | 56 (45..67) |
| taste | 287 (204..416) | 59 (52..70) |
| norm | 1485 (721..2014) | 61 (48..66) |

- **They hold everything up:** knowledge, flow, body, desire, relationship, transformation, thing. Without them the yard is flat.
- **They are the brakes:** norm and condition. Without them there are several times more long stories, hardly more varied ones.
- **They barely show yet:** growth, skill, right, taste. They need more occasions.

The measure counts quarrels, favours, dismissals, weddings and other turns. It does not say whether they are interesting to watch.

## Not there yet

- The city is there to be seen: people do not leave the yard yet, and nobody walks or drives in the streets.
- Building houses and moving furniture.
- Phones: the controls expect a mouse and a keyboard.
- After the third day much less happens, and the numbers were tuned on one yard.
- Babies do not crawl.
- A likeness is close, not perfect: it is weakest with hats, glasses and faces turned far aside. Clothes are not read from the photo, only their colour.
