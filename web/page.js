const EVENTS = ["frame", "size", "move", "look", "down", "up", "wheel", "key", "unkey", "type", "hold", "past", "line", "clock", "lost", "kept"]
const PLACES = ["position", "normal", "tone", "skin", "cloth", "bed", "place", "self", "cell"]
const FILES = ["city.bin", "bodies.bin", "faces.bin", "sculpt.bin", "landmarks.net", "parts.net", "beard.net", "identity.net"]
const LARGEST_PICTURE = 1600

const canvas = document.querySelector("canvas")
const gl = canvas.getContext("webgl2", { antialias: false, alpha: false, powerPreference: "high-performance" })
if (!gl?.getExtension("EXT_color_buffer_float")) {
  document.querySelector("p").textContent = "This browser cannot draw the yard: it has no WebGL 2 with floating point colours."
  throw Error("no WebGL 2")
}

gl.getExtension("KHR_parallel_shader_compile")

const things = [null]
const keep = (thing) => things.push(thing) - 1
const reader = new TextDecoder()
const writer = new TextEncoder()
const key = (localStorage.someone ??= crypto.randomUUID())
let blood
let yard
let program

const view = (Kind, at, count) => new Kind(blood.memory.buffer, at >>> 0, count)
const text = (at, count) => reader.decode(view(Uint8Array, at, count))

function shader(kind, source) {
  const made = gl.createShader(kind)
  gl.shaderSource(made, source)
  gl.compileShader(made)
  return made
}

function proves({ made, shaders }) {
  if (gl.getProgramParameter(made, gl.LINK_STATUS)) return
  const wrong = shaders.find((one) => !gl.getShaderParameter(one, gl.COMPILE_STATUS))
  if (!wrong) throw Error(gl.getProgramInfoLog(made))
  throw Error(`${gl.getShaderInfoLog(wrong)}\n${gl.getShaderSource(wrong).split("\n").map((row, i) => `${i + 1} ${row}`).join("\n")}`)
}

function attribute(mesh, place, data, size, kind, isShare, use = gl.STATIC_DRAW) {
  gl.bindVertexArray(things[mesh].array)
  things[mesh].buffers[place] ??= gl.createBuffer()
  gl.bindBuffer(gl.ARRAY_BUFFER, things[mesh].buffers[place])
  gl.bufferData(gl.ARRAY_BUFFER, data, use)
  gl.enableVertexAttribArray(place)
  gl.vertexAttribPointer(place, size, kind, isShare, 0, 0)
}

