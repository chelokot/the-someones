# Face Identity & Age Benchmark Roster

Hard quality gate for *The Someones*' pure-slider photo-to-face engine. Every fit must be produced purely from sliders (**zero photo pixels baked onto the model**). We continue iterating on the face basis, shaders, aging/wrinkles, and photo fitter until **both gates pass across the entire roster**.

## Hard Quality Gates

### Gate 1 — Full-Roster Face Identification (`100%` Rank-1)
- **Evaluator requirement:** Select and verify an independent face-recognition model strong enough to cleanly separate **every person and character** in this roster against unseen reference photos/frames (SOTA open candidates: **AdaFace ViT+KP-RPE / IR-101 WebFace12M**, **TransFace-L / TransFace++ WebFace42M**, or **InsightFace `antelopev2` `glintr100`**).
- **Pass bar:** When the recognizer embeds the rendered 3D slider fit of each entry and compares it against the full-roster reference gallery, **for EVERY SINGLE fit, the nearest neighbor across the entire roster must be its true original person/character (`100%` Rank-1)**.
- **Non-human / stylized track:** Non-human creatures (`Yoda`, `Dobby`, `Gollum`), heavy prosthetics (`Darth Maul`, `Ahsoka Tano`, `Lord Voldemort`), and stylized animated characters (`KPop Demon Hunters`, `Arcane`) are kept in the mandatory roster; where human-only face detectors fail on non-human anatomy, they are verified with a dedicated cross-domain identity check alongside the main recognizer.

### Gate 2 — Age Estimation Accuracy (`±5 years` on EVERY fit)
- **Evaluator requirement:** Select and verify an independent age-estimation model that predicts real-photo age within **`±5 years`** accurately across the real-human roster (primary SOTA candidate: **MiVOLO v2** `iitolstykh/mivolo_v2`, 384×384, published MAE **3.65 yrs** on Lagenda / **~4.2 yrs** on UTKFace & IMDB-Clean).
- **Pass bar:** **The exact same model must predict age within `±5 years` of ground truth on EVERY SINGLE 3D slider fit** — explicitly stress-tested by multi-age anchors (`Natalie Portman` at 20, 30, and 40), elders (`McGonagall`, `Dumbledore`, `Gandalf`, `Meryl Streep`, `Trump`, `Putin`, `Hester Frump`), and young idols. *(Non-human/ageless animated characters without real biological age are graded on Gate 1 only.)*

---

## Complete Roster

### 1. Star Wars (18)
1. **Natalie Portman — age 20** *(multi-age anchor)*
2. **Natalie Portman — age 30** *(multi-age anchor)*
3. **Natalie Portman — age 40** *(multi-age anchor)*
4. **Anakin Skywalker** (Hayden Christensen)
5. **Obi-Wan Kenobi** (Ewan McGregor)
6. **Luke Skywalker** (Mark Hamill)
7. **Leia Organa** (Carrie Fisher)
8. **Han Solo** (Harrison Ford)
9. **Sheev Palpatine / Darth Sidious** (Ian McDiarmid)
10. **Qui-Gon Jinn** (Liam Neeson)
11. **Mace Windu** (Samuel L. Jackson)
12. **Kylo Ren** (Adam Driver)
13. **Count Dooku** (Christopher Lee)
14. **Darth Maul** (Ray Park) *[prosthetic/makeup]*
15. **Rey** (Daisy Ridley)
16. **Ahsoka Tano** (Rosario Dawson) *[prosthetic/makeup]*
17. **Lando Calrissian** (Billy Dee Williams)
18. **Yoda** *[non-human]*

