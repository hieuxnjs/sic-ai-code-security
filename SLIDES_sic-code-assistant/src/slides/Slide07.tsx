import React from 'react';
import { motion } from 'framer-motion';
import { Activity, Award, CheckCircle2 } from 'lucide-react';
import { SlideHeader } from '../components/SlideHeader';

const E3_ROWS = [
  {
    lang: 'Python',
    method: 'E1 Semgrep offline',
    thr: '—',
    p: '0.667',
    r: '0.024',
    f1: '0.047',
    roc: '—',
    pr: '—',
    highlight: false,
    rBold: false,
    pBold: false,
  },
  {
    lang: 'Python',
    method: 'E2 TF-IDF + RF',
    thr: '—',
    p: '0.399',
    r: '0.831',
    f1: '0.539',
    roc: '0.561',
    pr: '0.432',
    highlight: false,
    rBold: true,
    pBold: false,
  },
  {
    lang: 'Python',
    method: 'E3 UniXcoder',
    thr: '0.46',
    p: '0.456',
    r: '0.737',
    f1: '0.563',
    roc: '0.621',
    pr: '0.478',
    highlight: true,
    rBold: false,
    pBold: true,
  },
  {
    lang: 'Java',
    method: 'E1 Semgrep local',
    thr: '—',
    p: '0.964',
    r: '0.175',
    f1: '0.297',
    roc: '—',
    pr: '—',
    highlight: false,
    rBold: false,
    pBold: true,
  },
  {
    lang: 'Java',
    method: 'E2 TF-IDF + RF',
    thr: '0.15',
    p: '0.339',
    r: '0.991',
    f1: '0.505',
    roc: '0.624',
    pr: '0.529',
    highlight: false,
    rBold: true,
    pBold: false,
  },
  {
    lang: 'Java',
    method: 'E3 UniXcoder',
    thr: '0.43',
    p: '0.455',
    r: '0.792',
    f1: '0.578',
    roc: '0.735',
    pr: '0.604',
    highlight: true,
    rBold: false,
    pBold: false,
  },
];