function texture(format, width, height, filter) {
  const made = gl.createTexture()
  gl.bindTexture(gl.TEXTURE_2D, made)
  gl.texStorage2D(gl.TEXTURE_2D, 1, format, width, height)
  for (const [name, value] of [[gl.TEXTURE_MIN_FILTER, filter], [gl.TEXTURE_MAG_FILTER, filter], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, name, value)
  return { made, kind: gl.TEXTURE_2D }
}

function framebuffer(attachments) {
  const frame = gl.createFramebuffer()
  gl.bindFramebuffer(gl.FRAMEBUFFER, frame)
  for (const [point, { made }] of attachments) gl.framebufferTexture2D(gl.FRAMEBUFFER, point, gl.TEXTURE_2D, made, 0)
  return frame
}

function layer(point, format, width, height, samples) {
  const made = gl.createRenderbuffer()
  gl.bindRenderbuffer(gl.RENDERBUFFER, made)
  gl.renderbufferStorageMultisample(gl.RENDERBUFFER, samples, format, width, height)
  gl.framebufferRenderbuffer(gl.FRAMEBUFFER, point, gl.RENDERBUFFER, made)
  return made
}

function pair(own, formats, filter, width, height) {
  const parts = formats.map((format) => texture(format, width, height, filter))
  const print = framebuffer(parts.map((part, i) => [gl.COLOR_ATTACHMENT0 + i, part]))
  gl.drawBuffers([gl.COLOR_ATTACHMENT0, gl.COLOR_ATTACHMENT1])
  const id = keep({ frame: print, ...own, print, parts, width, height })
  parts.forEach(keep)
  return id
}

function turnsBack(id, layer) {
  const { frame, print = frame } = things[id]
  gl.bindFramebuffer(gl.FRAMEBUFFER, print)
  gl.readBuffer(gl.COLOR_ATTACHMENT0 + layer)
}

function placeOf(name) {
  if (!program.places.has(name)) program.places.set(name, gl.getUniformLocation(program.made, name))
  return program.places.get(name)
}

const page = {
  page_program(vertex, vertexLength, fragment, fragmentLength) {
    const made = gl.createProgram()
    const shaders = [shader(gl.VERTEX_SHADER, text(vertex, vertexLength)), shader(gl.FRAGMENT_SHADER, text(fragment, fragmentLength))]
    shaders.forEach((one) => gl.attachShader(made, one))
    PLACES.forEach((name, place) => gl.bindAttribLocation(made, place, name))
    gl.linkProgram(made)
    return keep({ made, shaders, places: new Map() })
  },
  page_uses(id) {
    program = things[id]
    if (!program.isProven) proves(program)
    program.isProven = true
    gl.useProgram(program.made)
  },
  page_numbers(name, nameLength, at, count, size) {
    const place = placeOf(text(name, nameLength))
    const values = view(Float32Array, at, count)
    if (size === 16) gl.uniformMatrix4fv(place, false, values)
    else gl[`uniform${size}fv`](place, values)
  },
  page_whole: (name, nameLength, value) => gl.uniform1i(placeOf(text(name, nameLength)), value),
  page_sees(name, nameLength, id, unit) {
    gl.activeTexture(gl.TEXTURE0 + unit)
    gl.bindTexture(things[id]?.kind ?? gl.TEXTURE_2D, things[id]?.made ?? null)
    gl.uniform1i(placeOf(text(name, nameLength)), unit)
  },
  page_mesh: () => keep({ array: gl.createVertexArray(), buffers: [], corners: gl.createBuffer() }),
  page_bytes: (mesh, place, at, count, size, isShare) => attribute(mesh, place, view(Uint8Array, at, count), size, gl.UNSIGNED_BYTE, isShare === 1),
  page_signs: (mesh, place, at, count, size) => attribute(mesh, place, view(Int8Array, at, count), size, gl.BYTE, true),
  page_shorts: (mesh, place, at, count, size) => attribute(mesh, place, view(Int16Array, at, count), size, gl.SHORT, true),
  page_floats: (mesh, place, at, count, size) => attribute(mesh, place, view(Float32Array, at, count), size, gl.FLOAT, false),
  page_corners(mesh, at, count) {
    gl.bindVertexArray(things[mesh].array)
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, things[mesh].corners)
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, view(Uint32Array, at, count), gl.STATIC_DRAW)
  },
  page_copies(mesh, place, at, count, size) {
    attribute(mesh, place, view(Float32Array, at, count), size, gl.FLOAT, false, gl.STREAM_DRAW)
    gl.vertexAttribDivisor(place, 1)
  },
  page_draws(mesh, start, count, times, blend) {
    gl[blend ? "enable" : "disable"](gl.BLEND)
    gl.blendFunc(gl.SRC_ALPHA, blend === 2 ? gl.ONE : gl.ONE_MINUS_SRC_ALPHA)
    gl.depthMask(!blend)
    gl.bindVertexArray(things[mesh].array)
    gl.drawElementsInstanced(gl.TRIANGLES, count, gl.UNSIGNED_INT, start * 4, times)
  },
  page_coverage(enabled) {
    gl[enabled ? "enable" : "disable"](gl.SAMPLE_ALPHA_TO_COVERAGE)
  },
  page_strips(corners, times) {
    gl.disable(gl.BLEND)
    gl.depthMask(true)
    gl.bindVertexArray(null)
    gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, corners, times)
  },
  page_strips_over(corners, times) {
    gl.enable(gl.BLEND)
    gl.blendFuncSeparate(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ONE, gl.ONE_MINUS_SRC_ALPHA)
    gl.depthMask(false)
    gl.bindVertexArray(null)
    gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, corners, times)
    gl.depthMask(true)
    gl.disable(gl.BLEND)
  },
  page_picture(width, height, layers, at, count) {
    const made = gl.createTexture()
    gl.bindTexture(gl.TEXTURE_2D_ARRAY, made)
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1)
    gl.texImage3D(gl.TEXTURE_2D_ARRAY, 0, gl.R8, width, height, layers, 0, gl.RED, gl.UNSIGNED_BYTE, view(Uint8Array, at, count))
    gl.generateMipmap(gl.TEXTURE_2D_ARRAY)
    gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR)
    return keep({ made, kind: gl.TEXTURE_2D_ARRAY })
  },
  page_table() {
    const made = gl.createTexture()
    gl.bindTexture(gl.TEXTURE_2D, made)
    for (const name of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, name, gl.NEAREST)
    return keep({ made, kind: gl.TEXTURE_2D })
  },
  page_table_rows(id, width, at, count) {
    gl.bindTexture(gl.TEXTURE_2D, things[id].made)
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA32F, width, count / 4 / width, 0, gl.RGBA, gl.FLOAT, view(Float32Array, at, count))
  },
  page_shade(size) {
    const deep = texture(gl.DEPTH_COMPONENT24, size, size, gl.LINEAR)
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE)
    return keep({ ...deep, frame: framebuffer([[gl.DEPTH_ATTACHMENT, deep]]), width: size, height: size, isShade: true })
  },
  page_deep(size) {
    const deep = texture(gl.DEPTH_COMPONENT24, size, size, gl.NEAREST)
    return keep({ ...deep, frame: framebuffer([[gl.DEPTH_ATTACHMENT, deep]]), width: size, height: size, parts: [deep] })
  },
  page_study(width, height, samples) {
    const frame = framebuffer([])
    const layers = [layer(gl.COLOR_ATTACHMENT0, gl.RGBA16F, width, height, samples), layer(gl.COLOR_ATTACHMENT1, gl.RGBA8, width, height, samples), layer(gl.DEPTH_ATTACHMENT, gl.DEPTH_COMPONENT24, width, height, samples)]
    gl.drawBuffers([gl.COLOR_ATTACHMENT0, gl.COLOR_ATTACHMENT1])
    return pair({ frame, layers }, [gl.RGBA16F, gl.RGBA8], gl.LINEAR, width, height)
  },
  page_loom: (width, height) => pair({}, [gl.RGBA32F, gl.RGBA32F], gl.NEAREST, width, height),
  page_film(width, height) {
    const color = texture(gl.RGBA16F, width, height, gl.LINEAR)
    const deep = texture(gl.DEPTH_COMPONENT24, width, height, gl.NEAREST)
    const id = keep({ frame: framebuffer([[gl.COLOR_ATTACHMENT0, color], [gl.DEPTH_ATTACHMENT, deep]]), width, height, parts: [color, deep] })
    keep(color)
    keep(deep)
    return id
  },
  page_sheet(width, height) {
    const color = texture(gl.RGBA16F, width, height, gl.LINEAR)
    return keep({ ...color, frame: framebuffer([[gl.COLOR_ATTACHMENT0, color]]), width, height, parts: [color] })
  },
  page_panorama(width, height) {
    const color = texture(gl.RGBA8, width, height, gl.LINEAR)
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT)
    return keep({ ...color, frame: framebuffer([[gl.COLOR_ATTACHMENT0, color]]), width, height, parts: [color] })
  },
  page_album(size, pages, isBlock, repeats) {
    const made = gl.createTexture()
    const kind = isBlock ? gl.TEXTURE_3D : gl.TEXTURE_2D_ARRAY
    const wrap = repeats ? gl.REPEAT : gl.CLAMP_TO_EDGE
    gl.bindTexture(kind, made)
    gl.texStorage3D(kind, isBlock ? 1 : Math.log2(size) + 1, gl.RGBA8, size, size, pages)
    for (const [name, value] of [[gl.TEXTURE_MIN_FILTER, isBlock ? gl.LINEAR : gl.LINEAR_MIPMAP_LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, wrap], [gl.TEXTURE_WRAP_T, wrap], [gl.TEXTURE_WRAP_R, wrap]]) gl.texParameteri(kind, name, value)
    return keep({ made, kind, frame: gl.createFramebuffer(), size })
  },
  page_turns_to(id, leaf) {
    const { made, frame, size } = things[id]
    gl.bindFramebuffer(gl.FRAMEBUFFER, frame)
    gl.framebufferTextureLayer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, made, 0, leaf)
    gl.disable(gl.SCISSOR_TEST)
    gl.disable(gl.DEPTH_TEST)
    gl.viewport(0, 0, size, size)
  },
  page_pours(id, leaf, at, count) {
    const { made, kind, size } = things[id]
    gl.bindTexture(kind, made)
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1)
    gl.texSubImage3D(kind, 0, 0, 0, leaf, size, size, 1, gl.RGBA, gl.UNSIGNED_BYTE, view(Uint8Array, at, count))
  },
  page_shrinks(id) {
    const { made, kind } = things[id]
    gl.bindTexture(kind, made)
    gl.generateMipmap(kind)
  },
  page_patches(id, x, y, width, height) {
    const target = things[id]
    gl.bindFramebuffer(gl.FRAMEBUFFER, target.frame)
    gl.disable(gl.DEPTH_TEST)
    gl.viewport(0, 0, target.width, target.height)
    gl.enable(gl.SCISSOR_TEST)
    gl.scissor(x, y, width, height)
  },
  page_tiles(id, x, y, width, height) {
    gl.bindFramebuffer(gl.FRAMEBUFFER, things[id].frame)
    gl.enable(gl.DEPTH_TEST)
    gl.depthMask(true)
    gl.enable(gl.SCISSOR_TEST)
    gl.scissor(x, y, width, height)
    gl.viewport(x, y, width, height)
  },
  page_develops(id) {
    const { frame, print, width, height } = things[id]
    gl.disable(gl.SCISSOR_TEST)
    gl.bindFramebuffer(gl.READ_FRAMEBUFFER, frame)
    gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, print)
    for (const points of [[gl.COLOR_ATTACHMENT0], [gl.NONE, gl.COLOR_ATTACHMENT1]]) {
      gl.readBuffer(points.at(-1))
      gl.drawBuffers(points)
      gl.blitFramebuffer(0, 0, width, height, 0, 0, width, height, gl.COLOR_BUFFER_BIT, gl.NEAREST)
    }
  },
  page_reads(id, layer, width, height, at, count) {
    turnsBack(id, layer)
    gl.readPixels(0, 0, width, height, gl.RGBA, gl.UNSIGNED_BYTE, view(Uint8Array, at, count))
  },
  page_measures(id, layer, width, height, at, count) {
    turnsBack(id, layer)
    gl.readPixels(0, 0, width, height, gl.RGBA, gl.FLOAT, view(Float32Array, at, count))
  },
  page_burns(id) {
    const { frame, print, layers = [], parts } = things[id]
    for (const made of [frame, print]) gl.deleteFramebuffer(made)
    for (const made of layers) gl.deleteRenderbuffer(made)
    for (const { made } of parts) gl.deleteTexture(made)
  },
  page_opens(id, red, green, blue) {
    const target = things[id] ?? { frame: null, width: canvas.width, height: canvas.height, isShade: false }
    gl.bindFramebuffer(gl.FRAMEBUFFER, target.frame)
    gl.disable(gl.SCISSOR_TEST)
    gl.viewport(0, 0, target.width, target.height)
    gl.clearColor(red, green, blue, 1)
    gl.depthMask(true)
    gl.depthFunc(gl.LEQUAL)
    gl.enable(gl.DEPTH_TEST)
    gl[target.isShade ? "enable" : "disable"](gl.POLYGON_OFFSET_FILL)
    gl.polygonOffset(2, 4)
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT)
  },
  page_frames(x, y, width, height) {
    gl.enable(gl.SCISSOR_TEST)
    gl.scissor(x, y, width, height)
    gl.viewport(x, y, width, height)
    gl.depthMask(true)
    gl.clear(gl.DEPTH_BUFFER_BIT)
  },
  page_enters(at, count) {
    localStorage.name = text(at, count)
    const heard = new EventSource(`hear?key=${key}&name=${encodeURIComponent(localStorage.name)}`)
    for (const event of ["past", "line", "clock"]) heard.addEventListener(event, ({ data }) => tell(event, 0, 0, 0, data))
    heard.onerror = () => tell("lost")
  },
  page_keeps: (at, count) => void (localStorage.settings = text(at, count)),
  page_says: (at, count) => void fetch(`say?key=${key}`, { method: "POST", body: text(at, count) }),
  page_holds(hand) {
    if (hand === 2) return void canvas.requestPointerLock()
    if (document.pointerLockElement) document.exitPointerLock()
    canvas.style.cursor = hand === 1 ? "pointer" : ""
  },
  page_asks_picture() {
    const chooser = Object.assign(document.createElement("input"), { type: "file", accept: "image/*" })
    chooser.addEventListener("change", () => showPicture(chooser.files[0]))
    chooser.click()
  },
}