### 2. Harry Potter — Film Adaptations, Later Installments (21)
19. **Harry Potter** (Daniel Radcliffe)
20. **Hermione Granger** (Emma Watson)
21. **Ron Weasley** (Rupert Grint)
22. **Albus Dumbledore** (Michael Gambon)
23. **Minerva McGonagall** (Maggie Smith)
24. **Severus Snape** (Alan Rickman)
25. **Rubeus Hagrid** (Robbie Coltrane)
26. **Draco Malfoy** (Tom Felton)
27. **Ginny Weasley** (Bonnie Wright)
28. **Neville Longbottom** (Matthew Lewis)
29. **Luna Lovegood** (Evanna Lynch)
30. **Lord Voldemort** (Ralph Fiennes) *[prosthetic/makeup]*
31. **Sirius Black** (Gary Oldman)
32. **Remus Lupin** (David Thewlis)
33. **Bellatrix Lestrange** (Helena Bonham Carter)
34. **Lucius Malfoy** (Jason Isaacs)
35. **Dolores Umbridge** (Imelda Staunton)
36. **Dobby** *[non-human]*
37. **Vernon Dursley** (Richard Griffiths)
38. **Petunia Dursley** (Fiona Shaw)
39. **Dudley Dursley** (Harry Melling)

### 3. The Lord of the Rings (9)
40. **Frodo Baggins** (Elijah Wood)
41. **Gandalf** (Ian McKellen)
42. **Aragorn** (Viggo Mortensen)
43. **Boromir** (Sean Bean)
44. **Samwise Gamgee** (Sean Astin)
45. **Legolas** (Orlando Bloom)
46. **Gimli** (John Rhys-Davies)
47. **Bilbo Baggins** (Ian Holm)
48. **Gollum** *[non-human]*

### 4. KPop Demon Hunters — Animated (3)
49. **Rumi** *[animated]*
50. **Mira** *[animated]*
51. **Zoey** *[animated]*

### 5. Game of Thrones / House of the Dragon (4)
52. **Daenerys Targaryen** (Emilia Clarke)
53. **Jon Snow** (Kit Harington)
54. **Tyrion Lannister** (Peter Dinklage)
55. **Daemon Targaryen** (Matt Smith)

### 6. The Boys (2)
56. **Homelander** (Antony Starr)
57. **Billy Butcher** (Karl Urban)

### 7. Wednesday (10)
58. **Wednesday Addams** (Jenna Ortega)
59. **Enid Sinclair** (Emma Myers)
60. **Tyler Galpin** (Hunter Doohan)
61. **Bianca Barclay** (Joy Sunday)
62. **Ajax Petropolus** (Georgie Farmer)
63. **Morticia Addams** (Catherine Zeta-Jones)
64. **Gomez Addams** (Luis Guzmán)
65. **Pugsley Addams** (Isaac Ordonez)
66. **Uncle Fester** (Fred Armisen)
67. **Hester Frump** (Joanna Lumley)

### 8. Arcane — Animated (6)
68. **Jinx** *[animated]*
69. **Vi** *[animated]*
70. **Caitlyn Kiramman** *[animated]*
71. **Ekko** *[animated]*
72. **Viktor** *[animated]*
73. **Silco** *[animated]*

### 9. Actors, Politicians, Tech, Music & Sports (66)
74. **Andrew Garfield**
75. **Steve Jobs**
76. **Donald Trump**
77. **Barack Obama**
78. **Volodymyr Zelenskyy**
79. **Vladimir Putin**
80. **Tobey Maguire**
81. **Xi Jinping**
82. **Kim Jong Un**
83. **Dwayne "The Rock" Johnson**
84. **Cillian Murphy**
85. **Ryan Gosling**
86. **Ryan Reynolds**
87. **Robert Downey Jr.**
88. **Chris Evans**
89. **Scarlett Johansson**
90. **Chris Hemsworth**
91. **Mark Ruffalo**
92. **Tom Holland**
93. **Tom Hiddleston**
94. **Benedict Cumberbatch**
95. **Elizabeth Olsen**
96. **Zendaya**
97. **Chris Pratt**
98. **Zoe Saldaña**
99. **Bradley Cooper**
100. **Brad Pitt**
101. **Leonardo DiCaprio**
102. **Tom Cruise**
103. **Quentin Tarantino**
104. **Keanu Reeves**
105. **Joaquin Phoenix**
106. **Margot Robbie**
107. **Emma Stone**
108. **Meryl Streep**
109. **Ana de Armas**
110. **Sydney Sweeney**
111. **Anya Taylor-Joy**
112. **Sam Altman**
113. **Dario Amodei**
114. **Cristiano Ronaldo**
115. **Lionel Messi**
116. **Elon Musk**
117. **Taylor Swift**
118. **LeBron James**
119. **Narendra Modi**
120. **Bill Gates**
121. **Mark Zuckerberg**
122. **Beyoncé**
123. **Rihanna**
124. **Justin Bieber**
125. **Shakira**
126. **Jackie Chan**
127. **Kim Kardashian**
128. **MrBeast** (Jimmy Donaldson)
129. **Shah Rukh Khan**
130. **Johnny Depp**
131. **Timothée Chalamet**
132. **Robert Pattinson**
133. **Florence Pugh**
134. **Henry Cavill**
135. **Christopher Nolan**
136. **Matthew McConaughey**
137. **Christian Bale**
138. **Heath Ledger**
139. **Pedro Pascal**

