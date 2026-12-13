import React from 'react';
import { motion } from 'framer-motion';
import { Code2, Cpu, ShieldCheck, Sparkles, Terminal } from 'lucide-react';

const TEAM = [
  {
    name: 'Nguyễn Văn Bằng',
    role: 'Thành viên 1',
    accent: 'text-[#38BDF8] border-[#38BDF8]/35 bg-[#38BDF8]/12',
    desc: 'Dữ liệu & mô hình Python, Plugin VS Code (Diagnostics, Tree View, Quick Fix, .vsix)',
    icon: Code2,
  },
  {
    name: 'Đinh Đức Mạnh',
    role: 'Thành viên 2',
    accent: 'text-[#818CF8] border-[#818CF8]/35 bg-[#818CF8]/12',
    desc: 'Dữ liệu & mô hình Java, tree-sitter, /scan, Ensemble, quét WebGoat & Model Card',
    icon: ShieldCheck,
  },
  {
    name: 'Thái Quốc Bảo',
    role: 'Thành viên 3',
    accent: 'text-[#34D399] border-[#34D399]/35 bg-[#34D399]/12',
    desc: 'Dữ liệu & baseline JS/TS, API LLM (/explain, /tests, /performance), lọc bí mật & Docker Sandbox',
    icon: Terminal,
  },
  {
    name: 'Vũ Đình Hiếu',
    role: 'Thành viên 4',
    accent: 'text-[#A855F7] border-[#A855F7]/35 bg-[#A855F7]/12',
    desc: 'Pipeline ML (ml/), Mô hình đa ngôn ngữ E4 / CodeBERT E5, Hybrid E6, Benchmark CPU, XAI, E7 & Docker',
    icon: Cpu,
  },
];

const SPRING = { type: 'spring' as const, stiffness: 170, damping: 26 };

export const Slide01: React.FC = () => {
  return (
    <div className="w-full h-full flex flex-col justify-between py-2">
      {/* Top Meta Bar */}
      <div className="flex items-center justify-between">
        <motion.div
          layoutId="section-pill"
          transition={SPRING}
          className="inline-flex items-center gap-3 px-5 py-2.5 rounded-full border border-[#38BDF8]/40 bg-[#38BDF8]/12 backdrop-blur-md"
        >
          <Sparkles className="w-5 h-5 text-[#38BDF8]" />
          <span className="font-mono text-[18px] font-bold tracking-wide text-[#38BDF8]">
            Samsung Innovation Campus – AI
          </span>
          <span className="text-slate-500 text-[18px]">|</span>
          <span className="font-mono text-[18px] text-[#F8FAFC]">
            Python · Java · JavaScript / TypeScript
          </span>
        </motion.div>

        <motion.div
          layoutId="slide-number-badge"
          transition={SPRING}
          className="glass-card rounded-2xl px-6 py-3 flex items-center gap-3.5"
        >
          <span className="font-mono text-[15px] tracking-[0.2em] text-[#94A3B8]">
            CAPSTONE
          </span>
          <span className="font-mono text-[32px] font-bold tabular-nums text-gradient-cyan leading-none">
            01
          </span>
        </motion.div>
      </div>

      {/* Hero Centerpiece */}
      <div className="max-w-[1180px] space-y-5 my-auto">
        <motion.div
          layoutId="header-accent-line"
          transition={SPRING}
          className="h-[4px] w-32 rounded-full bg-gradient-to-r from-[#38BDF8] via-[#818CF8] to-[#A855F7]"
        />

        <motion.h1
          layoutId="slide-title-frame"
          transition={SPRING}
          className="font-display text-[94px] font-bold leading-[1.02] tracking-tight text-gradient-cyan"
        >
          SIC Code Assistant
        </motion.h1>

        <motion.p
          initial={{ opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1, ...SPRING }}
          className="text-[30px] leading-[1.35] text-[#F8FAFC]/95 font-normal max-w-[1040px]"
        >
          Plugin VS Code phát hiện lỗ hổng bảo mật, sinh unit test và gợi ý tối ưu mã nguồn
        </motion.p>

        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.18, ...SPRING }}
          className="flex flex-wrap items-center gap-4 pt-1 font-mono text-[18px]"
        >
          <span className="px-4 py-2 rounded-xl bg-slate-900/75 border border-[#34D399]/35 text-[#34D399] font-semibold">
            ● Quét 100% Local (Semgrep + UniXcoder E4)
          </span>
          <span className="px-4 py-2 rounded-xl bg-slate-900/75 border border-[#818CF8]/35 text-[#C7D2FE] font-semibold">
            ● LLM &amp; Docker Sandbox On-Demand
          </span>
        </motion.div>
      </div>

      {/* Team 4 Glass Cards (Projector-Ready 26px heading / 19-20px body) */}
      <div className="grid grid-cols-4 gap-5 pt-2">
        {TEAM.map((member, idx) => {
          const Icon = member.icon;
          return (
            <motion.div
              key={member.name}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.2 + idx * 0.06, ...SPRING }}
              className="glass-card rounded-2xl p-6 flex flex-col justify-between gap-3.5 hover:border-[#38BDF8]/45 transition"
            >
              <div className="flex items-center justify-between gap-3">
                <div>
                  <div className="font-display text-[26px] font-bold text-[#F8FAFC] leading-tight">
                    {member.name}
                  </div>
                  <span
                    className={`inline-block mt-1.5 px-3 py-0.5 rounded-md border font-mono text-[15px] font-bold ${member.accent}`}
                  >
                    {member.role}
                  </span>
                </div>
                <div className="w-12 h-12 rounded-xl bg-slate-900/80 border border-slate-700/60 flex items-center justify-center text-[#38BDF8] shrink-0">
                  <Icon className="w-6 h-6" />
                </div>
              </div>
              <p className="text-[19px] leading-snug text-[#CBD5E1]">
                {member.desc}
              </p>
            </motion.div>
          );
        })}
      </div>
    </div>
  );
};
