"""Turns an ONNX network into the small file that the package `seeing` runs.

python pack.py model.onnx out.net [--bytes] [--list]

`--bytes` keeps a weight in one byte instead of two.
"""
import struct
import sys
import zlib

import numpy as np
import onnx
from onnx import helper, numpy_helper
from onnx.reference import ReferenceEvaluator

KINDS = ["conv", "depthwise", "curve", "scale", "join", "matmul", "softmax", "norm", "resize", "permute", "concat"]
CURVES = ["relu", "gelu", "tanh", "exp", "squash", "silu"]
CURVE_OF = {"Relu": "relu", "Tanh": "tanh", "Exp": "exp"}
RENAMES = {"Cast", "Reshape", "Identity", "Squeeze", "Unsqueeze", "Flatten"}
COMMUTES = {"Add", "Mul"}
EFFORT = {"curve": 40, "softmax": 40, "norm": 30, "permute": 60}

GELU = ("Mul", ("Mul", "x", 0.5), ("Add", ("Tanh", ("Mul", ("Add", "x", ("Mul", ("Mul", ("Mul", "x", "x"), "x"), 0.044715)), 0.7978846)), 1.0))
MEAN = ("ReduceMean", "x")
APART = ("Sub", "x", MEAN)
SPREADS = [("ReduceMean", ("Mul", APART, APART)), ("Relu", ("Sub", ("ReduceMean", ("Mul", "x", "x")), ("Mul", MEAN, MEAN)))]
NORMS = [("Mul", APART, ("Mul", ("Reciprocal", ("Sqrt", ("Add", spread, "#least"))), "#gain")) for spread in SPREADS]
SIZE = ("Abs", "x")
INSIDE = ("LessOrEqual", SIZE, 1.0)
SQUASH = ("Add", ("Mul", ("Cast", INSIDE), "x"), ("Mul", ("Div", ("Sign", "x"), ("Sub", 2.0, ("Min", SIZE, 2.0))), ("Cast", ("Not", INSIDE))))
SILU = ("Mul", "x", ("Sigmoid", "x"))


class Grid:
    def __init__(self, shape, given=None):
        self.shape, self.given = tuple(int(n) for n in shape), given
        self.size = int(np.prod(self.shape))
        self.keep, self.made, self.first, self.last, self.slot = 1, 0, None, 0, None


class View:
    def __init__(self, grid, shape=None):
        self.grid, self.shape = grid, tuple(int(n) for n in shape or grid.shape)

    by_rows = property(lambda self: self.shape == self.grid.shape)


class Value:
    """An array of the ONNX graph: for each of its numbers, the place in a grid where it lies."""

    def __init__(self, grid, places):
        self.grid, self.places, self.shape = grid, places, places.shape

    @classmethod
    def whole(cls, grid, shape):
        return cls(grid, np.arange(grid.size).reshape(shape))

    @classmethod
    def picture(cls, grid):
        return cls(grid, np.arange(grid.size).reshape(1, *grid.shape).transpose(0, 3, 1, 2))


class Op:
    def __init__(self, kind, ins, out, **facts):
        self.kind, self.ins, self.out = kind, ins, out
        self.__dict__.update(facts)

    @property
    def bare(self):
        return self.kind in ("conv", "depthwise") and not self.relu

    @property
    def dense(self):
        return self.kind == "conv" and self.kernel == (1, 1) and self.stride == (1, 1) and self.up == 1

    @property
    def work(self):
        high, wide, deep = self.out.shape
        if self.kind == "conv":
            return wide // self.up * self.weights[0].size
        if self.kind == "matmul":
            return (wide + 40) * deep * self.long
        return wide * deep * (6 * len(self.taps) if self.kind == "depthwise" else EFFORT.get(self.kind, 20))

    def reads(self, view, y):
        high = view.shape[0]
        if not view.by_rows or self.kind in ("matmul", "permute"):
            return 0, view.grid.shape[0]
        if self.kind in ("conv", "depthwise"):
            top = y // self.up * self.stride[0] - self.pads[0]
            return max(top, 0), min(top + self.kernel[0], high)
        if self.kind == "resize" and self.smooth:
            top = int(np.floor((y + 0.5) / self.times - 0.5))
            return max(top, 0), min(top + 2, high)
        if self.kind == "resize":
            return y // self.times, y // self.times + 1
        return y, y + 1


