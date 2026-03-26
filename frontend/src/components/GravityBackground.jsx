import React, { Suspense, useMemo } from "react";
import { Canvas } from "@react-three/fiber";
import { Float } from "@react-three/drei";
import * as THREE from "three";

function Orb({ position, color, scale = 1, speed = 1 }) {
  const material = useMemo(() => {
    return new THREE.MeshPhysicalMaterial({
      color,
      roughness: 0.25,
      metalness: 0.7,
      clearcoat: 0.8,
      clearcoatRoughness: 0.2,
      transmission: 0.08,
      thickness: 0.4,
      ior: 1.2
    });
  }, [color]);

  return (
    <Float speed={speed} rotationIntensity={0.9} floatIntensity={0.8}>
      <mesh position={position} material={material} scale={scale}>
        <icosahedronGeometry args={[1, 3]} />
      </mesh>
    </Float>
  );
}

function Scene() {
  return (
    <>
      <fog attach="fog" args={["#050712", 8, 22]} />
      <ambientLight intensity={0.35} />
      <directionalLight position={[5, 6, 4]} intensity={0.9} color="#c7d2fe" />
      <pointLight position={[-6, 1, -2]} intensity={1.1} color="#a78bfa" />
      <pointLight position={[2, -4, -6]} intensity={0.7} color="#38bdf8" />

      <Orb position={[-2.6, 0.7, -6]} color="#6366f1" scale={1.1} speed={1.2} />
      <Orb position={[2.4, -0.6, -7.8]} color="#a855f7" scale={1.45} speed={0.9} />
      <Orb position={[0.2, 1.6, -9.5]} color="#38bdf8" scale={2.2} speed={0.55} />
      <Orb position={[4.6, 1.2, -12.0]} color="#22c55e" scale={2.8} speed={0.35} />
      <Orb position={[-5.2, -1.7, -10.5]} color="#f472b6" scale={2.4} speed={0.45} />
    </>
  );
}

export default function GravityBackground() {
  return (
    <div className="pointer-events-none absolute inset-0 -z-10 overflow-hidden">
      <Canvas
        dpr={[1, 1.5]}
        camera={{ position: [0, 0, 6], fov: 55, near: 0.1, far: 60 }}
        gl={{ antialias: true, alpha: true, powerPreference: "high-performance" }}
      >
        <Suspense fallback={null}>
          <Scene />
        </Suspense>
      </Canvas>
      <div className="absolute inset-0 bg-gradient-to-b from-slate-950/20 via-slate-950/70 to-slate-950" />
    </div>
  );
}
