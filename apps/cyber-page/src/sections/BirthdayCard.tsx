import { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Sparkles, Lock, Unlock, Eye, Send, X, Settings } from 'lucide-react';

interface BirthdayCardProps {
  mode: 'editor' | 'viewer';
  onSend?: () => void;
  onBackToEdit?: () => void;
  title: string;
  setTitle: (val: string) => void;
  message: string;
  setMessage: (val: string) => void;
  from: string;
  setFrom: (val: string) => void;
}

const BirthdayCard: React.FC<BirthdayCardProps> = ({ 
  mode, 
  onSend, 
  onBackToEdit,
  title, setTitle,
  message, setMessage,
  from, setFrom
}) => {
  const [isOpen, setIsOpen] = useState(false);
  const [isEditingContent, setIsEditingContent] = useState(false);

  const isViewer = mode === 'viewer';

  return (
    <div className="relative z-10 flex flex-col items-center justify-center min-h-screen px-4 py-8">
      {/* Badge de modo */}
      <motion.div
        initial={{ opacity: 0, y: -10 }}
        animate={{ opacity: 1, y: 0 }}
        className="fixed top-5 right-5 flex items-center gap-2 px-4 py-2 rounded-full bg-black/60 backdrop-blur-sm border border-pink-500/30 z-50"
      >
        {isViewer ? (
          <>
            <Eye className="w-4 h-4 text-pink-400" />
            <span className="text-pink-400 text-xs font-medium uppercase tracking-wider">Modo Visualización</span>
          </>
        ) : (
          <>
            <Unlock className="w-4 h-4 text-pink-400" />
            <span className="text-pink-400 text-xs font-medium uppercase tracking-wider">Modo Edición</span>
          </>
        )}
      </motion.div>

      {/* Botón volver a editar (solo en modo viewer) */}
      {isViewer && (
        <motion.button
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 1 }}
          onClick={onBackToEdit}
          className="fixed bottom-5 right-5 flex items-center gap-2 px-3 py-2 rounded-full bg-black/60 backdrop-blur-sm border border-gray-600/30 hover:border-pink-500/30 transition-colors z-50 cursor-pointer group"
        >
          <Settings className="w-3 h-3 text-gray-500 group-hover:text-pink-400 transition-colors" />
          <span className="text-gray-500 group-hover:text-pink-400 text-xs transition-colors">Editar</span>
        </motion.button>
      )}

      {/* Carta cerrada */}
      <AnimatePresence mode="wait">
        {!isOpen && (
          <motion.button
            key="closed"
            initial={{ opacity: 0, scale: 0.8 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.8, rotateY: 90 }}
            transition={{ duration: 0.8, ease: 'easeOut' }}
            whileHover={{ scale: 1.05 }}
            whileTap={{ scale: 0.95 }}
            onClick={() => setIsOpen(true)}
            className="cursor-pointer group"
          >
            <div className="relative bg-gradient-to-br from-pink-950/80 to-purple-950/80 backdrop-blur-sm border-2 border-pink-500/50 rounded-2xl px-14 py-18 shadow-[0_0_40px_rgba(255,105,180,0.3)] hover:shadow-[0_0_60px_rgba(255,105,180,0.5)] transition-shadow duration-500">
              <div className="flex flex-col items-center gap-4 py-4">
                <motion.div
                  animate={{ rotate: [0, 10, -10, 0] }}
                  transition={{ duration: 2, repeat: Infinity, ease: 'easeInOut' }}
                >
                  <Sparkles className="w-16 h-16 text-pink-400" />
                </motion.div>
                <p className="text-pink-300 text-lg font-medium tracking-wider uppercase">
                  {isViewer ? 'Toca para ver' : 'Toca para abrir'}
                </p>
              </div>
              <div className="absolute inset-0 rounded-2xl bg-gradient-to-r from-transparent via-pink-500/10 to-transparent animate-pulse" />
            </div>
          </motion.button>
        )}
      </AnimatePresence>

      {/* Carta abierta */}
      <AnimatePresence>
        {isOpen && (
          <motion.div
            key="open"
            initial={{ opacity: 0, rotateX: -90, scale: 0.5 }}
            animate={{ opacity: 1, rotateX: 0, scale: 1 }}
            exit={{ opacity: 0, rotateX: 90, scale: 0.5 }}
            transition={{ duration: 1.2, ease: [0.23, 1, 0.32, 1] }}
            className="relative w-full max-w-lg perspective-1000"
          >
            <div className="relative bg-gradient-to-br from-gray-950/95 to-black/95 backdrop-blur-md border border-pink-500/30 rounded-3xl p-8 shadow-[0_0_50px_rgba(255,105,180,0.2)]">
              {/* Header con corazones */}
              <div className="flex justify-center gap-3 mb-6">
                {[...Array(5)].map((_, i) => (
                  <motion.div
                    key={i}
                    initial={{ opacity: 0, y: -20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.8 + i * 0.1, duration: 0.5 }}
                  >
                    <svg
                      className="w-5 h-5 text-pink-500"
                      viewBox="0 0 24 24"
                      fill="currentColor"
                      style={{ opacity: 0.4 + i * 0.15 }}
                    >
                      <path d="M12 21.35l-1.45-1.32C5.4 15.36 2 12.28 2 8.5 2 5.42 4.42 3 7.5 3c1.74 0 3.41.81 4.5 2.09C13.09 3.81 14.76 3 16.5 3 19.58 3 22 5.42 22 8.5c0 3.78-3.4 6.86-8.55 11.54L12 21.35z" />
                    </svg>
                  </motion.div>
                ))}
              </div>

              {/* Título */}
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.5, duration: 0.8 }}
                className="text-center mb-6"
              >
                {isEditingContent && !isViewer ? (
                  <input
                    type="text"
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                    className="w-full text-center bg-transparent border-b-2 border-pink-500/50 text-pink-400 text-3xl font-bold focus:outline-none focus:border-pink-400 pb-2 placeholder-pink-500/30"
                    autoFocus
                  />
                ) : (
                  <h1 className="text-pink-400 text-3xl md:text-4xl font-bold tracking-wide">
                    {title}
                  </h1>
                )}
              </motion.div>

              {/* Mensaje */}
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.7, duration: 0.8 }}
                className="mb-6"
              >
                {isEditingContent && !isViewer ? (
                  <textarea
                    value={message}
                    onChange={(e) => setMessage(e.target.value)}
                    rows={5}
                    className="w-full bg-transparent border-2 border-pink-500/30 rounded-xl p-4 text-pink-300 text-lg leading-relaxed focus:outline-none focus:border-pink-400 resize-none placeholder-pink-500/30"
                  />
                ) : (
                  <p className="text-pink-300 text-lg leading-relaxed text-center whitespace-pre-wrap">
                    {message}
                  </p>
                )}
              </motion.div>

              {/* Firma */}
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.9, duration: 0.8 }}
                className="text-center mb-6"
              >
                {isEditingContent && !isViewer ? (
                  <input
                    type="text"
                    value={from}
                    onChange={(e) => setFrom(e.target.value)}
                    className="w-full text-center bg-transparent border-b-2 border-pink-500/50 text-pink-400 text-lg italic focus:outline-none focus:border-pink-400 pb-2 placeholder-pink-500/30"
                  />
                ) : (
                  <p className="text-pink-400 text-lg italic">— {from}</p>
                )}
              </motion.div>

              {/* Botones de acción */}
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                transition={{ delay: 1.1, duration: 0.5 }}
                className="flex flex-wrap justify-center gap-3"
              >
                {/* Botón Editar/Guardar contenido (solo editor) */}
                {!isViewer && (
                  <button
                    onClick={() => setIsEditingContent(!isEditingContent)}
                    className="flex items-center gap-2 px-5 py-2.5 bg-pink-500/20 hover:bg-pink-500/30 border border-pink-500/50 rounded-full text-pink-400 transition-all duration-300 hover:shadow-[0_0_20px_rgba(255,105,180,0.3)] cursor-pointer"
                  >
                    {isEditingContent ? (
                      <>
                        <Lock className="w-4 h-4" />
                        <span className="text-sm font-medium">Guardar</span>
                      </>
                    ) : (
                      <>
                        <Unlock className="w-4 h-4" />
                        <span className="text-sm font-medium">Editar carta</span>
                      </>
                    )}
                  </button>
                )}

                {/* Botón Enviar (solo editor, cuando no está editando) */}
                {!isViewer && !isEditingContent && onSend && (
                  <button
                    onClick={() => {
                      setIsOpen(false);
                      onSend();
                    }}
                    className="flex items-center gap-2 px-5 py-2.5 bg-pink-600/30 hover:bg-pink-600/40 border border-pink-500/60 rounded-full text-pink-300 transition-all duration-300 hover:shadow-[0_0_25px_rgba(255,105,180,0.4)] cursor-pointer"
                  >
                    <Send className="w-4 h-4" />
                    <span className="text-sm font-medium">Enviar</span>
                  </button>
                )}

                {/* Botón Cerrar */}
                <button
                  onClick={() => {
                    setIsOpen(false);
                    setIsEditingContent(false);
                  }}
                  className="flex items-center gap-2 px-5 py-2.5 bg-gray-900/50 hover:bg-gray-800/50 border border-gray-700/50 rounded-full text-gray-400 transition-all duration-300 cursor-pointer"
                >
                  <X className="w-4 h-4" />
                  <span className="text-sm font-medium">Cerrar</span>
                </button>
              </motion.div>

              {/* Decoración de esquinas */}
              <div className="absolute top-3 left-3 w-8 h-8 border-t-2 border-l-2 border-pink-500/30 rounded-tl-lg" />
              <div className="absolute top-3 right-3 w-8 h-8 border-t-2 border-r-2 border-pink-500/30 rounded-tr-lg" />
              <div className="absolute bottom-3 left-3 w-8 h-8 border-b-2 border-l-2 border-pink-500/30 rounded-bl-lg" />
              <div className="absolute bottom-3 right-3 w-8 h-8 border-b-2 border-r-2 border-pink-500/30 rounded-br-lg" />
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
};

export default BirthdayCard;
