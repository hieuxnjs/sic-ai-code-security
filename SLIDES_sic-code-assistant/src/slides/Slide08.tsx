import React from 'react';
import { motion } from 'framer-motion';
import { CheckCircle2, GitCompare, Scissors } from 'lucide-react';
import { SlideHeader } from '../components/SlideHeader';

const E4_LANGS = [
  {
    lang: 'Java',
    n: '1.377',
    f1: '0.5736',
    roc: '0.7406',
    pr: '0.6054',
    note: 'Nhỉnh hơn E3 Java (0.7347)',
    accent: 'text-[#38BDF8] border-[#38BDF8]/35',
  },
  {
    lang: 'JavaScript',
    n: '911',
    f1: '0.5897',
    roc: '0.6213',
    pr: '0.5053',
    note: 'Vượt rõ E2 baseline (0.561)',
    accent: 'text-[#34D399] border-[#34D399]/35',
  },
  {
    lang: 'Python',
    n: '1.076',
    f1: '0.5502',
    roc: '0.6014',
    pr: '0.4603',
    note: 'Recall đạt 0.8937 (89.4%)',
    accent: 'text-[#818CF8] border-[#818CF8]/35',
  },
  {
    lang: 'TypeScript',
    n: '265',
    f1: '0.5298',
    roc: '0.5788',
    pr: '0.4483',
    note: 'Vượt rõ E2 baseline (0.522)',
    accent: 'text-[#C084FC] border-[#A855F7]/35',
  },
];

