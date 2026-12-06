// Lighting rigs and flickering fire lights shared by environments.
import * as THREE from 'three';

export const QUALITY = {
  low:    { pixelRatio: 0.75, shadows: false, shadowSize: 512,  shadowRadius: 1, bloom: false, particles: 0.35, pointLights: 2, antialias: false, label: 'Low' },
  medium: { pixelRatio: 1.0,  shadows: true,  shadowSize: 1024, shadowRadius: 1.5, bloom: true,  particles: 0.6,  pointLights: 4, antialias: true,  label: 'Medium' },
  high:   { pixelRatio: 1.5,  shadows: true,  shadowSize: 2048, shadowRadius: 2.5, bloom: true,  particles: 1.0,  pointLights: 6, antialias: true,  label: 'High' },
  ultra:  { pixelRatio: 2.0,  shadows: true,  shadowSize: 4096, shadowRadius: 3, bloom: true,  particles: 1.0,  pointLights: 8, antialias: true,  label: 'Ultra' },
};

/** Key directional light with a configurable shadow frustum. */
export function createSun({ color = '#ffd9a0', intensity = 2.2, position = [20, 30, 10], target = [0, 0, 0], area = 30 } = {}) {
  const sun = new THREE.DirectionalLight(color, intensity);
  sun.position.set(...position);
  sun.target.position.set(...target);
  sun.castShadow = true;
  const cam = sun.shadow.camera;
  cam.left = -area; cam.right = area; cam.top = area; cam.bottom = -area; cam.near = 1; cam.far = 200;
  sun.shadow.bias = -0.0004;
  sun.shadow.normalBias = 0.03;
  sun.userData.isShadowCaster = true;
  return sun;
}

/** Point light that flickers like a flame. Registered via userData.update. */
export function createFireLight({ color = '#ff9a40', intensity = 12, distance = 14, position = [0, 2, 0], seed = 0 } = {}) {
  const l = new THREE.PointLight(color, intensity, distance, 1.8);
  l.position.set(...position);
  l.userData.base = intensity;
  l.userData.update = (t) => {
    const f = 0.82 + Math.sin(t * 11 + seed) * 0.06 + Math.sin(t * 23.7 + seed * 3) * 0.05 + Math.sin(t * 5.3 + seed) * 0.07;
    l.intensity = l.userData.base * f;
  };
  return l;
}

/** Enable/disable shadows + point lights per quality without rebuilding scenes. */
export function applyLightQuality(scene, q) {
  let pointIndex = 0;
  scene.traverse((o) => {
    if ((o.isDirectionalLight || o.isSpotLight) && o.userData.isShadowCaster) {
      o.castShadow = q.shadows;
      o.shadow.radius = q.shadowRadius ?? 2;   // PCF Vogel-disk softness
      if (o.shadow.mapSize.x !== q.shadowSize) {
        o.shadow.mapSize.set(q.shadowSize, q.shadowSize);
        o.shadow.map?.dispose(); o.shadow.map = null;
      }
    }
    if (o.isPointLight && o.userData.optional) {
      o.visible = pointIndex++ < q.pointLights;
    }
  });
}