function handOver(bytes, use) {
  const room = Math.max(bytes.length, 1)
  const at = blood.blood_alloc(room, 16) >>> 0
  view(Uint8Array, at, bytes.length).set(bytes)
  const result = use(at, bytes.length)
  blood.blood_free(at, room)
  return result
}

function tell(event, a = 0, b = 0, c = 0, words = "") {
  handOver(writer.encode(words), (at, count) => blood.happens(yard, EVENTS.indexOf(event), a, b, c, at, count))
}

async function showPicture(file) {
  const picture = await createImageBitmap(file)
  const share = Math.min(1, LARGEST_PICTURE / Math.max(picture.width, picture.height))
  const [width, height] = [Math.round(picture.width * share), Math.round(picture.height * share)]
  const paper = new OffscreenCanvas(width, height).getContext("2d")
  paper.drawImage(picture, 0, 0, width, height)
  handOver(paper.getImageData(0, 0, width, height).data, (at, count) => blood.shows(yard, width, height, at, count))
}

async function bringFiles() {
  for (const file of coming) {
    const [name, bytes] = await file
    handOver(writer.encode(name), (nameAt, nameCount) => handOver(bytes, (at, count) => blood.brings(yard, nameAt, nameCount, at, count)))
  }
}

function fit() {
  const sharpness = Math.min(devicePixelRatio, 2)
  canvas.width = innerWidth * sharpness
  canvas.height = innerHeight * sharpness
  tell("size", innerWidth, innerHeight, sharpness)
}

