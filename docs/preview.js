(() => {
  "use strict";

  const canvas = document.getElementById("space-canvas");
  const select = document.getElementById("object-select");
  const resetButton = document.getElementById("reset-view");
  const errorMessage = document.getElementById("webgl-error");
  const gl = canvas.getContext("webgl", {
    alpha: false,
    antialias: true,
    depth: true,
    premultipliedAlpha: false,
  });

  if (!gl) {
    errorMessage.hidden = false;
    return;
  }

  const bodies = {
    sun: { name: "Sun", texture: "2k_sun.jpg", scale: 1.16, distance: 4.15, emissive: 1.0 },
    mercury: { name: "Mercury", texture: "2k_mercury.jpg", scale: 0.88, distance: 4.0, emissive: 0.10 },
    venus: { name: "Venus", texture: "2k_venus_surface.jpg", scale: 1.0, distance: 4.05, emissive: 0.12 },
    earth: { name: "Earth", texture: "2k_earth_daymap.jpg", scale: 1.0, distance: 4.05, emissive: 0.10 },
    mars: { name: "Mars", texture: "2k_mars.jpg", scale: 0.94, distance: 4.0, emissive: 0.10 },
    jupiter: { name: "Jupiter", texture: "2k_jupiter.jpg", scale: 1.18, distance: 4.2, emissive: 0.12 },
    saturn: { name: "Saturn", texture: "2k_saturn.jpg", scale: 0.92, distance: 5.0, emissive: 0.12, ring: true },
    uranus: { name: "Uranus", texture: "2k_uranus.jpg", scale: 1.02, distance: 4.1, emissive: 0.14 },
    neptune: { name: "Neptune", texture: "2k_neptune.jpg", scale: 1.02, distance: 4.1, emissive: 0.13 },
  };

  const sphereVertexSource = `
    attribute vec3 aPosition;
    attribute vec2 aUv;
    uniform mat4 uMvp;
    uniform mat4 uModel;
    varying vec2 vUv;
    varying vec3 vNormal;
    void main() {
      gl_Position = uMvp * vec4(aPosition, 1.0);
      vUv = aUv;
      vNormal = normalize((uModel * vec4(aPosition, 0.0)).xyz);
    }
  `;

  const sphereFragmentSource = `
    precision highp float;
    uniform sampler2D uTexture;
    uniform float uEmissive;
    varying vec2 vUv;
    varying vec3 vNormal;
    void main() {
      vec3 surface = texture2D(uTexture, vec2(vUv.x, 1.0 - vUv.y)).rgb;
      vec3 normal = normalize(vNormal);
      vec3 lightDirection = normalize(vec3(-0.55, 0.42, 1.0));
      float diffuse = max(dot(normal, lightDirection), 0.0);
      float lighting = mix(0.20 + 0.80 * diffuse, 1.0, uEmissive);
      gl_FragColor = vec4(surface * lighting, 1.0);
    }
  `;

  const ringVertexSource = `
    attribute vec3 aPosition;
    attribute vec2 aUv;
    uniform mat4 uMvp;
    varying vec2 vUv;
    void main() {
      gl_Position = uMvp * vec4(aPosition, 1.0);
      vUv = aUv;
    }
  `;

  const ringFragmentSource = `
    precision mediump float;
    uniform sampler2D uTexture;
    varying vec2 vUv;
    void main() {
      vec4 ring = texture2D(uTexture, vUv);
      float alpha = max(ring.a, dot(ring.rgb, vec3(0.333))) * 0.92;
      if (alpha < 0.025) discard;
      gl_FragColor = vec4(ring.rgb * 0.92, alpha);
    }
  `;

  function compileShader(type, source) {
    const shader = gl.createShader(type);
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
      throw new Error(gl.getShaderInfoLog(shader) || "Shader compilation failed");
    }
    return shader;
  }

  function createProgram(vertexSource, fragmentSource) {
    const program = gl.createProgram();
    gl.attachShader(program, compileShader(gl.VERTEX_SHADER, vertexSource));
    gl.attachShader(program, compileShader(gl.FRAGMENT_SHADER, fragmentSource));
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
      throw new Error(gl.getProgramInfoLog(program) || "Program linking failed");
    }
    return program;
  }

  function multiply(a, b) {
    const out = new Float32Array(16);
    for (let column = 0; column < 4; column += 1) {
      for (let row = 0; row < 4; row += 1) {
        for (let index = 0; index < 4; index += 1) {
          out[column * 4 + row] += a[index * 4 + row] * b[column * 4 + index];
        }
      }
    }
    return out;
  }

  function perspective(fieldOfView, aspect, near, far) {
    const f = 1 / Math.tan(fieldOfView / 2);
    const range = 1 / (near - far);
    return new Float32Array([
      f / aspect, 0, 0, 0,
      0, f, 0, 0,
      0, 0, (near + far) * range, -1,
      0, 0, 2 * near * far * range, 0,
    ]);
  }

  function translation(z) {
    return new Float32Array([
      1, 0, 0, 0,
      0, 1, 0, 0,
      0, 0, 1, 0,
      0, 0, z, 1,
    ]);
  }

  function rotationX(angle) {
    const c = Math.cos(angle);
    const s = Math.sin(angle);
    return new Float32Array([
      1, 0, 0, 0,
      0, c, s, 0,
      0, -s, c, 0,
      0, 0, 0, 1,
    ]);
  }

  function rotationY(angle) {
    const c = Math.cos(angle);
    const s = Math.sin(angle);
    return new Float32Array([
      c, 0, -s, 0,
      0, 1, 0, 0,
      s, 0, c, 0,
      0, 0, 0, 1,
    ]);
  }

  function scale(value) {
    return new Float32Array([
      value, 0, 0, 0,
      0, value, 0, 0,
      0, 0, value, 0,
      0, 0, 0, 1,
    ]);
  }

  function createSphere(latitudeBands = 52, longitudeBands = 84) {
    const positions = [];
    const uvs = [];
    const indices = [];
    for (let latitude = 0; latitude <= latitudeBands; latitude += 1) {
      const theta = latitude * Math.PI / latitudeBands;
      const sinTheta = Math.sin(theta);
      const cosTheta = Math.cos(theta);
      for (let longitude = 0; longitude <= longitudeBands; longitude += 1) {
        const phi = longitude * Math.PI * 2 / longitudeBands;
        positions.push(Math.cos(phi) * sinTheta, cosTheta, Math.sin(phi) * sinTheta);
        uvs.push(1 - longitude / longitudeBands, latitude / latitudeBands);
      }
    }
    for (let latitude = 0; latitude < latitudeBands; latitude += 1) {
      for (let longitude = 0; longitude < longitudeBands; longitude += 1) {
        const first = latitude * (longitudeBands + 1) + longitude;
        const second = first + longitudeBands + 1;
        indices.push(first, second, first + 1, second, second + 1, first + 1);
      }
    }
    return {
      positions: new Float32Array(positions),
      uvs: new Float32Array(uvs),
      indices: new Uint16Array(indices),
    };
  }

  function createRing(segments = 160, innerRadius = 1.22, outerRadius = 2.18) {
    const positions = [];
    const uvs = [];
    const indices = [];
    for (let index = 0; index <= segments; index += 1) {
      const angle = index / segments * Math.PI * 2;
      const x = Math.cos(angle);
      const z = Math.sin(angle);
      positions.push(x * innerRadius, 0, z * innerRadius, x * outerRadius, 0, z * outerRadius);
      uvs.push(0, 0.5, 1, 0.5);
      if (index < segments) {
        const base = index * 2;
        indices.push(base, base + 1, base + 2, base + 1, base + 3, base + 2);
      }
    }
    return {
      positions: new Float32Array(positions),
      uvs: new Float32Array(uvs),
      indices: new Uint16Array(indices),
    };
  }

  function makeBuffer(data, target = gl.ARRAY_BUFFER) {
    const buffer = gl.createBuffer();
    gl.bindBuffer(target, buffer);
    gl.bufferData(target, data, gl.STATIC_DRAW);
    return buffer;
  }

  function isPowerOfTwo(value) {
    return (value & (value - 1)) === 0;
  }

  function loadTexture(fileName, fallback) {
    const texture = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, texture);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, fallback);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    const image = new Image();
    image.addEventListener("load", () => {
      gl.bindTexture(gl.TEXTURE_2D, texture);
      gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, image);
      if (isPowerOfTwo(image.width) && isPowerOfTwo(image.height)) {
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
        gl.generateMipmap(gl.TEXTURE_2D);
      }
    });
    image.src = `assets/${fileName}`;
    return texture;
  }

  const sphereProgram = createProgram(sphereVertexSource, sphereFragmentSource);
  const ringProgram = createProgram(ringVertexSource, ringFragmentSource);
  const sphere = createSphere();
  const ring = createRing();
  const spherePositionBuffer = makeBuffer(sphere.positions);
  const sphereUvBuffer = makeBuffer(sphere.uvs);
  const sphereIndexBuffer = makeBuffer(sphere.indices, gl.ELEMENT_ARRAY_BUFFER);
  const ringPositionBuffer = makeBuffer(ring.positions);
  const ringUvBuffer = makeBuffer(ring.uvs);
  const ringIndexBuffer = makeBuffer(ring.indices, gl.ELEMENT_ARRAY_BUFFER);
  const fallback = new Uint8Array([150, 150, 150, 255]);
  const textures = Object.fromEntries(
    Object.entries(bodies).map(([key, body]) => [key, loadTexture(body.texture, fallback)]),
  );
  textures.saturnRing = loadTexture("2k_saturn_ring_alpha.png", new Uint8Array([185, 171, 138, 170]));

  const state = {
    body: "sun",
    yaw: -0.38,
    pitch: -0.12,
    distance: bodies.sun.distance,
    dragging: false,
    pointerX: 0,
    pointerY: 0,
  };
  const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function setAttribute(program, name, size, buffer) {
    const location = gl.getAttribLocation(program, name);
    gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
    gl.enableVertexAttribArray(location);
    gl.vertexAttribPointer(location, size, gl.FLOAT, false, 0, 0);
  }

  function sceneMatrices() {
    const body = bodies[state.body];
    const projection = perspective(Math.PI / 3.15, Math.max(0.1, canvas.width / canvas.height), 0.1, 100);
    const rotation = multiply(rotationX(state.pitch), rotationY(state.yaw));
    const model = multiply(rotation, scale(body.scale));
    const modelView = multiply(translation(-state.distance), model);
    return { model, mvp: multiply(projection, modelView) };
  }

  function drawSphere(matrices) {
    const body = bodies[state.body];
    gl.disable(gl.BLEND);
    gl.enable(gl.DEPTH_TEST);
    gl.depthMask(true);
    gl.useProgram(sphereProgram);
    setAttribute(sphereProgram, "aPosition", 3, spherePositionBuffer);
    setAttribute(sphereProgram, "aUv", 2, sphereUvBuffer);
    gl.uniformMatrix4fv(gl.getUniformLocation(sphereProgram, "uMvp"), false, matrices.mvp);
    gl.uniformMatrix4fv(gl.getUniformLocation(sphereProgram, "uModel"), false, matrices.model);
    gl.uniform1f(gl.getUniformLocation(sphereProgram, "uEmissive"), body.emissive);
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, textures[state.body]);
    gl.uniform1i(gl.getUniformLocation(sphereProgram, "uTexture"), 0);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, sphereIndexBuffer);
    gl.drawElements(gl.TRIANGLES, sphere.indices.length, gl.UNSIGNED_SHORT, 0);
  }

  function drawRing(matrices) {
    gl.enable(gl.DEPTH_TEST);
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
    gl.depthMask(false);
    gl.useProgram(ringProgram);
    setAttribute(ringProgram, "aPosition", 3, ringPositionBuffer);
    setAttribute(ringProgram, "aUv", 2, ringUvBuffer);
    gl.uniformMatrix4fv(gl.getUniformLocation(ringProgram, "uMvp"), false, matrices.mvp);
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, textures.saturnRing);
    gl.uniform1i(gl.getUniformLocation(ringProgram, "uTexture"), 0);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ringIndexBuffer);
    gl.drawElements(gl.TRIANGLES, ring.indices.length, gl.UNSIGNED_SHORT, 0);
    gl.depthMask(true);
  }

  function resize() {
    const ratio = Math.min(window.devicePixelRatio || 1, 2);
    const width = Math.max(1, Math.floor(canvas.clientWidth * ratio));
    const height = Math.max(1, Math.floor(canvas.clientHeight * ratio));
    if (canvas.width !== width || canvas.height !== height) {
      canvas.width = width;
      canvas.height = height;
    }
    gl.viewport(0, 0, canvas.width, canvas.height);
  }

  function resetView() {
    state.yaw = -0.38;
    state.pitch = state.body === "saturn" ? -0.38 : -0.12;
    state.distance = bodies[state.body].distance;
  }

  function selectBody(key) {
    if (!bodies[key]) return;
    state.body = key;
    canvas.setAttribute("aria-label", `Interactive 3D preview of ${bodies[key].name}`);
    resetView();
  }

  function render() {
    resize();
    if (!state.dragging && !prefersReducedMotion) state.yaw += 0.0022;
    gl.clearColor(0.969, 0.969, 0.969, 1.0);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    const matrices = sceneMatrices();
    drawSphere(matrices);
    if (bodies[state.body].ring) drawRing(matrices);
    window.requestAnimationFrame(render);
  }

  canvas.addEventListener("pointerdown", (event) => {
    state.dragging = true;
    state.pointerX = event.clientX;
    state.pointerY = event.clientY;
    canvas.setPointerCapture(event.pointerId);
  });

  canvas.addEventListener("pointermove", (event) => {
    if (!state.dragging) return;
    state.yaw += (event.clientX - state.pointerX) * 0.008;
    state.pitch = Math.max(-1.35, Math.min(1.35, state.pitch + (event.clientY - state.pointerY) * 0.007));
    state.pointerX = event.clientX;
    state.pointerY = event.clientY;
  });

  function releasePointer(event) {
    state.dragging = false;
    if (canvas.hasPointerCapture(event.pointerId)) canvas.releasePointerCapture(event.pointerId);
  }

  canvas.addEventListener("pointerup", releasePointer);
  canvas.addEventListener("pointercancel", releasePointer);
  canvas.addEventListener("wheel", (event) => {
    event.preventDefault();
    state.distance = Math.max(2.6, Math.min(7.0, state.distance + event.deltaY * 0.004));
  }, { passive: false });
  canvas.addEventListener("keydown", (event) => {
    if (!["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown", "+", "-"].includes(event.key)) return;
    event.preventDefault();
    if (event.key === "ArrowLeft") state.yaw -= 0.12;
    if (event.key === "ArrowRight") state.yaw += 0.12;
    if (event.key === "ArrowUp") state.pitch -= 0.10;
    if (event.key === "ArrowDown") state.pitch += 0.10;
    if (event.key === "+") state.distance = Math.max(2.6, state.distance - 0.25);
    if (event.key === "-") state.distance = Math.min(7.0, state.distance + 0.25);
  });
  select.addEventListener("change", () => selectBody(select.value));
  resetButton.addEventListener("click", resetView);
  window.addEventListener("resize", resize);

  selectBody("sun");
  render();
})();
