import React, { Component, ReactNode, useEffect, useMemo, useRef } from 'react';
import { Canvas, useFrame, useThree } from '@react-three/fiber';
import * as THREE from 'three';

interface ChapterVisualConfig {
  camPos: [number, number, number];
  lookAt: [number, number, number];
  objPos: [number, number, number];
  objScale: number;
  rotSpeed: [number, number];
  primaryColor: string;
  secondaryColor: string;
  opacity: number;
  parallax: number;
}

function getChapterConfig(slide: number): ChapterVisualConfig {
  // Slide 1-3: Close to 3D focal polyhedron (Cyan-Indigo)
  if (slide <= 3) {
    return {
      camPos: [0.4, 0.25, 6.2],
      lookAt: [0.8, 0, 0],
      objPos: [2.55, 0.12, -0.35],
      objScale: 1.38,
      rotSpeed: [0.16, 0.24],
      primaryColor: '#38BDF8',
      secondaryColor: '#818CF8',
      opacity: 0.54,
      parallax: 0.42,
    };
  }
  // Slide 4-6: Pull back wide horizontal angle
  if (slide <= 6) {
    return {
      camPos: [-0.4, 1.25, 9.2],
      lookAt: [0, 0, -1],
      objPos: [-2.9, -0.35, -2.6],
      objScale: 1.24,
      rotSpeed: [0.09, 0.32],
      primaryColor: slide === 5 || slide === 6 ? '#818CF8' : '#38BDF8',
      secondaryColor: '#A855F7',
      opacity: 0.36,
      parallax: 0.2,
    };
  }
  // Slide 7-12: Calmer & deeper for max table/chart contrast (Slide 9 Emerald, Slide 10 & 12 Rose)
  if (slide <= 12) {
    const primary =
      slide === 9
        ? '#34D399'
        : slide === 10 || slide === 12
          ? '#FB7185'
          : '#38BDF8';
    const secondary =
      slide === 9
        ? '#38BDF8'
        : slide === 10 || slide === 12
          ? '#A855F7'
          : '#818CF8';
    return {
      camPos: [0, 1.65, 11.4],
      lookAt: [0, -0.3, -2],
      objPos: [3.7, 1.2, -4.6],
      objScale: 1.08,
      rotSpeed: [0.06, 0.12],
      primaryColor: primary,
      secondaryColor: secondary,
      opacity: 0.21,
      parallax: 0.08,
    };
  }
  // Slide 13-14: Cyan-Emerald
  if (slide <= 14) {
    return {
      camPos: [0.5, 0.5, 8.6],
      lookAt: [0, 0, -1],
      objPos: [-3.1, 0.7, -2.4],
      objScale: 1.18,
      rotSpeed: [0.1, 0.2],
      primaryColor: '#38BDF8',
      secondaryColor: '#34D399',
      opacity: 0.34,
      parallax: 0.18,
    };
  }
  // Slide 15-17: Balanced minimalist
  return {
    camPos: [0, 0.3, 7.8],
    lookAt: [0, 0, 0],
    objPos: [2.95, 0.1, -1.6],
    objScale: 1.18,
    rotSpeed: [0.1, 0.17],
    primaryColor: '#38BDF8',
    secondaryColor: '#818CF8',
    opacity: 0.32,
    parallax: 0.22,
  };
}

interface SceneProps {
  currentSlide: number;
  mouseRef: React.MutableRefObject<{ x: number; y: number }>;
}

