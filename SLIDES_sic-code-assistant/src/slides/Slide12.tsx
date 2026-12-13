import React from 'react';
import { motion } from 'framer-motion';
import { Bug, Clock, FileCode2, ShieldAlert, Terminal } from 'lucide-react';
import { SlideHeader } from '../components/SlideHeader';

const KPIS = [
  { label: 'File Java quét', value: '80', sub: 'OWASP WebGoat', color: 'text-[#38BDF8]' },
  { label: 'Hàm tách được', value: '267', sub: 'tree-sitter AST', color: 'text-[#818CF8]' },
  { label: 'Cảnh báo model', value: '181', sub: 'CPU cục bộ', color: 'text-[#FB7185]' },
];

const TIMINGS = [
  { label: 'Parse AST', value: '38 ms', pct: 3, bar: 'bg-[#34D399]', text: 'text-[#34D399]' },
  { label: 'Semgrep offline', value: '3.67 s', pct: 12, bar: 'bg-[#38BDF8]', text: 'text-[#38BDF8]' },
  { label: 'Model CPU', value: '47.89 s (~179.3 ms/hàm)', pct: 100, bar: 'bg-gradient-to-r from-[#818CF8] to-[#FB7185]', text: 'text-[#FB7185]' },
];

export const Slide12: React.FC = () => {
  return (
    <div className="w-full h-full flex flex-col">
      <SlideHeader
        section="04 · Thực tế"
        slideCode="12"
        title="Quét thực tế dự án OWASP WebGoat"
        subtitle="Hai mặt của AI ngoài tập CVEfixes: bắt trúng lỗ hổng CWE-502 luật offline bỏ sót, nhưng Top-20 còn nhiều FP."
        accent="rose"
      />

      <div className="flex-1 flex flex-col justify-between gap-5 min-h-0">
        {/* Top Row: 3 Big KPIs + Timing Bar */}
        <div className="grid grid-cols-12 gap-5">
          <div className="col-span-5 grid grid-cols-3 gap-4">
            {KPIS.map((k, idx) => (
              <motion.div
                key={k.label}
                initial={{ opacity: 0, y: 12 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.06 * idx }}
                className="glass-card rounded-2xl p-4 flex flex-col justify-between"
              >
                <span className="font-mono text-[15px] uppercase text-[#94A3B8]">
                  {k.label}
                </span>
                <span className={`font-mono text-[48px] font-bold tabular-nums leading-none my-1.5 ${k.color}`}>
                  {k.value}
                </span>
                <span className="text-[16px] text-[#CBD5E1]">{k.sub}</span>
              </motion.div>
            ))}
          </div>

          <motion.div
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 }}
            className="col-span-7 glass-card-strong rounded-2xl p-5 flex flex-col justify-between"
          >
            <div className="flex items-center justify-between mb-2">
              <span className="flex items-center gap-2 font-mono text-[16px] font-bold uppercase tracking-wider text-[#38BDF8]">
                <Clock className="w-5 h-5" />
                TIMING BAR · CPU (267 HÀM JAVA)
              </span>
            </div>

            <div className="space-y-2.5">
              {TIMINGS.map((t, i) => (
                <div key={t.label} className="grid grid-cols-12 items-center gap-3 font-mono text-[17px]">
                  <span className="col-span-3 text-[#E2E8F0]">{t.label}</span>
                  <div className="col-span-5 h-4 rounded-full bg-slate-950 border border-slate-800 overflow-hidden">
                    <motion.div
                      initial={{ width: 0 }}
                      animate={{ width: `${t.pct}%` }}
                      transition={{ duration: 0.85, delay: 0.16 + i * 0.1 }}
                      className={`h-full rounded-full ${t.bar}`}
                    />
                  </div>
                  <span className={`col-span-4 text-right font-bold tabular-nums ${t.text}`}>
                    {t.value}
                  </span>
                </div>
              ))}
            </div>
          </motion.div>
        </div>

        {/* Bottom Row: Top-20 Manual Check + Code Highlight */}
        <div className="grid grid-cols-12 gap-6 flex-1 min-h-0">
          {/* Left: Top-20 Stacked Bar */}
          <motion.div
            initial={{ opacity: 0, x: -16 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.14 }}
            className="col-span-6 glass-card-strong rounded-3xl p-6 flex flex-col justify-between"
          >
            <div className="flex items-center gap-2.5">
              <ShieldAlert className="w-6 h-6 text-[#FB7185]" />
              <h3 className="font-display text-[26px] font-bold text-[#F8FAFC]">
                Kiểm tra thủ công Top-20 cảnh báo
              </h3>
            </div>

            <div className="space-y-6 my-auto">
              <div className="space-y-2">
                <div className="flex items-baseline justify-between">
                  <span className="font-display text-[22px] font-bold text-[#F8FAFC]">
                    Top-20 Model
                  </span>
                  <span className="font-mono text-[17px] tabular-nums text-[#E2E8F0]">
                    <strong className="text-[#34D399]">1 đúng</strong> ·{' '}
                    <strong className="text-[#FBBF24]">1 cần ngữ cảnh</strong> ·{' '}
                    <strong className="text-[#FB7185]">18 FP</strong>
                  </span>
                </div>
                <div className="h-10 rounded-xl bg-slate-950 border border-slate-800 overflow-hidden flex font-mono text-[16px] font-bold">
                  <motion.div
                    initial={{ width: 0 }}
                    animate={{ width: '5%' }}
                    transition={{ duration: 0.7 }}
                    className="bg-[#34D399] text-slate-950 flex items-center justify-center"
                  >
                    1
                  </motion.div>
                  <motion.div
                    initial={{ width: 0 }}
                    animate={{ width: '5%' }}
                    transition={{ duration: 0.7, delay: 0.08 }}
                    className="bg-[#FBBF24] text-slate-950 flex items-center justify-center"
                  >
                    1
                  </motion.div>
                  <motion.div
                    initial={{ width: 0 }}
                    animate={{ width: '90%' }}
                    transition={{ duration: 0.85, delay: 0.14 }}
                    className="bg-gradient-to-r from-[#FB7185] to-[#E11D48] text-white flex items-center justify-center"
                  >
                    18 Báo nhầm (Domain shift &amp; webgoat/container/)
                  </motion.div>
                </div>
              </div>

              <div className="space-y-2">
                <div className="flex items-baseline justify-between">
                  <span className="font-display text-[22px] font-bold text-[#F8FAFC]">
                    Top-20 Semgrep Registry
                  </span>
                  <span className="font-mono text-[17px] tabular-nums text-[#E2E8F0]">
                    <strong className="text-[#34D399]">17 đúng</strong> ·{' '}
                    <strong className="text-[#FB7185]">3 FP</strong>
                  </span>
                </div>
                <div className="h-10 rounded-xl bg-slate-950 border border-slate-800 overflow-hidden flex font-mono text-[16px] font-bold">
                  <motion.div
                    initial={{ width: 0 }}
                    animate={{ width: '85%' }}
                    transition={{ duration: 0.85, delay: 0.2 }}
                    className="bg-gradient-to-r from-[#10B981] to-[#34D399] text-slate-950 flex items-center justify-center"
                  >
                    17 Đúng (SQLi CWE-89)
                  </motion.div>
                  <motion.div
                    initial={{ width: 0 }}
                    animate={{ width: '15%' }}
                    transition={{ duration: 0.7, delay: 0.28 }}
                    className="bg-[#FB7185] text-white flex items-center justify-center"
                  >
                    3 FP
                  </motion.div>
                </div>
              </div>
            </div>

            <div className="rounded-2xl bg-[#FB7185]/12 border border-[#FB7185]/35 px-5 py-3.5 text-[19.5px] text-[#FFE4E6] leading-snug">
              <strong>Bài học UI:</strong> Ưu tiên cảnh báo đồng thuận, giới hạn <strong>Top-N</strong> và luôn giữ <strong>human-in-the-loop</strong>.
            </div>
          </motion.div>

          {/* Right: Code Highlight (#4 CWE-502) */}
          <motion.div
            initial={{ opacity: 0, x: 16 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.18 }}
            className="col-span-6 glass-card-strong rounded-3xl p-6 border border-[#34D399]/40 flex flex-col justify-between"
          >
            <div className="flex items-center justify-between gap-2 mb-3">
              <div className="flex items-center gap-2.5">
                <Bug className="w-6 h-6 text-[#34D399]" />
                <h3 className="font-display text-[25px] font-bold text-[#F8FAFC]">
                  #4 · Model bắt trúng (Luật offline bỏ sót)
                </h3>
              </div>
              <span className="font-mono text-[15px] font-bold px-3 py-1 rounded-full bg-[#FB7185]/15 text-[#FB7185] border border-[#FB7185]/40 shrink-0">
                CWE-502
              </span>
            </div>

            <div className="rounded-2xl bg-[#050914] border border-slate-800 overflow-hidden flex-1 flex flex-col">
              <div className="px-4 py-2.5 bg-slate-900/95 border-b border-slate-800 flex items-center justify-between font-mono text-[15px] text-[#94A3B8]">
                <span className="flex items-center gap-2 text-[#F8FAFC] font-semibold">
                  <FileCode2 className="w-4 h-4 text-[#38BDF8]" />
                  VulnerableTaskHolder.java · readObject()
                </span>
                <span className="text-[#FB7185] font-bold">Insecure Deserialization</span>
              </div>

              <div className="p-5 font-mono text-[18px] leading-[1.65] text-[#CBD5E1] space-y-1 flex-1 flex flex-col justify-center">
                <div>
                  <span className="text-slate-500 mr-3">46</span>
                  <span className="text-[#818CF8]">private void</span>{' '}
                  <span className="text-[#38BDF8] font-bold">readObject</span>
                  <span>(ObjectInputStream s) &#123;</span>
                </div>
                <div>
                  <span className="text-slate-500 mr-3">47</span>
                  <span className="pl-4">s.</span>
                  <span className="text-[#FBBF24]">defaultReadObject</span>
                  <span>();</span>
                </div>
                <div className="bg-[#FB7185]/18 border-l-4 border-[#FB7185] -mx-5 px-5 py-1.5 text-[#FFE4E6]">
                  <span className="text-[#FB7185] font-bold mr-3">63</span>
                  <span className="pl-4">Runtime.getRuntime().</span>
                  <span className="text-[#FB7185] font-bold underline decoration-wavy">exec(taskAction)</span>
                  <span>;</span>
                </div>
                <div>
                  <span className="text-slate-500 mr-3">64</span>
                  <span>&#125;</span>
                </div>
              </div>
            </div>

            <div className="mt-3 rounded-2xl bg-[#34D399]/12 border border-[#34D399]/35 px-5 py-3.5 flex items-center gap-3 text-[19px] text-[#ECFDF5] leading-snug">
              <Terminal className="w-6 h-6 text-[#34D399] shrink-0" />
              <span>
                Bắt trúng chuỗi <code className="font-mono text-[#38BDF8]">readObject → Runtime.exec(taskAction)</code> sau deserialization.
              </span>
            </div>
          </motion.div>
        </div>
      </div>
    </div>
  );
};