function frame(now) {
  tell("frame", now)
  requestAnimationFrame(frame)
}

function watchHands() {
  addEventListener("resize", fit)
  document.addEventListener("pointerlockchange", () => tell("hold", document.pointerLockElement ? 1 : 0))
  canvas.addEventListener("pointermove", ({ clientX, clientY, movementX, movementY }) => document.pointerLockElement ? tell("look", movementX, movementY) : tell("move", clientX, clientY))
  canvas.addEventListener("pointerdown", (event) => {
    if (!document.pointerLockElement) {
      canvas.setPointerCapture(event.pointerId)
      tell("move", event.clientX, event.clientY)
    }
    tell("down", event.button)
  })
  canvas.addEventListener("pointerup", ({ button }) => tell("up", button))
  for (const event of ["contextmenu", "mousedown"]) canvas.addEventListener(event, (press) => press.preventDefault())
  canvas.addEventListener("wheel", (event) => {
    event.preventDefault()
    tell("wheel", event.deltaY)
  }, { passive: false })
  canvas.addEventListener("dragover", (event) => event.preventDefault())
  canvas.addEventListener("drop", (event) => {
    event.preventDefault()
    const file = event.dataTransfer.files[0]
    if (file) showPicture(file)
  })
  addEventListener("keydown", (event) => {
    if (!event.repeat || event.code === "Backspace") tell("key", 0, 0, 0, event.code)
    if (event.key.length < 3 && !event.ctrlKey && !event.metaKey) tell("type", 0, 0, 0, event.key)
  })
  addEventListener("keyup", ({ code }) => tell("unkey", 0, 0, 0, code))
}

const bytesOf = async (name, tries = 4) => {
  try {
    return await (await fetch(name)).arrayBuffer()
  } catch (lost) {
    if (tries === 1) throw lost
    return bytesOf(name, tries - 1)
  }
}
const coming = FILES.map(async (name) => [name, new Uint8Array(await bytesOf(name))])
const [{ instance }, letters] = await Promise.all([
  WebAssembly.instantiateStreaming(fetch("game.wasm"), { env: page }),
  bytesOf("letters.ttf"),
])
blood = instance.exports
blood.__wasm_call_ctors?.()
const name = writer.encode(localStorage.name ?? "")
yard = handOver(new Uint8Array(letters), (at, count) => handOver(name, (nameAt, nameCount) => blood.opens(at, count, nameAt, nameCount)))
fit()
if (localStorage.settings) tell("kept", 0, 0, 0, localStorage.settings)
watchHands()
requestAnimationFrame(frame)
await bringFiles()