### 10. Tech Leaders, Streamers & YouTubers (17)
140. **Jensen Huang**
141. **Pavel Durov**
142. **Vitalik Buterin**
143. **xQc** (Félix Lengyel)
144. **PewDiePie** (Felix Kjellberg)
145. **IShowSpeed** (Darren Watkins Jr.)
146. **DougDoug** (Douglas Wreden)
147. **Ludwig** (Ludwig Ahgren)
148. **Jerma985** (Jeremy Elbertson)
149. **Kai Cenat**
150. **MoistCr1TiKaL** (Charles White Jr.)
151. **Pokimane** (Imane Anys)
152. **Valkyrae** (Rachell Hofstetter)
153. **QTCinderella** (Blaire)
154. **Asmongold** (Zack Hoyt)
155. **Markiplier** (Mark Fischbach)
156. **Jacksepticeye** (Seán McLoughlin)

### 11. K-Pop — All 26 Groups & Soloists (192 unique idols)

*Duplicates across the original prompt (`BTS`, `MAMAMOO`, `TWICE`, `Stray Kids`, `ITZY`, and `Taemin` in both SHINee & solo) are merged cleanly below. Classic full lineups are included for groups with recent departures (`NewJeans` OT5, `Kep1er` OT9, `EVERGLOW` OT6, `ENHYPEN` OT7, `SHINee` OT5), and earlier former members are noted where relevant.*

#### TWICE (9)
157. **Nayeon** (TWICE)
158. **Jeongyeon** (TWICE)
159. **Momo** (TWICE)
160. **Sana** (TWICE)
161. **Jihyo** (TWICE)
162. **Mina** (TWICE)
163. **Dahyun** (TWICE)
164. **Chaeyoung** (TWICE)
165. **Tzuyu** (TWICE)

#### ITZY (5)
166. **Yeji** (ITZY)
167. **Lia** (ITZY)
168. **Ryujin** (ITZY)
169. **Chaeryeong** (ITZY)
170. **Yuna** (ITZY)

#### Dreamcatcher (7)
171. **JiU** (Dreamcatcher)
172. **SuA** (Dreamcatcher)
173. **Siyeon** (Dreamcatcher)
174. **Handong** (Dreamcatcher)
175. **Yoohyeon** (Dreamcatcher)
176. **Dami** (Dreamcatcher)
177. **Gahyun** (Dreamcatcher)

#### (G)I-DLE (5 active + 1 former = 6)
178. **Miyeon** ((G)I-DLE)
179. **Minnie** ((G)I-DLE)
180. **Soyeon** ((G)I-DLE)
181. **Yuqi** ((G)I-DLE)
182. **Shuhua** ((G)I-DLE)
183. **Soojin** *(former (G)I-DLE)*

#### aespa (4)
184. **Karina** (aespa)
185. **Giselle** (aespa)
186. **Winter** (aespa)
187. **Ningning** (aespa)

#### BLACKPINK (4)
188. **Jisoo** (BLACKPINK)
189. **Jennie** (BLACKPINK)
190. **Rosé** (BLACKPINK)
191. **Lisa** (BLACKPINK)

#### IVE (6)
192. **Gaeul** (IVE)
193. **An Yujin** (IVE)
194. **Rei** (IVE)
195. **Jang Wonyoung** (IVE)
196. **Liz** (IVE)
197. **Leeseo** (IVE)

#### Stray Kids (8)
198. **Bang Chan** (Stray Kids)
199. **Lee Know** (Stray Kids)
200. **Changbin** (Stray Kids)
201. **Hyunjin** (Stray Kids)
202. **Han** (Stray Kids)
203. **Felix** (Stray Kids)
204. **Seungmin** (Stray Kids)
205. **I.N** (Stray Kids)

