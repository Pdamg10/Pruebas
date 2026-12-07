import { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Settings, ChevronDown, ChevronUp, Palette, Gauge, Type, Droplets, Check } from 'lucide-react';
import CyberRain from './sections/CyberRain';
import BirthdayCard from './sections/BirthdayCard';

function App() {
  const [mode, setMode] = useState<'editor' | 'viewer'>('editor');
  const [showPanel, setShowPanel] = useState(true);
  const [isCopied, setIsCopied] = useState(false);

  // Contenido editable de la carta
  const [title, setTitle] = useState('Feliz Cumpleaños');
  const [message, setMessage] = useState(
    'En este día tan especial, quiero desearte toda la felicidad del mundo. Que cada momento esté lleno de alegría, amor y sueños cumplidos.'
  );
  const [from, setFrom] = useState('Con cariño');

  // CyberRain settings
  const [rainSpeed, setRainSpeed] = useState(0.35);
  const [rainDensity, setRainDensity] = useState(0.8);
  const [rainFontSize, setRainFontSize] = useState(16);
  const [rainColor, setRainColor] = useState('#ff69b4');

  useEffect(() => {
    // Parse URL on load
    const params = new URLSearchParams(window.location.search);
    const data = params.get('data');
    if (data) {
      try {
        const raw = atob(data);
        let parsed: {
          title?: string;
          message?: string;
          from?: string;
          rainSpeed?: number;
          rainDensity?: number;
          rainFontSize?: number;
          rainColor?: string;
        };
        try {
          parsed = JSON.parse(decodeURIComponent(raw));
        } catch {
          parsed = JSON.parse(raw);
        }
        if (parsed.title) setTitle(parsed.title);
        if (parsed.message) setMessage(parsed.message);
        if (parsed.from) setFrom(parsed.from);
        if (parsed.rainSpeed) setRainSpeed(parsed.rainSpeed);
        if (parsed.rainDensity) setRainDensity(parsed.rainDensity);
        if (parsed.rainFontSize) setRainFontSize(parsed.rainFontSize);
        if (parsed.rainColor) setRainColor(parsed.rainColor);
        setMode('viewer');
        setShowPanel(false);
      } catch (e) {
        console.error('Failed to parse URL data', e);
      }
    }
  }, []);

  const handleSend = () => {
    // Generate URL
    const state = {
      title, message, from, rainSpeed, rainDensity, rainFontSize, rainColor
    };
    // Codificación segura para URL
    const encoded = btoa(encodeURIComponent(JSON.stringify(state)));
    const url = `${window.location.origin}${window.location.pathname}?data=${encoded}`;
    
    navigator.clipboard.writeText(url).then(() => {
      setIsCopied(true);
      setTimeout(() => setIsCopied(false), 3000);
    });

    setMode('viewer');
    setShowPanel(false);
  };

  const handleBackToEdit = () => {
    // Si volvemos a editar, limpiamos la URL para no confundir
    window.history.replaceState({}, document.title, window.location.pathname);
    setMode('editor');
    setShowPanel(true);
  };

  const isEditor = mode === 'editor';

  return (
    <div className="relative min-h-screen bg-black overflow-hidden">
      {/* Toast Notification */}
      <AnimatePresence>
        {isCopied && (
          <motion.div
            initial={{ opacity: 0, y: -20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -20 }}
            className="fixed top-20 right-5 z-50 flex items-center gap-2 px-4 py-3 bg-pink-900/90 border border-pink-500 rounded-lg shadow-[0_0_15px_rgba(255,105,180,0.5)] backdrop-blur-md"
          >
            <Check className="w-5 h-5 text-pink-300" />
            <span className="text-pink-100 text-sm font-medium">¡Enlace copiado! Envíalo a tu amig@.</span>
          </motion.div>
        )}
      </AnimatePresence>

      <CyberRain
        speed={rainSpeed}
        fontSize={rainFontSize}
        color={rainColor}
        density={rainDensity}
      />

      <BirthdayCard
        mode={mode}
        onSend={handleSend}
        onBackToEdit={handleBackToEdit}
        title={title} setTitle={setTitle}
        message={message} setMessage={setMessage}
        from={from} setFrom={setFrom}
      />

      {/* Panel de edición de CyberRain (solo en modo editor) */}
      <AnimatePresence>
        {isEditor && (
          <motion.div
            initial={{ opacity: 0, x: -50 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -50 }}
            transition={{ duration: 0.4 }}
            className="fixed top-20 left-5 z-40 w-72"
          >
            <div className="bg-black/70 backdrop-blur-md border border-pink-500/30 rounded-2xl overflow-hidden shadow-[0_0_30px_rgba(255,105,180,0.15)]">
              {/* Header del panel */}
              <button
                onClick={() => setShowPanel(!showPanel)}
                className="w-full flex items-center justify-between px-5 py-4 bg-gradient-to-r from-pink-950/40 to-purple-950/40 cursor-pointer hover:from-pink-900/40 hover:to-purple-900/40 transition-colors"
              >
                <div className="flex items-center gap-2">
                  <Settings className="w-4 h-4 text-pink-400" />
                  <span className="text-pink-400 text-sm font-semibold uppercase tracking-wider">
                    Cyber Rain
                  </span>
                </div>
                {showPanel ? (
                  <ChevronDown className="w-4 h-4 text-pink-400" />
                ) : (
                  <ChevronUp className="w-4 h-4 text-pink-400" />
                )}
              </button>

              <AnimatePresence>
                {showPanel && (
                  <motion.div
                    initial={{ height: 0, opacity: 0 }}
                    animate={{ height: 'auto', opacity: 1 }}
                    exit={{ height: 0, opacity: 0 }}
                    transition={{ duration: 0.3 }}
                    className="overflow-hidden"
                  >
                    <div className="px-5 py-4 space-y-5">
                      {/* Velocidad */}
                      <div className="space-y-2">
                        <div className="flex items-center gap-2 text-pink-300/80">
                          <Gauge className="w-4 h-4" />
                          <label className="text-xs font-medium uppercase tracking-wider">
                            Velocidad
                          </label>
                          <span className="ml-auto text-xs text-pink-400/60">{rainSpeed.toFixed(2)}</span>
                        </div>
                        <input
                          type="range"
                          min={0.1}
                          max={1.5}
                          step={0.05}
                          value={rainSpeed}
                          onChange={(e) => setRainSpeed(parseFloat(e.target.value))}
                          className="w-full h-1.5 bg-pink-950 rounded-full appearance-none cursor-pointer accent-pink-500"
                        />
                      </div>

                      {/* Densidad */}
                      <div className="space-y-2">
                        <div className="flex items-center gap-2 text-pink-300/80">
                          <Droplets className="w-4 h-4" />
                          <label className="text-xs font-medium uppercase tracking-wider">
                            Densidad
                          </label>
                          <span className="ml-auto text-xs text-pink-400/60">{Math.round(rainDensity * 100)}%</span>
                        </div>
                        <input
                          type="range"
                          min={0.1}
                          max={1.5}
                          step={0.1}
                          value={rainDensity}
                          onChange={(e) => setRainDensity(parseFloat(e.target.value))}
                          className="w-full h-1.5 bg-pink-950 rounded-full appearance-none cursor-pointer accent-pink-500"
                        />
                      </div>

                      {/* Tamaño de fuente */}
                      <div className="space-y-2">
                        <div className="flex items-center gap-2 text-pink-300/80">
                          <Type className="w-4 h-4" />
                          <label className="text-xs font-medium uppercase tracking-wider">
                            Tamaño
                          </label>
                          <span className="ml-auto text-xs text-pink-400/60">{rainFontSize}px</span>
                        </div>
                        <input
                          type="range"
                          min={10}
                          max={28}
                          step={1}
                          value={rainFontSize}
                          onChange={(e) => setRainFontSize(parseInt(e.target.value))}
                          className="w-full h-1.5 bg-pink-950 rounded-full appearance-none cursor-pointer accent-pink-500"
                        />
                      </div>

                      {/* Color */}
                      <div className="space-y-2">
                        <div className="flex items-center gap-2 text-pink-300/80">
                          <Palette className="w-4 h-4" />
                          <label className="text-xs font-medium uppercase tracking-wider">
                            Color
                          </label>
                        </div>
                        <div className="flex items-center gap-3">
                          <input
                            type="color"
                            value={rainColor}
                            onChange={(e) => setRainColor(e.target.value)}
                            className="w-10 h-10 rounded-lg border border-pink-500/30 bg-transparent cursor-pointer"
                          />
                          <span className="text-xs text-pink-400/60 font-mono">{rainColor}</span>
                        </div>
                      </div>

                      {/* Preview text */}
                      <div className="pt-2 border-t border-pink-500/20">
                        <p className="text-[10px] text-pink-400/40 uppercase tracking-wider text-center">
                          Letras en español aleatorias
                        </p>
                      </div>
                    </div>
                  </motion.div>
                )}
              </AnimatePresence>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

export default App;