export const Slide07: React.FC = () => {
  return (
    <div className="w-full h-full flex flex-col">
      <SlideHeader
        section="04 · Thực nghiệm"
        slideCode="07"
        title="Kết quả Mô hình riêng (E3): Python & Java"
        subtitle="Vượt E1 và E2 về F1, ROC-AUC, PR-AUC trên cả 2 ngôn ngữ; báo cáo trung thực độ dao động qua 3 seed."
      />

      <div className="flex-1 flex flex-col justify-between gap-5 min-h-0">
        {/* Top: Full Projector-Ready Table (seed = 42) */}
        <motion.div
          initial={{ opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          className="glass-card-strong rounded-3xl p-7 flex-1 flex flex-col justify-between"
        >
          <div className="flex items-center justify-between mb-3">
            <h3 className="font-display text-[28px] font-bold text-[#F8FAFC]">
              Bảng đối chiếu trên tập Test (seed = 42)
            </h3>
            <span className="font-mono text-[16px] px-3.5 py-1 rounded-full bg-[#38BDF8]/15 text-[#38BDF8] border border-[#38BDF8]/35 font-semibold">
              Cắt giảm mạnh False Positive so với TF-IDF
            </span>
          </div>

          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-slate-700/80 font-mono text-[17px] uppercase text-[#94A3B8]">
                <th className="py-3 pr-3">Ngôn ngữ</th>
                <th className="py-3 pr-3">Thí nghiệm</th>
                <th className="py-3 text-right">Ngưỡng</th>
                <th className="py-3 text-right">Precision</th>
                <th className="py-3 text-right">Recall</th>
                <th className="py-3 text-right">F1</th>
                <th className="py-3 text-right">ROC-AUC</th>
                <th className="py-3 text-right">PR-AUC</th>
              </tr>
            </thead>
            <tbody className="font-mono text-[20px] tabular-nums">
              {E3_ROWS.map((row, idx) => (
                <tr
                  key={`${row.lang}-${row.method}`}
                  className={`border-b border-slate-800/75 last:border-none ${
                    idx === 2 ? 'border-b-2 border-slate-600/80' : ''
                  } ${
                    row.highlight
                      ? 'bg-[#38BDF8]/14 text-[#F8FAFC]'
                      : 'text-[#CBD5E1]'
                  }`}
                >
                  <td className="py-3.5 pr-3 font-display font-bold text-[21px]">
                    <span className={row.lang === 'Python' ? 'text-[#34D399]' : 'text-[#38BDF8]'}>
                      {row.lang}
                    </span>
                  </td>
                  <td className={`py-3.5 pr-3 font-sans text-[20px] ${row.highlight ? 'font-bold text-white' : 'font-medium'}`}>
                    {row.method}
                  </td>
                  <td className="py-3.5 text-right text-[#94A3B8]">{row.thr}</td>
                  <td className={`py-3.5 text-right ${row.pBold ? (row.highlight ? 'text-[#38BDF8] font-bold' : 'text-[#FBBF24] font-bold') : ''}`}>
                    {row.p}
                  </td>
                  <td className={`py-3.5 text-right ${row.rBold ? 'text-[#A5B4FC] font-bold' : ''}`}>
                    {row.r}
                  </td>
                  <td className={`py-3.5 text-right ${row.highlight ? 'text-[#38BDF8] font-bold' : ''}`}>
                    {row.f1}
                  </td>
                  <td className={`py-3.5 text-right ${row.highlight ? 'text-[#38BDF8] font-bold' : ''}`}>
                    {row.roc}
                  </td>
                  <td className={`py-3.5 text-right ${row.highlight ? 'text-[#38BDF8] font-bold' : ''}`}>
                    {row.pr}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </motion.div>

        {/* Bottom: 3-Seed Stability Comparison (42, 43, 44) */}
        <div className="grid grid-cols-2 gap-6">
          <motion.div
            initial={{ opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.16 }}
            className="glass-card rounded-3xl p-6 border border-[#34D399]/35 flex flex-col justify-between gap-3"
          >
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <CheckCircle2 className="w-6 h-6 text-[#34D399]" />
                <h4 className="font-display text-[26px] font-bold text-[#F8FAFC]">
                  Python · 3 Seed (42, 43, 44)
                </h4>
              </div>
              <span className="font-mono text-[15px] font-bold px-3 py-1 rounded-full bg-[#34D399]/15 text-[#34D399]">
                Khá ổn định
              </span>
            </div>
            <div className="grid grid-cols-3 gap-3 font-mono text-[18px] tabular-nums">
              <div className="rounded-xl bg-slate-900/85 border border-slate-800 px-3 py-2.5 text-center">
                <div className="text-[15px] text-[#94A3B8]">F1</div>
                <div className="font-bold text-[#34D399] mt-0.5">0.5551 ± 0.0189</div>
              </div>
              <div className="rounded-xl bg-slate-900/85 border border-slate-800 px-3 py-2.5 text-center">
                <div className="text-[15px] text-[#94A3B8]">ROC-AUC</div>
                <div className="font-bold text-[#34D399] mt-0.5">0.6221 ± 0.0072</div>
              </div>
              <div className="rounded-xl bg-slate-900/85 border border-slate-800 px-3 py-2.5 text-center">
                <div className="text-[15px] text-[#94A3B8]">PR-AUC</div>
                <div className="font-bold text-[#34D399] mt-0.5">0.4924 ± 0.0133</div>
              </div>
            </div>
          </motion.div>

          <motion.div
            initial={{ opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.22 }}
            className="glass-card rounded-3xl p-6 border border-[#818CF8]/40 flex flex-col justify-between gap-3"
          >
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <Award className="w-6 h-6 text-[#38BDF8]" />
                <h4 className="font-display text-[26px] font-bold text-[#F8FAFC]">
                  Java · 3 Seed (42, 43, 44)
                </h4>
              </div>
              <span className="font-mono text-[15px] font-bold px-3 py-1 rounded-full bg-[#FBBF24]/15 text-[#FBBF24] flex items-center gap-1.5">
                <Activity className="w-4 h-4" />
                Cao nhất · Dao động mạnh hơn
              </span>
            </div>
            <div className="grid grid-cols-3 gap-3 font-mono text-[18px] tabular-nums">
              <div className="rounded-xl bg-slate-900/85 border border-slate-800 px-3 py-2.5 text-center">
                <div className="text-[15px] text-[#94A3B8]">F1</div>
                <div className="font-bold text-[#38BDF8] mt-0.5">0.5483 ± 0.0366</div>
              </div>
              <div className="rounded-xl bg-slate-900/85 border border-slate-800 px-3 py-2.5 text-center">
                <div className="text-[15px] text-[#94A3B8]">ROC-AUC</div>
                <div className="font-bold text-[#38BDF8] mt-0.5">0.7002 ± 0.0669</div>
              </div>
              <div className="rounded-xl bg-slate-900/85 border border-slate-800 px-3 py-2.5 text-center">
                <div className="text-[15px] text-[#94A3B8]">PR-AUC</div>
                <div className="font-bold text-[#38BDF8] mt-0.5">0.5404 ± 0.1046</div>
              </div>
            </div>
          </motion.div>
        </div>
      </div>
    </div>
  );
};
