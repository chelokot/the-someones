# Aldermouth

The city around our yard is a plan first: a river, a port, an old town inside a ring where its walls stood, quarters that came later, and streets that lead somewhere. The yard is an ordinary one in Tannery Row.

`tools/plan.py` draws the streets, blocks, houses, parks and trees, `tools/flow.py` sends people across the city to find out where trams and shops belong, and `tools/bake.py` packs what they made into `web/city.bin`. The game reads that file with `City.read` and builds everything it shows from it.

```sh
pip install numpy scipy shapely networkx contourpy
mkdir -p build
python city/tools/plan.py && python city/tools/flow.py && python city/tools/bake.py web/city.bin
```

The same plan comes out every time. All of it is ours, no map of a real place is in it.