class Reader:
    def __init__(self, path):
        graph = onnx.shape_inference.infer_shapes(settled(onnx.load(path))).graph
        self.consts = {i.name: numpy_helper.to_array(i) for i in graph.initializer}
        self.makers = {o: n for n in graph.node for o in n.output}
        self.shapes = {v.name: tuple(d.dim_value for d in v.type.tensor_type.shape.dim) for v in [*graph.value_info, *graph.output, *graph.input]}
        self.shapes.update({name: const.shape for name, const in self.consts.items()})
        self.ops, self.moved, self.normed = [], {}, {}
        self.values = {i.name: Value.whole(Grid(boxed(self.shapes[i.name])), self.shapes[i.name]) for i in graph.input}
        self.inputs = [value.grid for value in self.values.values()]
        self.values.update({name: Value.whole(Grid(boxed(const.shape), const), const.shape) for name, const in self.consts.items()})
        self.outputs = {o.name: self.lay(self.value(o.name)) for o in graph.output}

    def match(self, pattern, name, found):
        if isinstance(pattern, str):
            return (pattern[0] != "#" or name in self.consts) and found.setdefault(pattern, name) == name
        while name in self.makers and self.makers[name].op_type == "Reshape":
            name = self.makers[name].input[0]
        if isinstance(pattern, float):
            return name in self.consts and self.consts[name].size == 1 and abs(self.consts[name].item() - pattern) < 1e-5
        node = self.makers.get(name)
        if node is None or node.op_type != pattern[0]:
            return False
        names = list(node.input)[: len(pattern) - 1]
        for order in [names, names[::-1]] if pattern[0] in COMMUTES else [names]:
            trial = dict(found)
            if all(self.match(part, given, trial) for part, given in zip(pattern[1:], order)):
                found.update(trial)
                return True
        return False

    def value(self, name):
        if name not in self.values:
            self.values[name] = self.folded(name) or self.make(name)
        return self.values[name]

    def add(self, kind, ins, shape, **facts):
        out = Grid(shape)
        self.ops.append(Op(kind, ins, out, **facts))
        return out

    def lay(self, value, order=None):
        """A view that has the numbers of a value one after another in the wanted order."""
        places = value.places.transpose(order) if order else value.places
        shape, flat = boxed(places.shape), places.reshape(-1)
        if np.array_equal(flat, np.arange(value.grid.size)):
            return View(value.grid, shape)
        if value.grid.given is not None:
            return View(Grid(shape, value.grid.given.reshape(-1)[flat]))
        key = (value.grid, shape, flat.tobytes())
        if key not in self.moved:
            self.moved[key] = self.add("permute", [View(value.grid)], shape, walk=walk(flat))
        return View(self.moved[key])

    def bend(self, name, curve):
        value = self.value(name)
        return Value(self.add("curve", [View(value.grid)], value.grid.shape, curve=curve), value.places)

    def stretch(self, value, gain, shift):
        return Value(self.add("scale", [View(value.grid)], value.grid.shape, gain=gain, shift=shift), value.places)

    def settle(self, value, array):
        """An array laid out the way the value lies in its grid."""
        settled = np.empty(value.grid.size, array.dtype)
        settled[value.places] = np.broadcast_to(array, value.shape)
        return settled.reshape(value.grid.shape)

    def folded(self, name):
        for pattern, curve in ((GELU, "gelu"), (SQUASH, "squash"), (SILU, "silu")):
            found = {}
            if self.match(pattern, name, found):
                return self.bend(found["x"], curve)
        for pattern in NORMS:
            found = {}
            if self.match(pattern, name, found):
                source, least, gain = found["x"], self.consts[found["#least"]].item(), self.consts[found["#gain"]]
                if source not in self.normed:
                    view = self.lay(self.value(source))
                    self.normed[source] = Value.whole(self.add("norm", [view], view.shape, least=least), self.shapes[source])
                gain = self.settle(self.normed[source], gain)[0, 0]
                return self.stretch(self.normed[source], gain, np.zeros_like(gain))
        return None

    def combine(self, adds, left, right, shape):
        if self.shapes[left] != shape or left in self.consts:
            left, right = right, left
        value = self.value(left)
        view = View(value.grid)
        if right in self.consts:
            const = self.settle(value, self.consts[right].astype(np.float32))
            each = const[0, 0]
            if (const == each).all():
                return self.stretch(value, np.ones_like(each), each) if adds else self.stretch(value, each, np.zeros_like(each))
            other = View(Grid(const.shape, const))
        else:
            second = self.value(right)
            places = self.settle(value, second.places)
            high, wide, deep = places.shape
            if second.grid.size == value.grid.size:
                other = self.lay(Value(second.grid, places))
            else:
                other = View(second.grid, (high, 1, deep))
                assert (places == np.arange(high * deep).reshape(high, 1, deep)).all(), "only a row of pixels can share one pixel"
        return Value(self.add("join", [view, other], value.grid.shape, adds=adds), value.places)

    def side(self, name, shape):
        value = self.value(name)
        return Value(value.grid, value.places.reshape(shape))

    def matmul(self, left, right, shape):
        """Both sides come as batches of rows as long as the sum. The side with more rows goes first, so that the other is packed once for many."""
        left, right = (relaid(side) for side in (left, right))
        turned = right.shape[1] > left.shape[1] and right.places[0, 0, -1] == right.shape[2] - 1
        if turned:
            left, right = right, left
        a, a_steps = self.strided(left, True)
        b, b_steps = self.strided(right, False)
        batch, rows, long = left.shape
        out = self.add("matmul", [a, b], (batch, rows, right.shape[1]), long=long, steps=(*a_steps[:2], b_steps[0], b_steps[2], b_steps[1]))
        places = np.arange(out.size).reshape(out.shape)
        return Value(out, (places.transpose(0, 2, 1) if turned else places).reshape(shape))

    def strided(self, side, close):
        places = side.places
        steps = [int(places[tuple(int(i == axis and n > 1) for i, n in enumerate(places.shape))]) for axis in range(3)]
        if steps[2] in ((1,) if close else (1, steps[2])) and np.array_equal(places, np.tensordot(steps, np.indices(places.shape), 1)):
            return View(side.grid), steps
        return self.lay(side), [places[0].size, places.shape[2], 1]

    def make(self, name):
        node, shape = self.makers[name], self.shapes[name]
        facts = {a.name: helper.get_attribute_value(a) for a in node.attribute}
        kind, first, second = node.op_type, node.input[0], node.input[1] if len(node.input) > 1 else None
        if kind in CURVE_OF:
            return self.bend(first, CURVE_OF[kind])
        if kind == "BatchNormalization":
            value = self.value(first)
            eps = facts.get("epsilon", 1e-5)
            gain = (self.consts[node.input[1]] / np.sqrt(self.consts[node.input[4]] + eps)).astype(np.float32)
            shift = (self.consts[node.input[2]] - self.consts[node.input[3]] * gain).astype(np.float32)
            bcast = (1, -1, *([1] * (len(shape) - 2)))
            return self.stretch(value, self.settle(value, gain.reshape(bcast))[0, 0], self.settle(value, shift.reshape(bcast))[0, 0])
        if kind == "PRelu":
            value = self.value(first)
            slope = self.settle(value, self.consts[second].astype(np.float32))[0, 0]
            pos = self.add("curve", [View(value.grid)], value.grid.shape, curve="relu")
            neg_in = self.add("scale", [View(value.grid)], value.grid.shape, gain=-np.ones_like(slope), shift=np.zeros_like(slope))
            neg_relu = self.add("curve", [View(neg_in)], value.grid.shape, curve="relu")
            neg = self.add("scale", [View(neg_relu)], value.grid.shape, gain=-slope, shift=np.zeros_like(slope))
            return Value(self.add("join", [View(pos), View(neg)], value.grid.shape, adds=True), value.places)
        if kind in RENAMES:
            return Value(self.value(first).grid, self.value(first).places.reshape(shape))
        if kind == "Transpose":
            return Value(self.value(first).grid, self.value(first).places.transpose(facts["perm"]))
        if kind in COMMUTES:
            return self.combine(kind == "Add", first, second, shape)
        if kind == "Sub" and second in self.consts:
            self.consts[second + " taken"], self.shapes[second + " taken"] = -self.consts[second], self.shapes[second]
            return self.combine(True, first, second + " taken", shape)
        if kind in ("Conv", "ConvTranspose"):
            return self.conv(node, kind == "ConvTranspose", facts, shape)
        if kind == "Gemm" or kind == "MatMul" and second in self.consts and self.consts[second].ndim == 2:
            assert facts.get("alpha", 1) == facts.get("beta", 1) == 1 and not facts.get("transA"), name
            view, weights = self.lay(self.value(first)), self.consts[second].T if facts.get("transB") else self.consts[second]
            grid = self.add("conv", [view], (*view.shape[:2], shape[-1]), weights=weights[None], bias=self.bias(node, shape[-1])[None], kernel=(1, 1), stride=(1, 1), pads=(0, 0), up=1, relu=False)
            return Value.whole(grid, shape)
        if kind == "MatMul":
            left, right = (self.side(n, (np.prod(self.shapes[n][:-2], dtype=int), *self.shapes[n][-2:])) for n in (first, second))
            return self.matmul(left, Value(right.grid, right.places.transpose(0, 2, 1)), shape)
        if kind == "ReduceSum" and self.makers[first].op_type == "Mul":
            whole, share = sorted(self.makers[first].input, key=lambda n: -np.prod(self.shapes[n]))
            batch, long, deep = self.shapes[whole][-3:]
            assert self.shapes[share][-3:] == (batch, long, 1) and shape[-3:] == (batch, 1, deep), name
            return self.matmul(self.side(share, (batch, 1, long)), Value(self.value(whole).grid, self.value(whole).places.reshape(batch, long, deep).transpose(0, 2, 1)), shape)
        if kind == "Softmax":
            assert facts.get("axis", -1) in (-1, len(shape) - 1), name
            view = self.lay(self.value(first))
            return Value.whole(self.add("softmax", [view], view.shape), shape)
        if kind == "Resize":
            view, smooth = self.lay(self.value(first), (0, 2, 3, 1)), facts["mode"] == b"linear"
            assert not smooth or facts["coordinate_transformation_mode"] in (b"half_pixel", b"pytorch_half_pixel"), name
            return Value.picture(self.add("resize", [view], (*shape[2:], shape[1]), times=shape[2] // view.shape[0], smooth=smooth))
        if kind == "Concat":
            order = (0, 2, 3, 1) if len(shape) == 4 else tuple(range(len(shape)))
            left, right = (self.lay(self.value(n), order) for n in node.input)
            high, wide, deep = left.shape
            axis = order.index(facts["axis"] % len(shape)) - len(shape)
            assert axis in (-1, -2), name
            grid = self.add("concat", [left, right], (high, wide, deep + right.shape[2]) if axis == -1 else (high, wide + right.shape[1], deep), times=wide if axis == -1 else 1)
            return Value.picture(grid) if len(shape) == 4 else Value.whole(grid, shape)
        raise NotImplementedError(f"{kind} ({name})")

    def bias(self, node, deep):
        return self.consts[node.input[2]] if len(node.input) > 2 else np.zeros(deep)

    def conv(self, node, grows, facts, shape):
        view, weights = self.lay(self.value(node.input[0]), (0, 2, 3, 1)), self.consts[node.input[1]]
        layout, deep, bias = (*shape[2:], shape[1]), shape[1], self.bias(node, shape[1])
        kernel, stride, pads, groups = weights.shape[2:], tuple(facts.get("strides", (1, 1))), tuple(facts.get("pads", (0, 0, 0, 0))), facts.get("group", 1)
        assert set(facts.get("dilations", [1])) == {1}
        if grows:
            up = stride[0]
            assert kernel == stride == (up, up) and not any(pads) and groups == 1
            sheets = weights.transpose(2, 0, 3, 1).reshape(up, -1, up * deep)
            return Value.picture(self.add("conv", [view], layout, weights=sheets, bias=np.tile(bias, (up, up)), kernel=(1, 1), stride=(1, 1), pads=(0, 0), up=up, relu=False))
        taps = weights.transpose(2, 3, 1, 0).reshape(-1, deep)
        if groups == 1:
            return Value.picture(self.add("conv", [view], layout, weights=taps[None], bias=bias[None], kernel=kernel, stride=stride, pads=pads, up=1, relu=False))
        if groups == deep and weights.shape[1] == 1:
            if kernel == stride == (1, 1):
                return Value.picture(self.add("scale", [view], layout, gain=taps[0], shift=bias))
            return Value.picture(self.add("depthwise", [view], layout, taps=taps, bias=bias, kernel=kernel, stride=stride, pads=pads, up=1, relu=False))
        in_per_g, out_per_g = weights.shape[1], deep // groups
        dense_w = np.zeros((deep, groups * in_per_g, *kernel), dtype=weights.dtype)
        for g in range(groups):
            dense_w[g * out_per_g : (g + 1) * out_per_g, g * in_per_g : (g + 1) * in_per_g] = weights[g * out_per_g : (g + 1) * out_per_g]
        taps = dense_w.transpose(2, 3, 1, 0).reshape(-1, deep)
        return Value.picture(self.add("conv", [view], layout, weights=taps[None], bias=bias[None], kernel=kernel, stride=stride, pads=pads, up=1, relu=False))


def boxed(shape):
    """Any shape as rows, pixels and channels."""
    return (int(np.prod(shape[:-2])), *(1, 1, *shape)[-2:])


def settled(model):
    """The model with everything that does not depend on its inputs already worked out."""
    for inp in model.graph.input:
        for d in inp.type.tensor_type.shape.dim:
            if d.dim_value == 0:
                d.dim_value = 1
    graph, consts = model.graph, {i.name: numpy_helper.to_array(i) for i in model.graph.initializer}
    for node in list(graph.node):
        if all(name in consts for name in node.input):
            made = dict(zip(node.output, ReferenceEvaluator(node).run(None, {name: consts[name] for name in node.input})))
            consts.update(made)
            graph.initializer.extend(numpy_helper.from_array(const, name) for name, const in made.items())
            graph.node.remove(node)
    return model


def relaid(side):
    given = side.grid.given
    return side if given is None else Value.whole(Grid(side.shape, given.reshape(-1)[side.places]), side.shape)


def walk(places):
    """A list of places as nested loops: how many times, and how far each time."""
    loops = []
    while len(places) > 1:
        step = places[1] - places[0]
        bends = np.flatnonzero(np.diff(places) != step)
        run = int(bends[0]) + 1 if len(bends) else len(places)
        loops.insert(0, (run, int(step)))
        places = places.reshape(-1, run)[:, 0]
    return loops


def stretched(op, gain, shift):
    """The op with a scale that came after it."""
    if op.kind == "scale":
        op.gain, op.shift = op.gain * gain, op.shift * gain + shift
    elif op.kind == "depthwise":
        op.taps, op.bias = op.taps * gain, op.bias * gain + shift
    else:
        gain, shift = np.tile(gain, op.up), np.tile(shift, op.up)
        op.weights, op.bias = op.weights * gain, op.bias * gain + shift


def absorbed(scale, op):
    """The convolution with a scale that came before it."""
    times = op.weights.shape[1] // len(scale.gain)
    gain, shift = np.tile(scale.gain, times), np.tile(scale.shift, times)
    op.bias, op.weights = op.bias + shift @ op.weights, op.weights * gain[:, None]
    op.ins = [View(scale.ins[0].grid, op.ins[0].shape)]


def merged(before, op):
    """Two convolutions with nothing bent in between are one."""
    phases, long, inner = before.weights.shape[0], before.weights.shape[1], op.weights.shape[1]
    weights = before.weights.reshape(phases, long, before.up, inner) @ op.weights[0]
    bias = before.bias.reshape(phases, before.up, inner) @ op.weights[0] + op.bias[0]
    facts = {name: getattr(before, name) for name in ("kernel", "stride", "pads", "up")}
    return Op("conv", before.ins, op.out, weights=weights.reshape(phases, long, -1), bias=bias.reshape(phases, -1), relu=op.relu, **facts)


def total(ops):
    return sum(op.work * op.out.shape[0] for op in ops)


def simpler(ops, kept):
    """One thing folded into its neighbour, or nothing when all is folded."""
    users = {}
    for op in ops:
        for view in op.ins:
            users.setdefault(view.grid, []).append((op, view))
    for op in ops:
        after = users.get(op.out, [])
        if op.out in kept or not after:
            continue
        near = [user for user, _ in after]
        if len(near) == 1 and near[0].kind == "scale" and (op.bare or op.kind == "scale"):
            stretched(op, near[0].gain, near[0].shift)
            op.out = near[0].out
            return [other for other in ops if other is not near[0]]
        if len(near) == 1 and near[0].kind == "curve" and near[0].curve == "relu" and op.bare:
            op.relu, op.out = True, near[0].out
            return [other for other in ops if other is not near[0]]
        if op.kind == "scale" and all(user.kind == "conv" and view.shape[2] == op.out.shape[2] and not (any(user.pads) and op.shift.any()) for user, view in after):
            for user in near:
                absorbed(op, user)
            return [other for other in ops if other is not op]
        if op.kind == "conv" and op.bare and all(user.dense and view.by_rows for user, view in after):
            joined = {user: merged(op, user) for user in near}
            if total(joined.values()) < total([op, *near]):
                return [joined.get(other, other) for other in ops if other is not op]
    return None


def schedule(ops, inputs, outputs):
    """The order of the rows: whatever is furthest along goes first, so that few rows wait in memory."""
    order, done, now = [], [0] * len(ops), 0
    for grid in inputs:
        grid.made = grid.keep = grid.shape[0]
    while True:
        for at in reversed(range(len(ops))):
            op = ops[at]
            if done[at] < op.out.shape[0] and all(view.grid.given is not None or op.reads(view, done[at])[1] <= view.grid.made for view in op.ins):
                break
        else:
            break
        for view in op.ins:
            grid = view.grid
            grid.keep, grid.last = max(grid.keep, grid.made - op.reads(view, done[at])[0]), now
        op.out.first = now if op.out.first is None else op.out.first
        op.out.last = now
        op.out.made += 1
        done[at] += 1
        now += 1
        order.append(at)
    assert all(count == op.out.shape[0] for count, op in zip(done, ops))
    for view in outputs:
        view.grid.keep, view.grid.last = view.grid.shape[0], now
    return order


def place(ops, inputs):
    """Rows whose lives do not overlap share a slot. The inputs have the first slots for themselves."""
    slots, lives = [grid.size for grid in inputs], [[(0, 1 << 60)] for _ in inputs]
    for at, grid in enumerate(inputs):
        grid.slot = at
    room = lambda grid: grid.keep * grid.size // grid.shape[0]
    for grid in sorted((op.out for op in ops), key=room, reverse=True):
        for at, taken in enumerate(lives):
            if all(grid.last < first or grid.first > last for first, last in taken):
                break
        else:
            at = len(slots)
            slots.append(room(grid))
            lives.append([])
        grid.slot = at
        lives[at].append((grid.first, grid.last))
    consts = {view.grid: None for op in ops for view in op.ins if view.grid.given is not None}
    for at, grid in enumerate(consts):
        grid.slot, grid.keep = len(slots) + at, grid.shape[0]
    return slots, list(consts)


class Writer:
    def __init__(self, width):
        self.out, self.width = bytearray(), width
        self.words(width)

    def words(self, *numbers):
        self.out += struct.pack(f"<{len(numbers)}I", *(int(n) for n in numbers))

    def floats(self, array):
        self.out += np.asarray(array, "<f4").tobytes()

    def table(self, table):
        """Whole numbers of one or two bytes, and every column has a step of its own."""
        steps = np.maximum(np.abs(table).max(0), 1e-30) / (2 ** (8 * self.width - 1) - 1)
        self.floats(steps)
        self.out += np.rint(table / steps).astype(f"<i{self.width}").tobytes()

    def view(self, view):
        high, wide, deep = view.shape
        self.words(view.grid.slot, high, wide, deep, view.grid.keep if view.by_rows else high)

    def op(self, op):
        self.words(KINDS.index(op.kind), -(-op.work // 1000))
        for view in (op.ins[0], op.ins[-1], View(op.out)):
            self.view(view)
        if op.kind in ("conv", "depthwise"):
            self.words(*op.kernel, *op.stride, *op.pads[:2], op.relu)
        if op.kind == "conv":
            self.words(*op.weights.shape)
            for weights, bias in zip(op.weights, op.bias):
                self.floats(bias)
                self.table(weights)
        elif op.kind == "depthwise":
            self.floats(op.bias)
            self.table(op.taps)
        elif op.kind == "curve":
            self.words(CURVES.index(op.curve))
        elif op.kind == "scale":
            times = 8 // np.gcd(8, len(op.gain))
            times = times if op.out.shape[1] % times == 0 else 1
            self.words(times * len(op.gain))
            self.floats(np.tile(op.gain, times))
            self.floats(np.tile(op.shift, times))
        elif op.kind == "join":
            self.words(op.adds)
        elif op.kind == "matmul":
            self.words(op.long, *op.steps)
        elif op.kind == "norm":
            self.floats(op.least)
        elif op.kind == "resize":
            self.words(op.times, op.smooth)
        elif op.kind == "permute":
            self.words(len(op.walk), *(n for loop in op.walk for n in loop))
        elif op.kind == "concat":
            self.words(op.times)


def pack(source, width):
    net = Reader(source)
    ops, outputs = net.ops, net.outputs.values()
    while folded := simpler(ops, {view.grid for view in outputs}):
        ops = folded
    order = schedule(ops, net.inputs, outputs)
    slots, consts = place(ops, net.inputs)
    file = Writer(width)
    file.words(len(slots), *slots, len(consts))
    for grid in consts:
        table = grid.given.reshape(-1, grid.shape[2])
        file.words(*table.shape)
        file.table(table)
    file.words(len(ops))
    for op in ops:
        file.op(op)
    turns = np.flatnonzero(np.diff(order, prepend=-1, append=-1))
    file.words(len(turns) - 1, *(n for at, end in zip(turns, turns[1:]) for n in (order[at], end - at)))
    file.words(len(outputs))
    for name, view in net.outputs.items():
        file.words(len(name.encode()))
        file.out += name.encode()
        file.view(view)
    return ops, slots, b"SEEN" + struct.pack("<I", zlib.crc32(file.out)) + file.out


def main():
    source, target = sys.argv[1:3]
    ops, slots, file = pack(source, 1 if "--bytes" in sys.argv else 2)
    with open(target, "wb") as out:
        out.write(file)
    print(f"{target}: {len(file) / 1e6:.2f} MB, {len(ops)} ops, {total(ops) / 1e9:.2f} billion multiplications, {sum(slots) * 4 / 1e6:.1f} MB to run")
    if "--list" in sys.argv:
        for op in ops:
            print(f"{op.kind:9} {op.out.shape} keeps {op.out.keep} in {op.out.slot}, from {[view.shape for view in op.ins]}, {op.work * op.out.shape[0] / 1e6:.1f} million")


if __name__ == "__main__":
    main()
