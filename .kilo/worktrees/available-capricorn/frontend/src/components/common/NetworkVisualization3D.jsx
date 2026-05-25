import React, { useRef, useMemo } from 'react';
import { useTranslation } from 'react-i18next';
import { Canvas, useFrame } from '@react-three/fiber';
import * as THREE from 'three';

// Sector colors
const SECTOR_COLORS = {
  'A': '#6B4C9A',
  'B': '#2A4B7C',
  'C': '#B8860B',
  'D': '#2E8B57',
  'E': '#B05B3B',
  'F': '#9F5F80',
  'G': '#4A5568',
};

// Custom camera controller
function CameraController() {
  const angleRef = useRef(0);

  useFrame(({ camera }, delta) => {
    angleRef.current += delta * 0.1;
    const radius = 18;
    camera.position.x = Math.sin(angleRef.current) * radius;
    camera.position.z = Math.cos(angleRef.current) * radius;
    camera.position.y = 5 + Math.sin(angleRef.current * 0.5) * 2;
    camera.lookAt(0, 0, 0);
  });

  return null;
}

// Star field background
function StarField({ count = 1000 }) {
  const pointsRef = useRef();
  
  const positions = useMemo(() => {
    const pos = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      pos[i * 3] = (Math.random() - 0.5) * 200;
      pos[i * 3 + 1] = (Math.random() - 0.5) * 200;
      pos[i * 3 + 2] = (Math.random() - 0.5) * 200;
    }
    return pos;
  }, [count]);

  useFrame(() => {
    if (pointsRef.current) {
      pointsRef.current.rotation.y += 0.0002;
    }
  });

  return (
    <points ref={pointsRef}>
      <bufferGeometry>
        <bufferAttribute
          attach="attributes-position"
          count={count}
          array={positions}
          itemSize={3}
        />
      </bufferGeometry>
      <pointsMaterial size={0.5} color="#ffffff" transparent opacity={0.6} sizeAttenuation />
    </points>
  );
}

// Central glowing orb
function CentralOrb() {
  const meshRef = useRef();
  const glowRef = useRef();

  useFrame((state) => {
    if (meshRef.current) {
      meshRef.current.rotation.y += 0.005;
    }
    if (glowRef.current) {
      const scale = 1.8 + Math.sin(state.clock.elapsedTime * 2) * 0.1;
      glowRef.current.scale.setScalar(scale);
    }
  });

  return (
    <group>
      <mesh ref={glowRef}>
        <sphereGeometry args={[2, 32, 32]} />
        <meshBasicMaterial color="#D4AF37" transparent opacity={0.15} />
      </mesh>
      
      <mesh ref={meshRef}>
        <icosahedronGeometry args={[1.8, 1]} />
        <meshBasicMaterial color="#D4AF37" wireframe transparent opacity={0.6} />
      </mesh>
      
      <mesh>
        <sphereGeometry args={[1, 32, 32]} />
        <meshStandardMaterial
          color="#0F2C59"
          emissive="#D4AF37"
          emissiveIntensity={0.4}
          metalness={0.9}
          roughness={0.1}
        />
      </mesh>
    </group>
  );
}

// Node representing a user/sector
function NetworkNode({ position, color, size = 0.4 }) {
  const meshRef = useRef();

  useFrame(() => {
    if (meshRef.current) {
      meshRef.current.rotation.y += 0.02;
    }
  });

  return (
    <mesh ref={meshRef} position={position}>
      <octahedronGeometry args={[size, 0]} />
      <meshStandardMaterial
        color={color}
        emissive={color}
        emissiveIntensity={0.3}
        metalness={0.7}
        roughness={0.3}
      />
    </mesh>
  );
}

// Floating particles
function Particles({ count = 80 }) {
  const particlesRef = useRef();
  
  const positions = useMemo(() => {
    const pos = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      const theta = Math.random() * Math.PI * 2;
      const phi = Math.random() * Math.PI;
      const r = 10 + Math.random() * 5;
      pos[i * 3] = r * Math.sin(phi) * Math.cos(theta);
      pos[i * 3 + 1] = r * Math.cos(phi);
      pos[i * 3 + 2] = r * Math.sin(phi) * Math.sin(theta);
    }
    return pos;
  }, [count]);

  useFrame(() => {
    if (particlesRef.current) {
      particlesRef.current.rotation.y += 0.001;
    }
  });

  return (
    <points ref={particlesRef}>
      <bufferGeometry>
        <bufferAttribute
          attach="attributes-position"
          count={count}
          array={positions}
          itemSize={3}
        />
      </bufferGeometry>
      <pointsMaterial size={0.1} color="#D4AF37" transparent opacity={0.6} sizeAttenuation />
    </points>
  );
}

// Main 3D Scene
function Scene({ nodes = [] }) {
  const { t } = useTranslation();
  // Position nodes in a sphere around center
  const nodePositions = useMemo(() => {
    if (!nodes.length) return [];
    
    return nodes.map((node, i) => {
      const phi = Math.acos(-1 + (2 * i) / nodes.length);
      const theta = Math.sqrt(nodes.length * Math.PI) * phi;
      const r = 6;
      return {
        ...node,
        position: [
          r * Math.cos(theta) * Math.sin(phi),
          r * Math.sin(theta) * Math.sin(phi),
          r * Math.cos(phi)
        ]
      };
    });
  }, [nodes]);

  return (
    <>
      {/* Lighting */}
      <ambientLight intensity={0.4} />
      <pointLight position={[10, 10, 10]} intensity={1} />
      <pointLight position={[-10, -10, -10]} intensity={0.5} color="#D4AF37" />
      
      {/* Star background */}
      <StarField count={1000} />
      
      {/* Central hub */}
      <CentralOrb />
      
      {/* Network nodes */}
      {nodePositions.map((node) => (
        <NetworkNode
          key={node.id}
          position={node.position}
          color={SECTOR_COLORS[node.sector] || '#2A4B7C'}
          size={0.3 + (node.trust_score || 0) / 1000}
        />
      ))}
      
      {/* Floating particles */}
      <Particles count={80} />
      
      {/* Auto-rotating camera */}
      <CameraController />
    </>
  );
}

// Error handling for R3F Canvas
function CanvasErrorFallback() {
  return (
    <div className="w-full h-full flex items-center justify-center bg-slate-950 text-slate-400 text-sm">
      <p>3D visualization unavailable in this environment</p>
    </div>
  );
}

// Exported 3D Network component with error handling
export function NetworkVisualization3D({ nodes = [], edges = [] }) {
  const { t } = useTranslation();
  const [hasError, setHasError] = React.useState(false);

  // Reset error state when nodes change
  React.useEffect(() => {
    setHasError(false);
  }, [nodes]);

  if (hasError) {
    return <CanvasErrorFallback />;
  }

  return (
    <div className="w-full h-full bg-slate-950 rounded-xl overflow-hidden">
      <Canvas
        camera={{ position: [0, 5, 18], fov: 50 }}
        gl={{ antialias: true, alpha: true }}
        dpr={[1, 2]}
        onCreated={(state) => {
          // Suppress R3F dev mode errors
          state.gl.domElement.style.touchAction = 'none';
        }}
        onError={() => setHasError(true)}
        frameloop="demand"
      >
        <Scene nodes={nodes} />
      </Canvas>
    </div>
  );
}

export default NetworkVisualization3D;
