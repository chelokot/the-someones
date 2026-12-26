# Bodies

A person below the head: a body of twenty sliders, what it wears, and the bones that move it. `people` still decides how somebody walks, sits and talks.

```blood
let kit = bodies.Kit.read(file)?
let look = people.Look.of("Ada")
let dressed = kit.dress(bodies.Shape.of(look, "Ada", 30.0), bodies.Wear.of(look), bodies.Skull {})
let person = people.Person.of("Ada", dressed.bones.rest.clone())
person.step(.Walking, place, now, dt)
dressed.bones.write(person, bodies.Flesh.of(look), mut row)
```

`dressed.figure` goes to the card once; `row` holds `bodies.ROW_TEXELS` texels for each person and frame. A changed slider means `kit.dress` again and `person.reshape(dressed.bones.rest.clone())`.

## Baking `web/bodies.bin`
The sources stay outside the repository, in one folder: `mh`, a checkout of github.com/makehumancommunity/makehuman, and `packs`, with these packs from static.makehumancommunity.org unpacked each into its own folder: `makehuman_system_assets`, `shirts01`, `suits01`, `dress01`, `shoes01`. The neck comes from `gnm_head.npz`, a part of github.com/google/gnm.

```sh
python -P bodies/tools/hang.py SOURCES            # lets the cloth settle; add names to do only those
python -P bodies/tools/bake.py SOURCES gnm_head.npz web/bodies.bin
```

It needs numpy, scipy and clang. Licences are in [LICENCES.md](LICENCES.md).