#### Kep1er (9 — OT9: 6 active + 3 former)
206. **Choi Yujin** (Kep1er)
207. **Xiaoting** (Kep1er)
208. **Chaehyun** (Kep1er)
209. **Dayeon** (Kep1er)
210. **Hikaru** (Kep1er)
211. **Huening Bahiyyih** (Kep1er)
212. **Mashiro** *(former Kep1er)*
213. **Yeseo** *(former Kep1er)*
214. **Youngeun** *(former Kep1er)*

#### Oh My Girl (6)
215. **Hyojung** (Oh My Girl)
216. **Mimi** (Oh My Girl)
217. **YooA** (Oh My Girl)
218. **Seunghee** (Oh My Girl)
219. **Yubin** (Oh My Girl)
220. **Arin** (Oh My Girl)

#### EVERGLOW (6 — OT6: 4 active + 2 former)
221. **E:U** (EVERGLOW)
222. **Sihyeon** (EVERGLOW)
223. **Onda** (EVERGLOW)
224. **Aisha** (EVERGLOW)
225. **Mia** *(former EVERGLOW)*
226. **Yiren** *(former EVERGLOW)*

#### BTS (7)
227. **RM** (BTS)
228. **Jin** (BTS)
229. **Suga** (BTS)
230. **J-Hope** (BTS)
231. **Jimin** (BTS)
232. **V** (BTS)
233. **Jungkook** (BTS)

#### MAMAMOO (4)
234. **Solar** (MAMAMOO)
235. **Moonbyul** (MAMAMOO)
236. **Wheein** (MAMAMOO)
237. **Hwasa** (MAMAMOO)

#### ENHYPEN (7 — OT7: 6 active + 1 former)
238. **Jungwon** (ENHYPEN)
239. **Heeseung** *(former ENHYPEN)*
240. **Jay** (ENHYPEN)
241. **Jake** (ENHYPEN)
242. **Sunghoon** (ENHYPEN)
243. **Sunoo** (ENHYPEN)
244. **Ni-ki** (ENHYPEN)

#### ATEEZ (8)
245. **Hongjoong** (ATEEZ)
246. **Seonghwa** (ATEEZ)
247. **Yunho** (ATEEZ)
248. **Yeosang** (ATEEZ)
249. **San** (ATEEZ)
250. **Mingi** (ATEEZ)
251. **Wooyoung** (ATEEZ)
252. **Jongho** (ATEEZ)

#### Red Velvet (5)
253. **Irene** (Red Velvet)
254. **Seulgi** (Red Velvet)
255. **Wendy** (Red Velvet)
256. **Joy** (Red Velvet)
257. **Yeri** (Red Velvet)

#### EXO (9 active)
258. **Xiumin** (EXO)
259. **Suho** (EXO)
260. **Lay** (EXO)
261. **Baekhyun** (EXO)
262. **Chen** (EXO)
263. **Chanyeol** (EXO)
264. **D.O.** (EXO)
265. **Kai** (EXO)
266. **Sehun** (EXO)

#### MOMOLAND (9 — 6 reunited + 3 classic former)
267. **Hyebin** (MOMOLAND)
268. **Jane** (MOMOLAND)
269. **Nayun** (MOMOLAND)
270. **JooE** (MOMOLAND)
271. **Ahin** (MOMOLAND)
272. **Nancy** (MOMOLAND)
273. **Yeonwoo** *(former MOMOLAND)*
274. **Taeha** *(former MOMOLAND)*
275. **Daisy** *(former MOMOLAND)*

#### TXT / TOMORROW X TOGETHER (5)
276. **Soobin** (TXT)
277. **Yeonjun** (TXT)
278. **Beomgyu** (TXT)
279. **Taehyun** (TXT)
280. **Hueningkai** (TXT)

