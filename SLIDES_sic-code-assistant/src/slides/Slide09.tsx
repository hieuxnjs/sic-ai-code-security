import React from 'react';
import { motion } from 'framer-motion';
import { Layers, ShieldAlert, ShieldCheck } from 'lucide-react';
import { SlideHeader } from '../components/SlideHeader';

const E6_ROWS = [
  {
    config: 'E1_semgrep',
    p: '0.7545',
    r: '0.0947',
    f1: '0.1682',
    roc: '—',
    pr: '—',
    fp: '41',
    tier: 'none',
  },
  {
    config: 'E4_model (thr 0.05)',
    p: '0.4239',
    r: '0.8542',
    f1: '0.5667',
    roc: '0.6615',
    pr: '0.5192',
    fp: '1.545',
    tier: 'base',
  },
  {
    config: 'E6b_and (HIGH/CRITICAL)',
    p: '0.8909',
    r: '0.0736',
    f1: '0.1360',
    roc: '—',
    pr: '—',
    fp: '12',
    tier: 'high',
  },
  {
    config: 'E6c_fusion (MEDIUM/REVIEW)',
    p: '0.4292',
    r: '0.8152',
    f1: '0.5623',
    roc: '0.6633',
    pr: '0.5391',
    fp: '1.443',
    tier: 'medium',
  },
];

