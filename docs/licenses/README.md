# Where the big files come from

The game itself is under the GPL 3. The files below were made from the work of others and keep their terms.

| File | Made from | Terms |
| --- | --- | --- |
| `web/faces.bin` | the head of [GNM](https://github.com/google/GNM) by Google: its shape and the ways it bends, thinned out, turned into sliders and packed by `faces/tools/bake.py` | Apache 2.0 |
| `web/faces.bin` | the skins of [MakeHuman](http://www.makehumancommunity.org): the fine pattern of the skin, laid on that head | CC0 |
| `web/faces.bin` | official portraits of the United States Congress: the average colours of skin and how they vary, no single face | public domain |
| `web/landmarks.net` | the landmark network of GNM, packed by `seeing/tools/pack.py` | Apache 2.0 |
| `web/parts.net` | the selfie segmentation network of [MediaPipe](https://ai.google.dev/edge/mediapipe) by Google, packed the same way | Apache 2.0 |
| `web/beard.net` | trained by us on pictures the game painted | GPL 3 |
| `web/identity.net` | `w600k_mbf` (MobileFaceNet) from [InsightFace](https://github.com/deepinsight/insightface) `buffalo_s`, packed by `seeing/tools/pack.py` | non-commercial research only |
| `web/sculpt.bin` | 64-slider face basis trained by us on fitted portraits | GPL 3 |
| `web/city.bin` | drawn by our own rules in `city/tools`, no map of a real place is in it | GPL 3 |
| `web/bodies.bin` | bodies, clothes and shoes of MakeHuman and its community, by the makers named in [bodies/LICENCES.md](../../bodies/LICENCES.md) | CC0 |
| `web/bodies.bin` | the neck of the head of GNM, fitted to those bodies | Apache 2.0 |

[Apache 2.0](Apache-2.0.txt) is here in full.