#### SEVENTEEN (13)
281. **S.Coups** (SEVENTEEN)
282. **Jeonghan** (SEVENTEEN)
283. **Joshua** (SEVENTEEN)
284. **Jun** (SEVENTEEN)
285. **Hoshi** (SEVENTEEN)
286. **Wonwoo** (SEVENTEEN)
287. **Woozi** (SEVENTEEN)
288. **DK** (SEVENTEEN)
289. **Mingyu** (SEVENTEEN)
290. **The8** (SEVENTEEN)
291. **Seungkwan** (SEVENTEEN)
292. **Vernon** (SEVENTEEN)
293. **Dino** (SEVENTEEN)

#### NCT — All 25 Unique Active Members Across 127, DREAM, WayV & WISH (25)
*(`Mark` and `Haechan` promote in both NCT 127 and NCT DREAM and are counted once each. Former NCT members `Taeil`, `Lucas`, `Shotaro`, `Sungchan` are excluded from the active 25 unless added separately.)*
294. **Johnny** (NCT 127)
295. **Taeyong** (NCT 127)
296. **Yuta** (NCT 127)
297. **Doyoung** (NCT 127)
298. **Jaehyun** (NCT 127)
299. **Jungwoo** (NCT 127)
300. **Mark** (NCT 127 / NCT DREAM)
301. **Haechan** (NCT 127 / NCT DREAM)
302. **Renjun** (NCT DREAM)
303. **Jeno** (NCT DREAM)
304. **Jaemin** (NCT DREAM)
305. **Chenle** (NCT DREAM)
306. **Jisung** (NCT DREAM)
307. **Kun** (WayV)
308. **Ten** (WayV)
309. **Winwin** (WayV)
310. **Xiaojun** (WayV)
311. **Hendery** (WayV)
312. **Yangyang** (WayV)
313. **Sion** (NCT WISH)
314. **Riku** (NCT WISH)
315. **Yushi** (NCT WISH)
316. **Jaehee** (NCT WISH)
317. **Ryo** (NCT WISH)
318. **Sakuya** (NCT WISH)

#### SHINee (5 — OT5)
319. **Onew** (SHINee)
320. **Key** (SHINee)
321. **Minho** (SHINee)
322. **Taemin** (SHINee / Soloist)
323. **Jonghyun** (SHINee)

#### LE SSERAFIM (5)
324. **Sakura** (LE SSERAFIM)
325. **Kim Chaewon** (LE SSERAFIM)
326. **Huh Yunjin** (LE SSERAFIM)
327. **Kazuha** (LE SSERAFIM)
328. **Hong Eunchae** (LE SSERAFIM)

#### NewJeans (5 — OT5: 4 active + Danielle)
329. **Minji** (NewJeans)
330. **Hanni** (NewJeans)
331. **Danielle** *(former NewJeans)*
332. **Haerin** (NewJeans)
333. **Hyein** (NewJeans)

#### NMIXX (6)
334. **Lily** (NMIXX)
335. **Haewon** (NMIXX)
336. **Sullyoon** (NMIXX)
337. **Bae** (NMIXX)
338. **Jiwoo** (NMIXX)
339. **Kyujin** (NMIXX)

#### KISS OF LIFE (4)
340. **Julie** (KISS OF LIFE)
341. **Natty** (KISS OF LIFE)
342. **Belle** (KISS OF LIFE)
343. **Haneul** (KISS OF LIFE)

#### K-Pop Soloists (5 unique; Taemin listed under SHINee above)
344. **Jay Park**
345. **IU** (Lee Ji-eun)
346. **G-Dragon** (Kwon Ji-yong)
347. **Chungha** (Kim Chung-ha)
348. **Sunmi** (Lee Sun-mi)

---

## Summary Counts

| Category | Entries |
| --- | ---: |
| Star Wars (incl. Natalie Portman @ 20 / 30 / 40) | 18 |
| Harry Potter (later films, incl. 3 Dursleys) | 21 |
| The Lord of the Rings | 9 |
| KPop Demon Hunters (animated) | 3 |
| Game of Thrones / House of the Dragon | 4 |
| The Boys | 2 |
| Wednesday | 10 |
| Arcane (animated) | 6 |
| Global Actors, Politicians, Tech, Music & Sports | 66 |
| Tech Leaders, Streamers & YouTubers | 17 |
| K-Pop (26 groups + 5 soloists; Taemin shared with SHINee) | 192 |
| **Total** | **348** |
