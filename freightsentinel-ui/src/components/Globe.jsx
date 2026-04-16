import { useRef, useMemo } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import { OrbitControls, Sphere } from "@react-three/drei";
import * as THREE from "three";

const PORT_COORDS = {
    "AEJEA": [24.9857, 55.0273],
    "CNSHA": [31.2222, 121.4581],
    "SGSIN": [1.2640, 103.8400],
    "NLRTM": [51.9490, 4.1450],
    "USLA": [33.7290, -118.2620]
};

// Math conversion for translating GPS Lat/Lon into 3D Cartesian coordinates on a Sphere.
function getCartesianCoords(lat, lon, radius = 2.02) {
    const phi = (90 - lat) * (Math.PI / 180);
    const theta = (lon + 180) * (Math.PI / 180);
    const x = -(radius * Math.sin(phi) * Math.cos(theta));
    const z = (radius * Math.sin(phi) * Math.sin(theta));
    const y = (radius * Math.cos(phi));
    return [x, y, z];
}

function Earth({ riskScore, shipments = [], activeShipmentId }) {
  const meshRef = useRef();

  // Color mapping based on risk score
  const getGlowColor = () => {
    if (riskScore <= 40) return "#22c55e"; // Green
    if (riskScore <= 65) return "#eab308"; // Yellow
    if (riskScore <= 80) return "#f97316"; // Orange
    return "#ef4444"; // Red
  };

  const glowColor = getGlowColor();

  useFrame((state, delta) => {
    if (meshRef.current) {
      meshRef.current.rotation.y += delta * 0.1;
    }
  });

  return (
    <group>
      <Sphere ref={meshRef} args={[2, 64, 64]}>
        <meshStandardMaterial
          color="#0a1a3a"
          emissive="#0066FF"
          emissiveIntensity={0.2}
          wireframe={true}
          transparent
          opacity={0.3}
        />
      </Sphere>
      {/* Inner Solid Sphere */}
      <Sphere args={[1.98, 64, 64]}>
        <meshStandardMaterial color="#02040a" />
      </Sphere>
      
      {/* A simple glowing aura representing risk */}
      <Sphere args={[2.1, 32, 32]}>
        <meshBasicMaterial 
          color={glowColor}
          transparent
          opacity={0.1 + (riskScore / 100) * 0.1}
          side={THREE.BackSide}
          blending={THREE.AdditiveBlending}
        />
      </Sphere>

      {/* Plot Real-Time Shipments */}
      {shipments.map(shipment => {
          const coords = PORT_COORDS[shipment.dest_port] || PORT_COORDS["NLRTM"];
          const position = getCartesianCoords(coords[0], coords[1]);
          const isActive = shipment.id === activeShipmentId;

          return (
              <mesh key={shipment.id} position={position}>
                  <sphereGeometry args={[isActive ? 0.08 : 0.04, 16, 16]} />
                  <meshBasicMaterial 
                      color={isActive ? "#ff0044" : "#00f0ff"} 
                      toneMapped={false} 
                      transparent
                      opacity={isActive ? 1 : 0.6}
                  />
                  {isActive && (
                      <pointLight color="#ff0044" intensity={2} distance={2} />
                  )}
              </mesh>
          );
      })}
    </group>
  );
}

export default function Globe({ riskScore = 0, shipments = [], activeShipmentId }) {
  return (
    <div className="w-full h-full min-h-[300px]">
      <Canvas camera={{ position: [0, 0, 5], fov: 45 }}>
        <ambientLight intensity={0.5} />
        <pointLight position={[10, 10, 10]} intensity={1.5} color="#ffffff" />
        <Earth riskScore={riskScore} shipments={shipments} activeShipmentId={activeShipmentId} />
        <OrbitControls  
          enableZoom={false} 
          enablePan={false} 
          autoRotate 
          autoRotateSpeed={0.5} 
        />
      </Canvas>
    </div>
  );
}
