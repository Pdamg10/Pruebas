import { useEffect, useRef, useCallback } from 'react';

interface CyberRainProps {
  speed?: number;
  fontSize?: number;
  color?: string;
  density?: number;
}

const ALFABETO_ES = 'abcdefghijklmnñopqrstuvwxyzáéíóúüABCDEFGHIJKLMNÑOPQRSTUVWXYZÁÉÍÓÚÜ';

const CyberRain: React.FC<CyberRainProps> = ({
  speed = 0.4,
  fontSize = 16,
  color = '#ff69b4',
  density = 1,
}) => {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const dropsRef = useRef<number[]>([]);
  const animFrameRef = useRef<number>(0);

  const getRandomChar = () => ALFABETO_ES[Math.floor(Math.random() * ALFABETO_ES.length)];

  const init = useCallback((canvas: HTMLCanvasElement) => {
    const columns = Math.floor(canvas.width / fontSize);
    dropsRef.current = new Array(columns).fill(1);
  }, [fontSize]);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const resize = () => {
      canvas.width = window.innerWidth;
      canvas.height = window.innerHeight;
      init(canvas);
    };

    resize();
    window.addEventListener('resize', resize);

    const draw = () => {
      ctx.fillStyle = 'rgba(0, 0, 0, 0.06)';
      ctx.fillRect(0, 0, canvas.width, canvas.height);

      const columns = dropsRef.current.length;
      for (let i = 0; i < columns; i++) {
        if (Math.random() > density) continue;

        const char = getRandomChar();
        const x = i * fontSize;
        const y = dropsRef.current[i] * fontSize;

        const shade = Math.random();
        if (shade > 0.95) {
          ctx.fillStyle = '#ffffff';
        } else if (shade > 0.8) {
          ctx.fillStyle = '#ffb6c1';
        } else {
          ctx.fillStyle = color;
        }

        ctx.font = `${fontSize}px monospace`;
        ctx.fillText(char, x, y);

        if (y > canvas.height && Math.random() > 0.985) {
          dropsRef.current[i] = 0;
        }
        dropsRef.current[i] += speed;
      }

      animFrameRef.current = requestAnimationFrame(draw);
    };

    animFrameRef.current = requestAnimationFrame(draw);

    return () => {
      window.removeEventListener('resize', resize);
      cancelAnimationFrame(animFrameRef.current);
    };
  }, [color, fontSize, init, speed, density]);

  return (
    <canvas
      ref={canvasRef}
      style={{
        position: 'fixed',
        top: 0,
        left: 0,
        width: '100%',
        height: '100%',
        zIndex: 0,
        pointerEvents: 'none',
      }}
    />
  );
};

export default CyberRain;
