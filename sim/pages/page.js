const EVENTS = { frame: 0, size: 1, move: 2, down: 3, up: 4, wheel: 5, key: 6, unkey: 7, past: 8, line: 9, clock: 10, press: 11, lost: 12, look: 13, hold: 14 }
const PLACES = ["position", "normal", "tone", "skin", "cloth", "bed"]

const canvas = document.querySelector("canvas")
const gl = canvas.getContext("webgl2", { antialias: true, powerPreference: "high-performance" })
if (!gl) document.querySelector("#hail").textContent = "This browser cannot draw the yard: it has no WebGL 2."

const things = [null]
const keep = (thing) => things.push(thing) - 1
const reader = new TextDecoder()
const writer = new TextEncoder()
const spots = new Map()
let blood
let yard
let program

const view = (Kind, at, count) => new Kind(blood.memory.buffer, at >>> 0, count)
const text = (at, count) => reader.decode(view(Uint8Array, at, count))

function shader(kind, source) {
  const made = gl.createShader(kind)
  gl.shaderSource(made, source)
  gl.compileShader(made)
  if (!gl.getShaderParameter(made, gl.COMPILE_STATUS)) throw Error(`${gl.getShaderInfoLog(made)}\n${source.split("\n").map((row, i) => `${i + 1} ${row}`).join("\n")}`)
  return made
}

function attribute(mesh, place, data, size, kind, isShare) {
  gl.bindVertexArray(things[mesh].array)
  things[mesh].buffers[place] ??= gl.createBuffer()
  gl.bindBuffer(gl.ARRAY_BUFFER, things[mesh].buffers[place])
  gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW)
  gl.enableVertexAttribArray(place)
  gl.vertexAttribPointer(place, size, kind, isShare, 0, 0)
}

function slot(name) {
  if (!spots.get(name)?.isConnected) spots.set(name, document.getElementById(name))
  return spots.get(name)
}

const page = {
  page_program(vertex, vertexLength, fragment, fragmentLength) {
    const made = gl.createProgram()
    gl.attachShader(made, shader(gl.VERTEX_SHADER, text(vertex, vertexLength)))
    gl.attachShader(made, shader(gl.FRAGMENT_SHADER, text(fragment, fragmentLength)))
    PLACES.forEach((name, place) => gl.bindAttribLocation(made, place, name))
    gl.linkProgram(made)
    if (!gl.getProgramParameter(made, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(made))
    return keep({ made, places: new Map() })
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
    const made = gl.createTexture()
    gl.bindTexture(gl.TEXTURE_2D, made)
    gl.texStorage2D(gl.TEXTURE_2D, 1, gl.DEPTH_COMPONENT24, size, size)
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE)
    for (const [name, value] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, name, value)
    const frame = gl.createFramebuffer()
    gl.bindFramebuffer(gl.FRAMEBUFFER, frame)
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, made, 0)
    return keep({ made, kind: gl.TEXTURE_2D, frame, size })
  },
  page_stage(shade, red, green, blue) {
    const target = things[shade]
    gl.bindFramebuffer(gl.FRAMEBUFFER, target?.frame ?? null)
    gl.viewport(0, 0, target?.size ?? canvas.width, target?.size ?? canvas.height)
    gl.clearColor(red, green, blue, 1)
    gl.depthMask(true)
    gl.enable(gl.DEPTH_TEST)
    gl[target ? "enable" : "disable"](gl.POLYGON_OFFSET_FILL)
    gl.polygonOffset(2, 4)
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT)
  },
  page_uses(id) {
    program = things[id]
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
    gl.bindTexture(things[id].kind, things[id].made)
    gl.uniform1i(placeOf(text(name, nameLength)), unit)
  },
  page_draws(mesh, start, count, isClear) {
    gl[isClear ? "enable" : "disable"](gl.BLEND)
    gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA)
    gl.depthMask(!isClear)
    gl.bindVertexArray(things[mesh].array)
    gl.drawElements(gl.TRIANGLES, count, gl.UNSIGNED_INT, start * 4)
  },
  page_shows: (name, nameLength, at, count) => void (slot(text(name, nameLength)).innerHTML = text(at, count)),
  page_places(name, nameLength, x, y, isSeen) {
    const { style } = slot(text(name, nameLength))
    style.display = isSeen ? "" : "none"
    style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px)`
  },
  page_says: (at, count) => void fetch(`say?key=${key}`, { method: "POST", body: text(at, count) }),
  page_holds_mouse: (isHeld) => void (isHeld ? canvas.requestPointerLock() : document.exitPointerLock()),
}

function placeOf(name) {
  if (!program.places.has(name)) program.places.set(name, gl.getUniformLocation(program.made, name))
  return program.places.get(name)
}

function tell(event, a = 0, b = 0, words = "") {
  const bytes = writer.encode(words)
  const at = blood.blood_alloc(Math.max(bytes.length, 1), 16) >>> 0
  view(Uint8Array, at, bytes.length).set(bytes)
  blood.happens(yard, EVENTS[event], a, b, at, bytes.length)
  blood.blood_free(at, Math.max(bytes.length, 1))
}

const key = (localStorage.someone ??= crypto.randomUUID())

function fit() {
  const sharpness = Math.min(devicePixelRatio, 2)
  canvas.width = innerWidth * sharpness
  canvas.height = innerHeight * sharpness
  tell("size", innerWidth, innerHeight)
}

function frame(now) {
  tell("frame", now)
  requestAnimationFrame(frame)
}

function listen(name) {
  const heard = new EventSource(`hear?key=${key}&name=${encodeURIComponent(name)}`)
  for (const event of ["past", "line", "clock"]) heard.addEventListener(event, ({ data }) => tell(event, 0, 0, data))
  heard.onerror = () => tell("lost")
}

function watchHands() {
  const isTyping = ({ target }) => target.matches("input")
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
  canvas.addEventListener("contextmenu", (event) => event.preventDefault())
  canvas.addEventListener("wheel", (event) => {
    event.preventDefault()
    tell("wheel", event.deltaY)
  }, { passive: false })
  addEventListener("keydown", (event) => !event.repeat && !isTyping(event) && tell("key", 0, 0, event.code))
  addEventListener("keyup", (event) => tell("unkey", 0, 0, event.code))
  addEventListener("click", ({ target }) => target.closest("[data-do]") && tell("press", 0, 0, target.closest("[data-do]").dataset.do))
}

const { instance } = await WebAssembly.instantiateStreaming(fetch("game.wasm"), { env: page })
blood = instance.exports
blood.__wasm_call_ctors?.()
yard = blood.opens()
fit()
watchHands()
requestAnimationFrame(frame)

const welcome = document.querySelector("form")
const enter = (name) => {
  welcome.remove()
  listen(name)
}
if (localStorage.name) enter(localStorage.name)
else {
  welcome.hidden = false
  welcome.addEventListener("submit", (event) => {
    event.preventDefault()
    localStorage.name = new FormData(welcome).get("name")
    enter(localStorage.name)
  })
}