const ObservatoryScene: React.FC<SceneProps> = ({ currentSlide, mouseRef }) => {
  const { camera } = useThree();
  const groupRef = useRef<THREE.Group>(null);
  const torusRef = useRef<THREE.Mesh>(null);
  const cloudRef = useRef<THREE.Group>(null);

  const primaryMatRef = useRef<THREE.LineBasicMaterial>(null);
  const secondaryMatRef = useRef<THREE.MeshStandardMaterial>(null);
  const pointsMatRef = useRef<THREE.PointsMaterial>(null);
  const netLinesMatRef = useRef<THREE.LineBasicMaterial>(null);

  const targetCam = useMemo(() => new THREE.Vector3(), []);
  const currentLook = useMemo(() => new THREE.Vector3(0, 0, 0), []);
  const targetLook = useMemo(() => new THREE.Vector3(), []);
  const targetObjPos = useMemo(() => new THREE.Vector3(), []);
  const targetPrimaryColor = useMemo(() => new THREE.Color(), []);
  const targetSecondaryColor = useMemo(() => new THREE.Color(), []);

  const { pointGeo, lineGeo, icoEdgesGeo } = useMemo(() => {
    const count = 135;
    const positions = new Float32Array(count * 3);
    const pts: THREE.Vector3[] = [];

    let seed = 4201;
    const rand = () => {
      seed = (seed * 16807) % 2147483647;
      return (seed - 1) / 2147483646;
    };

    for (let i = 0; i < count; i++) {
      const r = 3.2 + rand() * 7.5;
      const theta = rand() * Math.PI * 2;
      const phi = Math.acos(2 * rand() - 1);
      const x = r * Math.sin(phi) * Math.cos(theta);
      const y = r * Math.cos(phi) * 0.65;
      const z = r * Math.sin(phi) * Math.sin(theta) - 2.0;
      positions[i * 3] = x;
      positions[i * 3 + 1] = y;
      positions[i * 3 + 2] = z;
      pts.push(new THREE.Vector3(x, y, z));
    }

    const pGeo = new THREE.BufferGeometry();
    pGeo.setAttribute('position', new THREE.BufferAttribute(positions, 3));

    const edgeCoords: number[] = [];
    const maxDist = 2.65;
    for (let i = 0; i < count; i++) {
      let links = 0;
      for (let j = i + 1; j < count; j++) {
        if (pts[i].distanceTo(pts[j]) < maxDist && links < 3) {
          edgeCoords.push(
            pts[i].x,
            pts[i].y,
            pts[i].z,
            pts[j].x,
            pts[j].y,
            pts[j].z
          );
          links++;
        }
      }
    }

    const lGeo = new THREE.BufferGeometry();
    lGeo.setAttribute(
      'position',
      new THREE.Float32BufferAttribute(edgeCoords, 3)
    );

    const baseIco = new THREE.IcosahedronGeometry(1.45, 1);
    const edges = new THREE.EdgesGeometry(baseIco);
    baseIco.dispose();

    return { pointGeo: pGeo, lineGeo: lGeo, icoEdgesGeo: edges };
  }, []);

  useFrame((_, delta) => {
    const dt = Math.min(delta, 0.05);
    const cfg = getChapterConfig(currentSlide);
    const smooth = 1 - Math.exp(-3.2 * dt);

    targetCam.set(
      cfg.camPos[0] + mouseRef.current.x * cfg.parallax,
      cfg.camPos[1] - mouseRef.current.y * cfg.parallax * 0.6,
      cfg.camPos[2]
    );
    camera.position.lerp(targetCam, smooth);

    targetLook.set(cfg.lookAt[0], cfg.lookAt[1], cfg.lookAt[2]);
    currentLook.lerp(targetLook, smooth);
    camera.lookAt(currentLook);

    if (groupRef.current) {
      targetObjPos.set(cfg.objPos[0], cfg.objPos[1], cfg.objPos[2]);
      groupRef.current.position.lerp(targetObjPos, smooth);
      const nextScale = THREE.MathUtils.lerp(
        groupRef.current.scale.x,
        cfg.objScale,
        smooth
      );
      groupRef.current.scale.setScalar(nextScale);
      groupRef.current.rotation.x += cfg.rotSpeed[0] * dt;
      groupRef.current.rotation.y += cfg.rotSpeed[1] * dt;
    }

    if (torusRef.current) {
      torusRef.current.rotation.z -= 0.18 * dt;
      torusRef.current.rotation.x += 0.12 * dt;
    }

    if (cloudRef.current) {
      cloudRef.current.rotation.y += 0.025 * dt;
      cloudRef.current.rotation.x = THREE.MathUtils.lerp(
        cloudRef.current.rotation.x,
        mouseRef.current.y * 0.08,
        smooth
      );
    }

    targetPrimaryColor.set(cfg.primaryColor);
    targetSecondaryColor.set(cfg.secondaryColor);

    if (primaryMatRef.current) {
      primaryMatRef.current.color.lerp(targetPrimaryColor, smooth);
      primaryMatRef.current.opacity = THREE.MathUtils.lerp(
        primaryMatRef.current.opacity,
        cfg.opacity,
        smooth
      );
    }
    if (secondaryMatRef.current) {
      secondaryMatRef.current.color.lerp(targetSecondaryColor, smooth);
      secondaryMatRef.current.emissive.lerp(targetPrimaryColor, smooth);
      secondaryMatRef.current.opacity = THREE.MathUtils.lerp(
        secondaryMatRef.current.opacity,
        cfg.opacity * 0.42,
        smooth
      );
    }
    if (pointsMatRef.current) {
      pointsMatRef.current.color.lerp(targetPrimaryColor, smooth);
      pointsMatRef.current.opacity = THREE.MathUtils.lerp(
        pointsMatRef.current.opacity,
        Math.min(0.82, cfg.opacity + 0.24),
        smooth
      );
    }
    if (netLinesMatRef.current) {
      netLinesMatRef.current.color.lerp(targetSecondaryColor, smooth);
      netLinesMatRef.current.opacity = THREE.MathUtils.lerp(
        netLinesMatRef.current.opacity,
        cfg.opacity * 0.22,
        smooth
      );
    }
  });

  return (
    <>
      <color attach="background" args={['#040712']} />
      <fog attach="fog" args={['#040712', 9, 24]} />

      <ambientLight intensity={0.45} />
      <pointLight position={[6, 5, 6]} intensity={2.2} color="#38BDF8" />
      <pointLight position={[-6, -4, 4]} intensity={1.8} color="#818CF8" />

      <gridHelper
        args={[44, 44, '#1e293b', '#0f172a']}
        position={[0, -3.8, -5]}
        rotation={[0.04, 0, 0]}
      />

      <group ref={cloudRef}>
        <points geometry={pointGeo}>
          <pointsMaterial
            ref={pointsMatRef}
            size={0.055}
            color="#38BDF8"
            transparent
            opacity={0.75}
            sizeAttenuation
            depthWrite={false}
          />
        </points>
        <lineSegments geometry={lineGeo}>
          <lineBasicMaterial
            ref={netLinesMatRef}
            color="#818CF8"
            transparent
            opacity={0.14}
            depthWrite={false}
          />
        </lineSegments>
      </group>

      <group ref={groupRef} position={[2.55, 0.12, -0.35]}>
        <lineSegments geometry={icoEdgesGeo}>
          <lineBasicMaterial
            ref={primaryMatRef}
            color="#38BDF8"
            transparent
            opacity={0.54}
          />
        </lineSegments>

        <mesh ref={torusRef} scale={0.58}>
          <torusKnotGeometry args={[1, 0.24, 96, 16, 2, 3]} />
          <meshStandardMaterial
            ref={secondaryMatRef}
            color="#818CF8"
            emissive="#38BDF8"
            emissiveIntensity={0.65}
            wireframe
            transparent
            opacity={0.24}
          />
        </mesh>
      </group>
    </>
  );
};

