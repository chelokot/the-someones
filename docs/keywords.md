# The Someones: keywords

Status: playable in the browser, in real time and together, in one yard that five residents start. How to run it, how it is built and what the measurements say is in the [README](../README.md).

The Someones is a Sims-like game in which everything in the world is described with twenty shared words. A recipe, a quarrel, a leak and a waiter's job are made of the same material, so they affect each other even if their authors never heard of one another.

- [What a keyword is](#what-a-keyword-is)
- [The twenty words](#the-twenty-words)
- [Nesting: where the exponential growth comes from](#nesting-where-the-exponential-growth-comes-from)
- [Combinations](#combinations)
- [Why a flat restaurant is impossible](#why-a-flat-restaurant-is-impossible)
- [How agents work in parallel](#how-agents-work-in-parallel)
- [Risks and open questions](#risks-and-open-questions)

## What a keyword is

A keyword is one kind of fact about the world that the whole game understands. It has:

1. **State.** What exactly is stored. For a promise: who, to whom, what, and by when.
2. **A rule.** How the state changes on its own. The deadline has passed and the promise is not kept, so it is broken.
3. **Any content.** The rule does not know what the fact is about. A promise to bring soup and a promise to keep a secret work the same way.

Content (restaurants, illnesses, professions, holidays) does not bring systems of its own. It only speaks in these words.

### What ties the words together

**Deed.** A resident or a player changes the world only through deeds: took, said, cooked, hit, left. A deed knows who did it, where, when and why, and it may have witnesses. Apart from deeds, only the rules of the words themselves change the world: food spoils, water runs.

**Reason.** Every change remembers what caused it. So you can always ask a resident "why", and they will tell the truth, lie, or say what they believe to be true.

**Opportunity.** Content does not declare "people come here for lunch". It declares "you can satisfy hunger here, and this is the price". A hungry resident is not looking for a restaurant but for any way to eat: buy, cook, get invited to someone's home, steal. A new place enters their life at once, with no changes to behaviour.

### How a word gets on the list

- many things change it;
- it changes many things itself: at least three other words react to it;
- it cannot be built from the words already there.

The third rule keeps out words like these:

| Concept | What it is built from |
| --- | --- |
| Job | promises: one person promised to cook, the other to pay |
| Money | a thing that moves by flow |
| Secret | knowledge, and a desire that others do not have it |
| Lie | a deed that creates false knowledge |
| Reputation | the knowledge and relationships of many people at once |
| Revenge | an emotion, a desire, and knowledge of who is to blame |
| Habit | skill: what you do often is what you are drawn to |

A character trait is not a word either. It hardly ever changes, so no chain runs through it. It is a setting of the resident: how quickly they get angry, how easily they lie, how firmly they hold to norms.

## The twenty words

### World

**Thing** (`Thing`). An object with an owner, a place and a condition. It is given, stolen, shared, broken, lost.
*In a restaurant:* every plate is real. Break five, and five guests have nothing to eat from.

**Body** (`Body`). Hunger, tiredness, illness, drunkenness, a wound. The source of most desires.
*In a restaurant:* guests come because they are hungry, and by midnight the cook is tired and makes more mistakes.

**Sign** (`Sign`). A thing or a trace that tells you something: a ring tells of a promise, a key of a right, lipstick on a cup of somebody's visit. It can be lost, stolen, forged and misread.
*In a restaurant:* a "reserved" card, the menu, a forgotten umbrella, a bill for two in the wrong pocket.

**Property** (`Property`). Hot, wet, dirty, contagious, mouldy, broken. It spreads by touch and closeness, under one rule for things, bodies and places.
*In a restaurant:* the soup cools down, dirty hands soil the dough, the smell of burning reaches the dining room.

**Place** (`Place`). A space with somebody in it: what can be seen and heard from here, and how far a smell carries. It decides who becomes a witness.
*In a restaurant:* you can talk about secrets at the corner table, but at the counter everybody will hear.

**Flow** (`Flow`). Water, electricity, heat, money, goods. It runs along a chain, and a failure at the start hits everybody further down.
*In a restaurant:* the miller is ill, there is no flour, so there will be no pizza today.

**Transformation** (`Transformation`). One thing becomes another, given time, skill and a tool: cooking, repair, building, sewing. This is the only way a new thing appears in the town, unless it arrives from outside by flow.
*In a restaurant:* you cannot just take a dish, somebody has to cook it.

### Life

**Growth** (`Growth`). Everything, living or not, grows up, ripens, ages and spoils: children, tomatoes, dough, mould, a roof.
*In a restaurant:* yesterday's fish is dangerous, while the cheese in the cellar will be the pride of the house in a year.

**Inheritance** (`Inheritance`). A copy with small changes: a child's face and character, a recipe, a plant variety, a tune, a fashion.
*In a restaurant:* an apprentice took the recipe away, changed it a little and opened across the road.

**Skill** (`Skill`). It grows with repetition, fades without it, and can be taught. You start to feel drawn to what you do often.
*In a restaurant:* a trainee's first soup is bad and the hundredth is good, if they were not fired after the tenth.

**Taste** (`Taste`). What a person finds beautiful, delicious, cosy and funny. It changes with experience and with the people around.
*In a restaurant:* one finds it cosy here, the other finds it tacky, and this couple's dinner goes wrong.

### In the head

**Knowledge** (`Knowledge`). What a resident believes to be true, where they learned it and how sure they are. It can be false. It is passed on by talk, by sight, by a sign.
*In a restaurant:* the waiter overheard the talk at a table, and a guest has read that people get poisoned here.

**Desire** (`Desire`). What a resident is after. You can desire anything, including "that she does not find out".
*In a restaurant:* one came to eat, another to see the waitress, a third to wreck the deal at the next table.

**Emotion** (`Emotion`). Quick, passes on its own, and always has a cause. It pushes people to do what they would not do when calm.
*In a restaurant:* a guest who was insulted at work shouts at the cook over the salt.

**Relationship** (`Relationship`). The slow one: trust, love, fear, envy, respect. Towards a person, a group, a place, a thing. It decides who is believed, who is forgiven and who is turned away.
*In a restaurant:* an old friend drinks on credit, and the man who hurt your sister gets no seat even when tables are empty.

### Between people

**Promise** (`Promise`). Who, to whom, what, and by when. A job, a debt, a marriage, an order, a secret.
*In a restaurant:* an order is a promise to feed, and ordering dinner is a promise to pay.

**Norm** (`Norm`). What is forbidden, shameful or customary in this place or this group. It turns a deed into a scandal. If everybody breaks a norm, it weakens.
*In a restaurant:* it is shameful to leave without paying, but at the wedding of the owner's daughter nobody pays for food.

**Right** (`Right`). Who may decide for others and change other people's words: let in, dismiss, forgive a debt, lift a norm. It is given, taken away, inherited and stolen.
*In a restaurant:* only the owner gives discounts, but the owner's nephew has a key to the till too.

**Group** (`Group`). It forms around anything shared: a home, a debt, a secret, an enemy, a taste. It can own, know, promise and take offence like a single person. It can be made of groups.
*In a restaurant:* the kitchen, the floor staff, the regulars and the owner's family are four groups with different interests.

### Glue

**Condition** (`Condition`). "If", "while", "except", "until". It joins any number of words into one sentence.
*In a restaurant:* "I feed him for free while he paints my sign, and if my wife does not find out".

## Nesting: where the exponential growth comes from

Eight words can speak about other words: knowledge, desire, emotion, relationship, promise, norm, right and sign. So facts nest inside each other:

> Vika wants to leave.
> Borya **promised** to hide that Vika wants to leave.
> Anya **knows** that Borya promised to hide that Vika wants to leave.

Each layer is a "whose" and a "which word". With 5 residents and 8 words, one layer multiplies the number of variants by 40, and three layers give 64,000 variants for every simple fact.

Groups grow even faster. Out of 20 residents you can form 1,048,555 groups of two or more people, and each of them can desire, know and promise. If you also count alliances of groups, the growth becomes doubly exponential.

This is a ceiling, not a promise: most combinations make no sense or will never happen. For the player to follow what is going on, depth is best limited to three layers.

Nobody programs pairs of words. Twenty words make 190 pairs, and writing them by hand would bring the system down. The rule of each word is written once and works with any content.

## Combinations

**A burst pipe.** Your pipe bursts (*flow*), the neighbour below gets wet (*property*), mould grows over a month (*growth*), a child falls ill (*body*). The neighbour demands money (*promise*), and you are sure the previous tenant is to blame (*knowledge*).

**Grandmother's pie.** A grandson bakes (*transformation*) from the family recipe (*inheritance*). The smell drifts out of the window (*property*, *place*). A neighbour recognises the taste of childhood (*knowledge*, *taste*), and it turns out they share a grandmother (*group*).

**Blackmail.** I *know* that you broke a *norm*. You *desire* to hide it. I *promise* to keep quiet *while* you pay (*condition*, *flow*).

**The stolen ring.** The thief took just a *thing*, but it is a *sign* of a *promise*. The groom sees the ring on somebody else's hand, draws the wrong conclusion (*knowledge*), breaks off the engagement in a rage (*emotion*), and two families fall out (*group*, *relationship*).

**A coup in the kitchen.** The cooks *know* about the owner's secret debt and conspire (*group*). They steal the key to the till (a *sign* of a *right*) and announce rules of their own (*norm*).

**The flu and the wedding.** A coughing guest (*body*, *property*) had *promised* to be a witness, and came. Two days later half the street is ill, the bakery is closed (*flow*), and everybody *knows* who is to blame.

**The fashion for yellow.** The darling of the yard painted her door yellow (*taste*, *relationship*). The neighbours follow, each in a slightly different way (*inheritance*). A month later a grey door already looks like a challenge (*norm*), and the paint has run out and become more expensive (*flow*).

**A song about the neighbour.** A musician wrote a song about somebody's affair (*transformation*, *knowledge*). The song is a *sign*, it travels through the town and changes from one performer to the next (*inheritance*). Its heroine hears it in a bar (*place*, *emotion*).

**The garden of two old men.** One plants, the other waters, and they never agreed on anything aloud. The harvest (*growth*) is ripe, one of them has died, and the heir claims the *right* to all the apples. There was a *promise*, but only the survivor *knows* about it.

**An apprentice who is too good.** The apprentice has outgrown the master (*skill*). Guests ask for the apprentice to cook (*taste*, *desire*). The master is proud and envious at once (*emotion*, *relationship*), and remembers that under the contract the recipes belong to the master (*right*, *promise*).

These are examples of what the rules should produce on their own, not scripts. Writing such scenes separately is forbidden: if a scene only works from a script, the words are missing something.

## Why a flat restaurant is impossible

A flat restaurant is a stage set: endless plates on the tables, staff walking in circles, guests sitting because they were told to sit. Every mechanic is taken as far as "it looks like it is there" and is connected to nothing.

You cannot honestly write such a restaurant in keywords, because there are no words for it:

| Flat version | Why it cannot be expressed | What happens instead |
| --- | --- | --- |
| Endless food on the table | a thing appears only by transformation or arrives by flow | ingredients run out, and somebody cooks the dish |
| Staff wander around the room | there is no "working" state, there is a promise and a deadline | the waiter carries a plate because somebody is waiting for it, or does not, and that has consequences |
| No service | an order is a promise, and it is kept or broken | a waiting guest gets angry, leaves, tells others |
| Guests appear out of thin air | only a resident's desire brings them in | the hungry come, and those in love, and those with nowhere else to go |
| Tomorrow is the same as yesterday | a deed leaves knowledge, relationships and signs behind | people remember yesterday's fight, and the window is not replaced yet |
| Conversation from cue cards | people talk about what they know, want and feel | you can ask "why are you not at work" and get an answer |

The author of the restaurant has little left to describe: what things are here, what turns into what, who promised what to whom, which norms and rights apply. The rest comes from the words:

- Nobody wrote **theft**. But the food has an owner, the resident is hungry, and there is no money.
- Nobody wrote **reputation**. But a poisoned guest knows where they ate, and they have friends.
- Nobody wrote **recipe theft**. But a recipe can be known, and knowledge gets passed on.
- Nobody wrote **a strike**. But the cooks are all owed the same unpaid wages, and that already makes a group.

It is still possible to cheat, for example by describing a flow that delivers endless ready-made lunches. The words do not catch that. The [checks](#how-to-check-without-a-human) do.

What this does not guarantee: the restaurant will not necessarily be interesting, beautiful or balanced. Words and checks rule out a stage set, but not boredom. Only living people can see boredom.

## How agents work in parallel

### The problem

If content is connected directly, every new part has to know about all the earlier ones. For 50 parts that is up to 1,225 connections, and agents keep editing each other's files. If you make no connections, you get 50 pretty, separate attractions.

With keywords a part is connected once, to the shared vocabulary: 50 parts, 50 connections. The links between parts appear in the game, not in the code.

### Rules

1. **Every part stands alone.** A restaurant, an illness, a profession and a holiday live in their own folders and do not import each other.
2. **Talk only in words.** A part does not ask "is this a pizzeria?", it asks "can I eat here?". Not "is this the flu?" but "is this contagious?".
3. **No systems of your own.** A "guest respect" counter inside the restaurant is forbidden, that is a relationship.
4. **The vocabulary changes separately.** A new word or a changed rule is a separate change to the core, checked on the whole town. An agent working on content does not touch the core.
5. **If a word is missing, stop and show an example.** First try to build the concept from the words you have. If that fails, bring three situations that cannot be expressed.

### What an agent delivers

This is a sketch, not the real interface. The real ramen bar is in [`parts/ramen/ramen.blood`](../parts/ramen/ramen.blood), and its details differ:

```text
part: ramen bar

things           12 bowls, a pot, knives; owner: Kenji
transformations  noodles + broth + 6 minutes + the "soup" skill -> ramen (hot, filling)
flows            flour and vegetables from the market in the mornings
promises         Kenji -> guest: ramen within 15 minutes of the order
                 guest -> Kenji: payment before leaving
                 Kenji -> Mika: wages on Friday if she worked 5 shifts
norms            no shouting here; leaving the broth unfinished is impolite
rights           Kenji and Mika may go behind the counter
opportunities    satisfy hunger, get warm, chat at the counter
```

There is not a word here about illnesses, quarrels, weather or theft, yet the ramen bar will have all of them.

### Example: four agents, one evening

Four agents work at the same time and do not read each other's code.

| Agent | What they make | Which words they use |
| --- | --- | --- |
| A | the ramen bar | thing, transformation, promise, norm, right |
| B | the cold | body, property, growth |
| C | rain and wet clothes | property, flow, place |
| D | the busker | skill, taste, emotion, sign |

What happens when their parts meet in one town:

1. It rains (C). The busker (D) is soaked and looks for somewhere warm. The ramen bar (A) has declared an opportunity to get warm.
2. Wet and cold, he falls ill (B). He coughs at the counter, and a bowl becomes contagious.
3. He has no money and offers to play for his dinner. For Kenji this is an ordinary promise with a condition.
4. The guests like the music and stay longer, there are not enough bowls, orders run late.
5. Two days later Mika is ill and does not come to her shift. Kenji thinks she broke a promise, and she thinks he let a sick man in himself.

No agent wrote "the busker infected the waitress, and she fell out with the owner". A fifth part, the [pharmacy](../parts/pharmacy/pharmacy.blood), gives this story new outcomes, and none of the first four knows that it exists.

### How to check without a human

A swarm works well where an agent can see for itself whether it succeeded. That takes a run of the town without graphics for many days ahead, which [`measure`](../measure/measure.blood) does, and these checks:

- **No stage sets.** Every thing and every worker of a part took part in at least one chain of events that started elsewhere.
- **The part matters.** We take it out of the town, run again from the same start and compare. If almost nothing changed, the part is flat.
- **There is an answer to "why".** From any deed you can follow the reasons back to the beginning, and the chain never breaks off.
- **Nothing out of thin air.** Things do not appear or disappear except by transformations and flows.
- **The town lives.** It does not die out, does not grow rich without end and does not slide into the same quarrel over and over.
- **Stories differ.** With different starting conditions the chains are clearly different.

`measure parts` runs the second check. The [yard tests](../yard/yard_tests.blood) cover the third, the fourth for coins and bowls of ramen, and the sixth in its simplest form: another seed tells another year. The first and the fifth are not automated yet.

The same runs test the vocabulary itself (`measure words`): we remove one word and see how much shorter and more monotonous the chains become. A word that changes almost nothing when it is gone gets dropped.

### Order of work

1. The core: twenty words, deeds, reasons and a run without graphics. One agent or a small group does this, it is too early to work in parallel. Done, it is [`town`](../town).
2. One yard and five residents. We check that stories appear at all and are interesting to follow. The [yard](../yard/yard.blood) is there and [stories do appear](../README.md#one-story).
3. We fix the vocabulary while it is cheap.
4. We let the swarm in: each agent takes one part and connects it to the words. The first eight parts are in [`parts`](../parts).

You cannot start with the swarm: if the words are chosen badly, everything written in them has to be redone.

## Risks and open questions

- **Complexity can look like randomness.** If the player does not see the reasons, depth is worth nothing. "Why" must be available in conversation and visible in behaviour. For now the news answers it: click a line to see its reasons.
- **A run does not measure interest.** It catches what is flat and broken, but whether it is interesting is for people to decide.
- **Load.** There can be a great deal of knowledge, emotions and groups. Residents already forget, and what matters too little leaves no trace. Depth is limited too: a belief says either that somebody did something or that somebody knows about it.
- **Multiplayer.** Solved: residents with a memory need a shared state, so the server keeps one list of commands for everybody, and every browser works out the same yard from it.
- **Who the player is.** Decided: as in The Sims, a player has a right to one or more families and can give orders, step into a person or just watch. Time is one for everybody. The rules are in the [README](../README.md#players).
- **Language models.** Residents must make their decisions by rules, and they do. Whether models are needed at least for speech is not decided.
- **Whether the list is complete.** The first candidates to test: can "skill" be built from growth and knowledge, and "sign" from a thing and knowledge.