export const Slide09: React.FC = () => {
  return (
    <div className="w-full h-full flex flex-col">
      <SlideHeader
        section="04 · Thực nghiệm"
        slideCode="09"
        title="Hybrid Ensemble 2 tầng (E6): Semgrep + UniXcoder"
        subtitle="Thiết kế thực dụng trong ensemble.py: tầng đồng thuận xử lý ngay, tầng mở rộng giữ độ phủ trên 81%."
        accent="emerald"
      />

      <div className="grid grid-cols-12 gap-6 flex-1 min-h-0">
        {/* Left: Animated 2D Venn SVG + 2-Tier Explanation */}
        <motion.div
          initial={{ opacity: 0, x: -18 }}
          animate={{ opacity: 1, x: 0 }}
          className="col-span-5 glass-card-strong rounded-3xl p-6 border border-[#34D399]/35 flex flex-col justify-between"
        >
          <div className="flex items-center gap-2.5">
            <Layers className="w-6 h-6 text-[#34D399]" />
            <h3 className="font-display text-[26px] font-bold text-[#F8FAFC]">
              Giao thoa tín hiệu (2 tầng)
            </h3>
          </div>

          {/* Crisp 2D Venn SVG */}
          <div className="my-1 flex items-center justify-center">
            <svg viewBox="0 0 500 245" className="w-full max-w-[490px] h-auto">
              <defs>
                <radialGradient id="vennEmeraldV2" cx="50%" cy="50%" r="50%">
                  <stop offset="0%" stopColor="#34D399" stopOpacity="0.72" />
                  <stop offset="100%" stopColor="#10B981" stopOpacity="0.22" />
                </radialGradient>
                <clipPath id="clipLeftV2">
                  <circle cx="178" cy="122" r="98" />
                </clipPath>
              </defs>

              <motion.circle
                cx="178"
                cy="122"
                r="98"
                fill="rgba(251, 191, 36, 0.13)"
                stroke="#FBBF24"
                strokeWidth="3"
                initial={{ cx: 152, opacity: 0 }}
                animate={{ cx: 178, opacity: 1 }}
                transition={{ duration: 0.7, ease: 'easeOut' }}
              />

              <motion.circle
                cx="322"
                cy="122"
                r="98"
                fill="rgba(56, 189, 248, 0.13)"
                stroke="#38BDF8"
                strokeWidth="3"
                initial={{ cx: 348, opacity: 0 }}
                animate={{ cx: 322, opacity: 1 }}
                transition={{ duration: 0.7, ease: 'easeOut' }}
              />

              <motion.circle
                cx="322"
                cy="122"
                r="98"
                clipPath="url(#clipLeftV2)"
                fill="url(#vennEmeraldV2)"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                transition={{ delay: 0.42, duration: 0.55 }}
              />

              <text x="120" y="108" textAnchor="middle" className="fill-[#FBBF24] font-display text-[19px] font-bold">
                Semgrep
              </text>
              <text x="120" y="132" textAnchor="middle" className="fill-[#E2E8F0] font-mono text-[15px]">
                P 75.5%
              </text>
              <text x="120" y="152" textAnchor="middle" className="fill-[#94A3B8] font-mono text-[15px]">
                R 9.5%
              </text>

              <text x="380" y="108" textAnchor="middle" className="fill-[#38BDF8] font-display text-[19px] font-bold">
                E4 Model
              </text>
              <text x="380" y="132" textAnchor="middle" className="fill-[#E2E8F0] font-mono text-[15px]">
                R 85.4%
              </text>
              <text x="380" y="152" textAnchor="middle" className="fill-[#94A3B8] font-mono text-[15px]">
                FP 1.545
              </text>

              <text x="250" y="112" textAnchor="middle" className="fill-white font-mono text-[16px] font-bold">
                E6b AND
              </text>
              <text x="250" y="136" textAnchor="middle" className="fill-[#A7F3D0] font-mono text-[17px] font-bold">
                P 89.1%
              </text>
              <text x="250" y="156" textAnchor="middle" className="fill-[#D1FAE5] font-mono text-[14px]">
                HIGH / CRIT
              </text>
            </svg>
          </div>

          <div className="space-y-3.5">
            <div className="rounded-2xl bg-[#34D399]/14 border border-[#34D399]/45 p-4 flex items-start gap-3">
              <ShieldCheck className="w-6 h-6 text-[#34D399] shrink-0 mt-1" />
              <div className="text-[19px] leading-snug text-[#ECFDF5]">
                <strong className="text-[#34D399]">Tầng 1 (HIGH/CRITICAL · E6b_and):</strong>{' '}
                <code className="font-mono text-[17px]">Semgrep AND E4 ≥ 0.70</code> → Precision <strong>89.1%</strong> (giảm <strong>70.7% FP</strong>: 41 → 12); Java <strong>100%</strong> (57/0), Python <strong>88.9%</strong> (8/1).
              </div>
            </div>

            <div className="rounded-2xl bg-[#38BDF8]/10 border border-[#38BDF8]/35 p-4 flex items-start gap-3">
              <ShieldAlert className="w-6 h-6 text-[#38BDF8] shrink-0 mt-1" />
              <div className="text-[19px] leading-snug text-[#E2E8F0]">
                <strong className="text-[#38BDF8]">Tầng 2 (MEDIUM/REVIEW · E6c_fusion):</strong>{' '}
                <code className="font-mono text-[17px]">E4 + 0.1·Semgrep ≥ 0.09</code> → tăng <strong>PR-AUC +0.0199</strong>, cắt <strong>102 FP</strong>, giữ <strong>Recall 81.5%</strong>.
              </div>
            </div>
          </div>
        </motion.div>

        {/* Right: E6 Metrics Table (n = 3.629) */}
        <motion.div
          initial={{ opacity: 0, x: 18 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ delay: 0.08 }}
          className="col-span-7 glass-card-strong rounded-3xl p-7 flex flex-col justify-between"
        >
          <div className="flex items-center justify-between mb-3">
            <h3 className="font-display text-[28px] font-bold text-[#F8FAFC]">
              Bảng kết quả Ensemble E6 (n = 3.629 test)
            </h3>
            <span className="font-mono text-[16px] px-3.5 py-1 rounded-full bg-[#34D399]/15 text-[#34D399] border border-[#34D399]/35 font-bold">
              ensemble.py
            </span>
          </div>

          <div className="flex-1 flex flex-col justify-center">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="border-b border-slate-700/80 font-mono text-[16px] uppercase text-[#94A3B8]">
                  <th className="py-3 pr-2">Cấu hình</th>
                  <th className="py-3 text-right">P</th>
                  <th className="py-3 text-right">R</th>
                  <th className="py-3 text-right">F1</th>
                  <th className="py-3 text-right">ROC</th>
                  <th className="py-3 text-right">PR</th>
                  <th className="py-3 text-right">FP</th>
                </tr>
              </thead>
              <tbody className="font-mono text-[19px] tabular-nums">
                {E6_ROWS.map((row) => (
                  <tr
                    key={row.config}
                    className={`border-b border-slate-800/80 last:border-none ${
                      row.tier === 'high'
                        ? 'bg-[#34D399]/16 text-[#F8FAFC]'
                        : row.tier === 'medium'
                          ? 'bg-[#38BDF8]/12 text-[#F8FAFC]'
                          : 'text-[#CBD5E1]'
                    }`}
                  >
                    <td
                      className={`py-4 pr-2 font-mono text-[17.5px] ${
                        row.tier === 'high'
                          ? 'font-bold text-[#34D399]'
                          : row.tier === 'medium'
                            ? 'font-bold text-[#38BDF8]'
                            : 'font-semibold'
                      }`}
                    >
                      {row.config}
                    </td>
                    <td className={`py-4 text-right ${row.tier === 'high' ? 'text-[#34D399] font-bold text-[21px]' : ''}`}>
                      {row.p}
                    </td>
                    <td className="py-4 text-right">{row.r}</td>
                    <td className={`py-4 text-right ${row.tier === 'base' ? 'text-[#38BDF8] font-bold' : ''}`}>
                      {row.f1}
                    </td>
                    <td className={`py-4 text-right ${row.tier === 'medium' ? 'text-[#38BDF8] font-bold' : ''}`}>
                      {row.roc}
                    </td>
                    <td className={`py-4 text-right ${row.tier === 'medium' ? 'text-[#34D399] font-bold' : ''}`}>
                      {row.pr}
                    </td>
                    <td
                      className={`py-4 text-right font-bold ${
                        row.tier === 'high'
                          ? 'text-[#34D399]'
                          : row.tier === 'medium'
                            ? 'text-[#38BDF8]'
                            : 'text-[#CBD5E1]'
                      }`}
                    >
                      {row.fp}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="grid grid-cols-3 gap-4 mt-4 font-mono tabular-nums">
            <div className="rounded-2xl bg-[#34D399]/12 border border-[#34D399]/35 px-4 py-3.5 text-center">
              <div className="text-[15px] text-[#A7F3D0]">Java E6b AND</div>
              <div className="text-[24px] font-bold text-[#34D399] mt-0.5">100% (57/0)</div>
            </div>
            <div className="rounded-2xl bg-[#34D399]/12 border border-[#34D399]/35 px-4 py-3.5 text-center">
              <div className="text-[15px] text-[#A7F3D0]">Python E6b AND</div>
              <div className="text-[24px] font-bold text-[#34D399] mt-0.5">88.9% (8/1)</div>
            </div>
            <div className="rounded-2xl bg-[#38BDF8]/12 border border-[#38BDF8]/35 px-4 py-3.5 text-center">
              <div className="text-[15px] text-[#BAE6FD]">E6c Fusion PR-AUC</div>
              <div className="text-[24px] font-bold text-[#38BDF8] mt-0.5">+0.0199</div>
            </div>
          </div>
        </motion.div>
      </div>
    </div>
  );
};