class WebGLErrorBoundary extends Component<
  { children: ReactNode },
  { hasError: boolean }
> {
  constructor(props: { children: ReactNode }) {
    super(props);
    this.state = { hasError: false };
  }
  static getDerivedStateFromError() {
    return { hasError: true };
  }
  render() {
    if (this.state.hasError) {
      return (
        <div className="fixed inset-0 bg-[radial-gradient(circle_at_75%_35%,rgba(56,189,248,0.16),transparent_45%),radial-gradient(circle_at_20%_80%,rgba(129,140,248,0.14),transparent_50%),#040712]" />
      );
    }
    return this.props.children;
  }
}

interface Background3DProps {
  currentSlide: number;
  enabled?: boolean;
}

export const Background3D: React.FC<Background3DProps> = ({
  currentSlide,
  enabled = true,
}) => {
  const mouseRef = useRef({ x: 0, y: 0 });
  const cfg = getChapterConfig(currentSlide);

  useEffect(() => {
    if (!enabled) return;
    const onMove = (e: MouseEvent) => {
      mouseRef.current.x = (e.clientX / window.innerWidth) * 2 - 1;
      mouseRef.current.y = (e.clientY / window.innerHeight) * 2 - 1;
    };
    window.addEventListener('mousemove', onMove, { passive: true });
    return () => window.removeEventListener('mousemove', onMove);
  }, [enabled]);

  return (
    <div className="fixed inset-0 z-0 pointer-events-none">
      {enabled ? (
        <WebGLErrorBoundary>
          <Canvas
            dpr={[1, 1.5]}
            camera={{ position: [0.4, 0.25, 6.2], fov: 46, near: 0.1, far: 50 }}
            gl={{ antialias: true, powerPreference: 'high-performance' }}
          >
            <ObservatoryScene currentSlide={currentSlide} mouseRef={mouseRef} />
          </Canvas>
        </WebGLErrorBoundary>
      ) : (
        <div
          className="absolute inset-0 transition-all duration-700"
          style={{
            background: `radial-gradient(circle at 78% 28%, ${cfg.primaryColor}26 0%, transparent 48%), radial-gradient(circle at 18% 82%, ${cfg.secondaryColor}22 0%, transparent 52%), linear-gradient(160deg, #0A0F1F 0%, #040712 72%)`,
          }}
        >
          <div
            className="absolute inset-0 opacity-20"
            style={{
              backgroundImage:
                'linear-gradient(rgba(148, 163, 184, 0.16) 1px, transparent 1px), linear-gradient(90deg, rgba(148, 163, 184, 0.16) 1px, transparent 1px)',
              backgroundSize: '64px 64px',
            }}
          />
        </div>
      )}

      <div
        className="absolute inset-0 pointer-events-none"
        style={{
          background:
            'radial-gradient(ellipse at 50% 45%, transparent 35%, rgba(4, 7, 18, 0.74) 100%)',
        }}
      />
    </div>
  );
};