export const Slide08: React.FC = () => {
  return (
    <div className="w-full h-full flex flex-col">
      <SlideHeader
        section="04 · Thực nghiệm"
        slideCode="08"
        title="Mô hình đa ngôn ngữ E4 vs CodeBERT E5"
        subtitle="Đối chứng trên toàn tập test 4 ngôn ngữ (n = 3.629, thr = 0.05) và quyết định chốt 1 checkpoint triển khai."
      />

      <div className="flex-1 flex flex-col justify-between gap-5 min-h-0">
        {/* Top Grid: E4 vs E5 Table (7 cols) + Truncation 2D Bar (5 cols) */}
        <div className="grid grid-cols-12 gap-6">
          <motion.div
            initial={{ opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            className="col-span-7 glass-card-strong rounded-3xl p-6 border border-[#38BDF8]/30 flex flex-col justify-between"
          >
            <div className="flex items-center justify-between mb-2">
              <div className="flex items-center gap-2.5">
                <GitCompare className="w-6 h-6 text-[#38BDF8]" />
                <h3 className="font-display text-[26px] font-bold text-[#F8FAFC]">
                  Đối chiếu tổng test (n = 3.629 · thr = 0.05)
                </h3>
              </div>
            </div>

            <table className="w-full text-left border-collapse font-mono text-[19px] tabular-nums">
              <thead>
                <tr className="border-b border-slate-700/80 text-[16px] uppercase text-[#94A3B8]">
                  <th className="py-2.5 pr-2">Mô hình</th>
                  <th className="py-2.5 text-right">&gt;512 tok</th>
                  <th className="py-2.5 text-right">P</th>
                  <th className="py-2.5 text-right">R</th>
                  <th className="py-2.5 text-right">F1</th>
                  <th className="py-2.5 text-right">ROC</th>
                  <th className="py-2.5 text-right">PR</th>
                </tr>
              </thead>
              <tbody>
                <tr className="border-b border-slate-800 bg-[#38BDF8]/14 text-[#F8FAFC]">
                  <td className="py-3.5 pr-2 font-sans font-bold text-[#38BDF8]">E4 UniXcoder</td>
                  <td className="py-3.5 text-right text-[#34D399] font-bold">14.06%</td>
                  <td className="py-3.5 text-right">0.4239</td>
                  <td className="py-3.5 text-right">0.8542</td>
                  <td className="py-3.5 text-right">0.5667</td>
                  <td className="py-3.5 text-right text-[#38BDF8] font-bold">0.6615</td>
                  <td className="py-3.5 text-right text-[#38BDF8] font-bold">0.5192</td>
                </tr>
                <tr className="text-[#CBD5E1]">
                  <td className="py-3.5 pr-2 font-sans font-semibold">E5 CodeBERT</td>
                  <td className="py-3.5 text-right text-[#FB7185] font-bold">25.70%</td>
                  <td className="py-3.5 text-right">0.4244</td>
                  <td className="py-3.5 text-right">0.8745</td>
                  <td className="py-3.5 text-right">0.5714</td>
                  <td className="py-3.5 text-right">0.6496</td>
                  <td className="py-3.5 text-right">0.5113</td>
                </tr>
              </tbody>
            </table>
          </motion.div>

          {/* Animated 2D Truncation Bar */}
          <motion.div
            initial={{ opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.08 }}
            className="col-span-5 glass-card-strong rounded-3xl p-6 flex flex-col justify-between"
          >
            <div className="flex items-center justify-between">
              <span className="flex items-center gap-2 font-display text-[24px] font-bold text-[#F8FAFC]">
                <Scissors className="w-6 h-6 text-[#34D399]" />
                Tỉ lệ hàm bị cắt cụt &gt; 512 token
              </span>
            </div>

            <div className="space-y-4 my-2 font-mono text-[18px]">
              <div className="space-y-1.5">
                <div className="flex justify-between">
                  <span className="text-[#38BDF8] font-bold">E4 UniXcoder</span>
                  <span className="text-[#34D399] font-bold tabular-nums">14.06%</span>
                </div>
                <div className="h-6 rounded-lg bg-slate-950 border border-slate-800 overflow-hidden p-0.5">
                  <motion.div
                    initial={{ width: 0 }}
                    animate={{ width: '40%' }}
                    transition={{ duration: 0.85 }}
                    className="h-full rounded-md bg-gradient-to-r from-[#34D399] to-[#38BDF8]"
                  />
                </div>
              </div>

              <div className="space-y-1.5">
                <div className="flex justify-between">
                  <span className="text-[#CBD5E1]">E5 CodeBERT</span>
                  <span className="text-[#FB7185] font-bold tabular-nums">25.70%</span>
                </div>
                <div className="h-6 rounded-lg bg-slate-950 border border-slate-800 overflow-hidden p-0.5">
                  <motion.div
                    initial={{ width: 0 }}
                    animate={{ width: '74%' }}
                    transition={{ duration: 0.95, delay: 0.1 }}
                    className="h-full rounded-md bg-gradient-to-r from-[#FBBF24] to-[#FB7185]"
                  />
                </div>
              </div>
            </div>

            <div className="text-[18px] text-[#34D399] font-semibold">
              → Tokenizer UniXcoder giảm gần 2× số hàm bị cắt cụt.
            </div>
          </motion.div>
        </div>

        {/* Middle: 4-Language E4 Breakdown Cards */}
        <div className="grid grid-cols-4 gap-5 flex-1">
          {E4_LANGS.map((item, idx) => (
            <motion.div
              key={item.lang}
              initial={{ opacity: 0, y: 16 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.14 + idx * 0.06 }}
              className={`glass-card rounded-2xl p-5 border flex flex-col justify-between ${item.accent}`}
            >
              <div className="flex items-baseline justify-between">
                <span className="font-display text-[26px] font-bold text-[#F8FAFC]">
                  {item.lang}
                </span>
                <span className="font-mono text-[16px] text-[#94A3B8] tabular-nums">
                  n = {item.n}
                </span>
              </div>

              <div className="grid grid-cols-3 gap-2 my-3 font-mono text-[18px] tabular-nums">
                <div className="rounded-xl bg-slate-950/80 border border-slate-800 py-2 text-center">
                  <div className="text-[14px] text-[#94A3B8]">F1</div>
                  <div className="font-bold text-[#F8FAFC]">{item.f1}</div>
                </div>
                <div className="rounded-xl bg-slate-950/80 border border-slate-800 py-2 text-center">
                  <div className="text-[14px] text-[#94A3B8]">ROC</div>
                  <div className="font-bold text-[#38BDF8]">{item.roc}</div>
                </div>
                <div className="rounded-xl bg-slate-950/80 border border-slate-800 py-2 text-center">
                  <div className="text-[14px] text-[#94A3B8]">PR</div>
                  <div className="font-bold text-[#34D399]">{item.pr}</div>
                </div>
              </div>

              <div className="text-[18px] text-[#CBD5E1] leading-snug">
                {item.note}
              </div>
            </motion.div>
          ))}
        </div>

        {/* Bottom: Emerald Deployment Decision Box */}
        <motion.div
          initial={{ opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.28 }}
          className="rounded-2xl bg-[#34D399]/14 border border-[#34D399]/45 px-7 py-4 flex items-center gap-4"
        >
          <CheckCircle2 className="w-8 h-8 text-[#34D399] shrink-0" />
          <p className="text-[21px] text-[#ECFDF5] leading-snug">
            <strong className="text-[#34D399]">Quyết định triển khai:</strong> Chốt <strong>1 checkpoint duy nhất E4 UniXcoder</strong> trong Docker — giảm <strong>3× RAM</strong>, phủ đủ cả <strong>4 ngôn ngữ</strong> (Python, Java, JS, TS) và giảm gần 2× tỉ lệ hàm cắt cụt &gt;512 token.
          </p>
        </motion.div>
      </div>
    </div>
  );
};
