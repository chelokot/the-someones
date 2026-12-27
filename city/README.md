# Aldermouth

The city around our yard is a plan first: a river, a port, an old town inside a ring where its walls stood, quarters that came later, and streets that lead somewhere. The yard is an ordinary one in Tannery Row.

`tools/plan.py` draws the streets, blocks, houses, parks and trees, `tools/flow.py` sends people across the city to find out where trams and shops belong, and `tools/bake.py` packs what they made into `web/city.bin`. The game reads that file with `City.read` and builds everything it shows from it.

The land behind the houses belongs to somebody too: every house has a paved yard at its back door and a garden behind walls, some have back buildings and workshops there, and what is left in the middle of a block is a green for everybody in it.

`tools/rules.py` says what may be built: how narrow and how deep a house people live in may be, how high without a lift, and how many people that makes. `House.homes` then gives every building its houses, stairs, flats and rooms, from the same plans as [our block](../floors): cottages and villas for a family, small and large flats, corner houses, and high ones with a lift.

```sh
pip install numpy scipy shapely networkx contourpy
mkdir -p build
python city/tools/plan.py && python city/tools/flow.py && python city/tools/bake.py web/city.bin
```

The same plan comes out every time. All of it is ours, no map of a real place is in it.
