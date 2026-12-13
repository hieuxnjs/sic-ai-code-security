import React from 'react';
import { motion } from 'framer-motion';

interface SlideHeaderProps {
  section: string;
  slideCode: string;
  title: string;
  subtitle?: string;
  accent?: 'cyan' | 'indigo' | 'emerald' | 'amber' | 'rose';
}

const SPRING = { type: 'spring' as const, stiffness: 170, damping: 26 };

const ACCENT_MAP = {
  cyan: 'text-[#38BDF8] border-[#38BDF8]/35 bg-[#38BDF8]/12',
  indigo: 'text-[#818CF8] border-[#818CF8]/35 bg-[#818CF8]/12',
  emerald: 'text-[#34D399] border-[#34D399]/35 bg-[#34D399]/12',
  amber: 'text-[#FBBF24] border-[#FBBF24]/35 bg-[#FBBF24]/12',
  rose: 'text-[#FB7185] border-[#FB7185]/35 bg-[#FB7185]/12',
};

export const SlideHeader: React.FC<SlideHeaderProps> = ({
  section,
  slideCode,
  title,
  subtitle,
  accent = 'cyan',
}) => {
  const accentStyle = ACCENT_MAP[accent];

  return (
    <div className="flex items-start justify-between gap-6 mb-5 shrink-0">
      <div className="space-y-2 max-w-[1540px]">
        <div className="flex items-center gap-3.5">
          <motion.span
            layoutId="section-pill"
            transition={SPRING}
            className={`inline-flex items-center gap-2.5 px-4 py-1 rounded-full border font-mono text-[16px] font-semibold tracking-wider uppercase ${accentStyle}`}
          >
            <span className="w-2.5 h-2.5 rounded-full bg-current animate-pulse" />
            {section}
          </motion.span>
          <motion.div
            layoutId="header-accent-line"
            transition={SPRING}
            className="h-[3px] w-24 rounded-full bg-gradient-to-r from-[#38BDF8] to-[#818CF8] opacity-80"
          />
        </div>

        <motion.h2
          layoutId="slide-title-frame"
          transition={SPRING}
          className="font-display text-[58px] font-bold leading-[1.08] tracking-tight text-[#F8FAFC]"
        >
          {title}
        </motion.h2>

        {subtitle && (
          <p className="text-[24px] leading-snug text-[#CBD5E1]/90 font-normal">
            {subtitle}
          </p>
        )}
      </div>

      <motion.div
        layoutId="slide-number-badge"
        transition={SPRING}
        className="glass-card rounded-2xl px-6 py-3 flex flex-col items-end shrink-0"
      >
        <span className="font-mono text-[15px] uppercase tracking-[0.18em] text-[#94A3B8]">
          SLIDE
        </span>
        <span className="font-mono text-[38px] font-bold tabular-nums leading-none text-gradient-cyan mt-1">
          {slideCode}
        </span>
      </motion.div>
    </div>
  );
};
