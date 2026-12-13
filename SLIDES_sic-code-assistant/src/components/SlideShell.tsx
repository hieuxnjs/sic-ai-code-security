import React, { useCallback, useEffect, useRef, useState } from 'react';
import { AnimatePresence, LayoutGroup, motion } from 'framer-motion';
import {
  Box,
  ChevronLeft,
  ChevronRight,
  Grid,
  Maximize2,
  Minimize2,
  StickyNote,
  X,
} from 'lucide-react';
import { SLIDES_META } from '../data/notes';

interface SlideShellProps {
  currentSlide: number;
  totalSlides: number;
  onSelectSlide: (index: number) => void;
  bg3DEnabled: boolean;
  onToggleBg3D: () => void;
  children: React.ReactNode;
}

const STAGE_W = 1920;
const STAGE_H = 1080;

export const SlideShell: React.FC<SlideShellProps> = ({
  currentSlide,
  totalSlides,
  onSelectSlide,
  bg3DEnabled,
  onToggleBg3D,
  children,
}) => {
  const [scale, setScale] = useState(1);
  const [showGrid, setShowGrid] = useState(false);
  const [showNotes, setShowNotes] = useState(false);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const lastWheelRef = useRef(0);

  const goNext = useCallback(() => {
    onSelectSlide(Math.min(totalSlides, currentSlide + 1));
  }, [currentSlide, totalSlides, onSelectSlide]);

  const goPrev = useCallback(() => {
    onSelectSlide(Math.max(1, currentSlide - 1));
  }, [currentSlide, onSelectSlide]);

  const toggleFullscreen = useCallback(() => {
    if (!document.fullscreenElement) {
      document.documentElement.requestFullscreen?.().catch(() => {});
    } else {
      document.exitFullscreen?.().catch(() => {});
    }
  }, []);

  useEffect(() => {
    const updateScale = () => {
      const s = Math.min(
        window.innerWidth / STAGE_W,
        window.innerHeight / STAGE_H
      );
      setScale(s);
    };
    updateScale();
    window.addEventListener('resize', updateScale);
    return () => window.removeEventListener('resize', updateScale);
  }, []);

  useEffect(() => {
    const onFsChange = () => setIsFullscreen(Boolean(document.fullscreenElement));
    document.addEventListener('fullscreenchange', onFsChange);
    return () => document.removeEventListener('fullscreenchange', onFsChange);
  }, []);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement)?.tagName;
      if (tag === 'INPUT' || tag === 'TEXTAREA') return;

      if (e.key === 'Escape') {
        if (showGrid) setShowGrid(false);
        else if (showNotes) setShowNotes(false);
        return;
      }

      if (e.key === 'g' || e.key === 'G') {
        e.preventDefault();
        setShowGrid((v) => !v);
        return;
      }
      if (e.key === 'n' || e.key === 'N') {
        e.preventDefault();
        setShowNotes((v) => !v);
        return;
      }
      if (e.key === 'f' || e.key === 'F') {
        e.preventDefault();
        toggleFullscreen();
        return;
      }
      if (e.key === 'b' || e.key === 'B') {
        e.preventDefault();
        onToggleBg3D();
        return;
      }

      if (showGrid) return;

      if (e.key === 'ArrowRight' || e.key === ' ' || e.key === 'PageDown') {
        e.preventDefault();
        goNext();
      } else if (e.key === 'ArrowLeft' || e.key === 'PageUp') {
        e.preventDefault();
        goPrev();
      } else if (e.key === 'Home') {
        e.preventDefault();
        onSelectSlide(1);
      } else if (e.key === 'End') {
        e.preventDefault();
        onSelectSlide(totalSlides);
      }
    };

    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [
    goNext,
    goPrev,
    onSelectSlide,
    onToggleBg3D,
    showGrid,
    showNotes,
    toggleFullscreen,
    totalSlides,
  ]);

  useEffect(() => {
    const onWheel = (e: WheelEvent) => {
      if (showGrid) return;
      const now = Date.now();
      if (now - lastWheelRef.current < 600) return;
      if (Math.abs(e.deltaY) < 25) return;
      lastWheelRef.current = now;
      if (e.deltaY > 0) goNext();
      else goPrev();
    };
    window.addEventListener('wheel', onWheel, { passive: true });
    return () => window.removeEventListener('wheel', onWheel);
  }, [goNext, goPrev, showGrid]);

  const currentMeta = SLIDES_META[currentSlide - 1];
  const progress = (currentSlide / totalSlides) * 100;

  return (
    <div className="relative z-10 w-screen h-screen overflow-hidden flex items-center justify-center">
      {/* 1920x1080 Logical Stage */}
      <div
        style={{
          width: STAGE_W,
          height: STAGE_H,
          transform: `scale(${scale})`,
          transformOrigin: 'center center',
        }}
        className="relative shrink-0 overflow-hidden"
      >
        <LayoutGroup id="sic-presentation-morph-v2">
          <div className="w-full h-full px-[68px] pt-[46px] pb-[78px] flex flex-col">
            <AnimatePresence mode="wait">
              <motion.div
                key={currentSlide}
                initial={{ opacity: 0, y: 16, scale: 0.992 }}
                animate={{ opacity: 1, y: 0, scale: 1 }}
                exit={{ opacity: 0, y: -12, scale: 0.994 }}
                transition={{ type: 'spring', stiffness: 170, damping: 26 }}
                className="w-full h-full flex flex-col min-h-0"
              >
                {children}
              </motion.div>
            </AnimatePresence>
          </div>
        </LayoutGroup>

        {/* Bottom HUD */}
        <div className="absolute bottom-4 left-[68px] right-[68px] flex items-center justify-between text-[#94A3B8]">
          <div className="flex items-center gap-3 font-mono text-[16px]">
            <span className="text-[#38BDF8] font-bold">SIC Code Assistant</span>
            <span className="opacity-40">·</span>
            <span>Samsung Innovation Campus – AI</span>
          </div>

          <div className="flex items-center gap-2.5">
            <button
              onClick={onToggleBg3D}
              className={`px-3.5 py-1.5 rounded-lg font-mono text-[15px] flex items-center gap-2 transition border ${
                bg3DEnabled
                  ? 'bg-[#38BDF8]/15 text-[#38BDF8] border-[#38BDF8]/40'
                  : 'bg-slate-900/60 text-[#94A3B8] border-slate-700/50 hover:text-white'
              }`}
              title="Bật/tắt nền 3D WebGL (B)"
            >
              <Box className="w-4 h-4" />
              <span>{bg3DEnabled ? '3D: ON [B]' : '3D: OFF [B]'}</span>
            </button>
            <button
              onClick={() => setShowNotes((v) => !v)}
              className={`px-3.5 py-1.5 rounded-lg font-mono text-[15px] flex items-center gap-2 transition border ${
                showNotes
                  ? 'bg-[#38BDF8]/20 text-[#38BDF8] border-[#38BDF8]/45'
                  : 'bg-slate-900/60 text-[#94A3B8] border-slate-700/50 hover:text-white'
              }`}
              title="Lời dẫn thuyết trình (N)"
            >
              <StickyNote className="w-4 h-4" />
              <span>Notes [N]</span>
            </button>
            <button
              onClick={() => setShowGrid((v) => !v)}
              className={`px-3.5 py-1.5 rounded-lg font-mono text-[15px] flex items-center gap-2 transition border ${
                showGrid
                  ? 'bg-[#818CF8]/20 text-[#818CF8] border-[#818CF8]/45'
                  : 'bg-slate-900/60 text-[#94A3B8] border-slate-700/50 hover:text-white'
              }`}
              title="Tổng quan 17 slide (G)"
            >
              <Grid className="w-4 h-4" />
              <span>Grid [G]</span>
            </button>
            <button
              onClick={toggleFullscreen}
              className="px-3.5 py-1.5 rounded-lg font-mono text-[15px] flex items-center gap-1.5 bg-slate-900/60 text-[#94A3B8] border border-slate-700/50 hover:text-white transition"
              title="Toàn màn hình (F)"
            >
              {isFullscreen ? (
                <Minimize2 className="w-4 h-4" />
              ) : (
                <Maximize2 className="w-4 h-4" />
              )}
              <span>[F]</span>
            </button>

            <div className="ml-2 pl-3 border-l border-slate-700/60 font-mono text-[18px] font-bold tabular-nums text-[#F8FAFC]">
              {String(currentSlide).padStart(2, '0')}{' '}
              <span className="text-[#94A3B8] font-normal">
                / {String(totalSlides).padStart(2, '0')}
              </span>
            </div>
          </div>
        </div>

        {/* Glowing Progress Bar */}
        <div className="absolute bottom-0 left-0 right-0 h-[5px] bg-slate-900/80">
          <motion.div
            className="h-full bg-gradient-to-r from-[#38BDF8] via-[#818CF8] to-[#A855F7] shadow-[0_0_20px_rgba(56,189,248,0.9)]"
            animate={{ width: `${progress}%` }}
            transition={{ type: 'spring', stiffness: 170, damping: 26 }}
          />
        </div>
      </div>

      {/* Subtle edge navigation arrows */}
      <button
        onClick={goPrev}
        disabled={currentSlide === 1}
        aria-label="Slide trước"
        className="fixed left-3 top-1/2 -translate-y-1/2 z-20 p-3 rounded-full bg-slate-900/40 border border-slate-700/30 text-slate-300 opacity-15 hover:opacity-100 hover:bg-slate-900/85 hover:border-[#38BDF8]/50 transition disabled:opacity-0 disabled:pointer-events-none"
      >
        <ChevronLeft className="w-7 h-7" />
      </button>
      <button
        onClick={goNext}
        disabled={currentSlide === totalSlides}
        aria-label="Slide tiếp theo"
        className="fixed right-3 top-1/2 -translate-y-1/2 z-20 p-3 rounded-full bg-slate-900/40 border border-slate-700/30 text-slate-300 opacity-15 hover:opacity-100 hover:bg-slate-900/85 hover:border-[#38BDF8]/50 transition disabled:opacity-0 disabled:pointer-events-none"
      >
        <ChevronRight className="w-7 h-7" />
      </button>

      {/* Presenter Notes Overlay (N) */}
      <AnimatePresence>
        {showNotes && currentMeta && (
          <motion.div
            initial={{ opacity: 0, y: 24 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 24 }}
            transition={{ type: 'spring', stiffness: 220, damping: 28 }}
            className="fixed bottom-8 left-1/2 -translate-x-1/2 z-40 w-[min(980px,92vw)] glass-card-strong rounded-2xl p-6 border border-[#38BDF8]/40"
          >
            <div className="flex items-center justify-between mb-2.5">
              <div className="flex items-center gap-3">
                <span className="px-3 py-1 rounded-md bg-[#38BDF8]/15 text-[#38BDF8] font-mono text-sm font-bold">
                  LỜI DẪN · SLIDE {currentMeta.code}
                </span>
                <span className="text-base font-semibold text-slate-200">
                  {currentMeta.title}
                </span>
              </div>
              <button
                onClick={() => setShowNotes(false)}
                className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
            <p className="text-[18px] leading-relaxed text-[#F8FAFC]">
              “{currentMeta.note}”
            </p>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Grid Overview Modal (G) */}
      <AnimatePresence>
        {showGrid && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 z-50 bg-[#040712]/92 backdrop-blur-xl flex flex-col p-8 overflow-y-auto"
          >
            <div className="max-w-7xl w-full mx-auto flex items-center justify-between mb-6">
              <div>
                <h3 className="font-display text-3xl font-bold text-white">
                  Tổng quan 17 Slide — SIC Code Assistant
                </h3>
                <p className="text-base text-[#94A3B8] mt-1">
                  Click thẻ bất kỳ để nhảy tới slide · Nhấn Esc hoặc G để đóng
                </p>
              </div>
              <button
                onClick={() => setShowGrid(false)}
                className="p-2.5 rounded-xl glass-card text-slate-300 hover:text-white hover:border-[#38BDF8]/50 transition"
              >
                <X className="w-6 h-6" />
              </button>
            </div>

            <div className="max-w-7xl w-full mx-auto grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-4 pb-8">
              {SLIDES_META.map((item) => {
                const active = item.id === currentSlide;
                return (
                  <button
                    key={item.id}
                    onClick={() => {
                      onSelectSlide(item.id);
                      setShowGrid(false);
                    }}
                    className={`text-left p-4 rounded-xl transition border ${
                      active
                        ? 'bg-[#38BDF8]/15 border-[#38BDF8] shadow-[0_0_25px_rgba(56,189,248,0.22)]'
                        : 'glass-card hover:border-[#818CF8]/50 hover:bg-slate-900/80'
                    }`}
                  >
                    <div className="flex items-center justify-between mb-2">
                      <span className="font-mono text-sm font-bold text-[#38BDF8] tabular-nums">
                        SLIDE {item.code}
                      </span>
                      <span
                        className="font-mono text-xs px-2.5 py-0.5 rounded-full bg-[#34D399]/15 text-[#34D399]"
                      >
                        Hoàn thiện
                      </span>
                    </div>
                    <div className="text-xs font-mono uppercase tracking-wider text-[#818CF8] mb-1">
                      {item.section}
                    </div>
                    <div className="font-display font-semibold text-base text-[#F8FAFC] leading-snug">
                      {item.title}
                    </div>
                  </button>
                );
              })}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
};
