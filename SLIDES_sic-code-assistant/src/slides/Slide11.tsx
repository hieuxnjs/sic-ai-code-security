import React from 'react';
import { motion } from 'framer-motion';
import { AlertCircle, Cpu, Crosshair } from 'lucide-react';
import { SlideHeader } from '../components/SlideHeader';

const XAI_LINES = [
  {
    no: 1,
    code: 'def get_user(conn, username):',
    delta: '+0.0012',
    pct: 2,
    hot: false,
  },
  {
    no: 2,
    code: '    cursor = conn.cursor()',
    delta: '+0.0076',
    pct: 5,
    hot: false,
  },
  {
    no: 3,
    code: '    query = "SELECT * FROM users WHERE name=\'" + username + "\'"',
    delta: '+0.1538',
    pct: 100,
    hot: true,
  },
  {
    no: 4,
    code: '    cursor.execute(query)',
    delta: '+0.0041',
    pct: 3,
    hot: false,
  },
  {
    no: 5,
    code: '    return cursor.fetchall()',
    delta: '+0.0004',
    pct: 1,
    hot: false,
  },
];

export const Slide11: React.FC = () => {
  return (
    <div className="w-full h-full flex flex-col">
      <SlideHeader
        section="04 · Tối ưu & XAI"
        slideCode="11"
        title="Benchmark CPU (FP32 vs INT8) & XAI Định vị dòng"
        subtitle="Quyết định giữ FP32 dựa trên đo đạc thực tế và cơ chế giải thích dòng nghi ngờ bằng Line-Occlusion."
        accent="indigo"
      />

      <div className="grid grid-cols-12 gap-6 flex-1 min-h-0">
        {/* LEFT HALF: CPU Benchmark FP32 vs Dynamic INT8 */}
        <motion.div
          initial={{ opacity: 0, x: -16 }}
          animate={{ opacity: 1, x: 0 }}
          className="col-span-6 glass-card-strong rounded-3xl p-6 border border-[#38BDF8]/30 flex flex-col justify-between"
        >
          <div>
            <div className="flex items-center justify-between mb-1.5">
              <div className="flex items-center gap-2.5">
                <Cpu className="w-6 h-6 text-[#38BDF8]" />
                <h3 className="font-display text-[26px] font-bold text-[#F8FAFC]">
                  Benchmark CPU (FP32 vs Dynamic INT8)
                </h3>
              </div>
            </div>
            <p className="font-mono text-[16px] text-[#94A3B8]">
              200 hàm chia đều 4 ngôn ngữ · warm-up 5 mẫu
            </p>
          </div>

          <table className="w-full text-left border-collapse font-mono text-[18.5px] tabular-nums my-3">
            <thead>
              <tr className="border-b border-slate-700/80 text-[16px] uppercase text-[#94A3B8]">
                <th className="py-2.5">Chỉ số</th>
                <th className="py-2.5 text-right text-[#34D399]">FP32 (Chốt giữ)</th>
                <th className="py-2.5 text-right text-[#FB7185]">INT8 (Loại)</th>
              </tr>
            </thead>
            <tbody>
              <tr className="border-b border-slate-800/80">
                <td className="py-3 font-sans text-[19px] text-[#CBD5E1]">Kích thước RAM</td>
                <td className="py-3 text-right font-bold text-[#F8FAFC]">480.47 MB</td>
                <td className="py-3 text-right text-[#38BDF8]">235.83 MB (-50.9%)</td>
              </tr>
              <tr className="border-b border-slate-800/80">
                <td className="py-3 font-sans text-[19px] text-[#CBD5E1]">Độ trễ trung bình</td>
                <td className="py-3 text-right font-bold text-[#F8FAFC]">256.95 ms <span className="text-[15px] text-[#94A3B8]">(p50: 196.51)</span></td>
                <td className="py-3 text-right text-[#38BDF8]">199.04 ms (1.29×)</td>
              </tr>
              <tr className="border-b border-slate-800/80 bg-[#34D399]/10">
                <td className="py-3 font-sans font-semibold text-[19px] text-[#F8FAFC]">ROC-AUC</td>
                <td className="py-3 text-right font-bold text-[#34D399] text-[21px]">0.6549</td>
                <td className="py-3 text-right font-bold text-[#FB7185]">0.5883 (-0.0666)</td>
              </tr>
              <tr className="bg-[#FB7185]/12">
                <td className="py-3 font-sans font-semibold text-[19px] text-[#F8FAFC]">PR-AUC</td>
                <td className="py-3 text-right font-bold text-[#34D399] text-[21px]">0.5142</td>
                <td className="py-3 text-right font-bold text-[#FB7185]">0.4035 (-0.1107)</td>
              </tr>
            </tbody>
          </table>

          {/* 2D Drop Visual + Decision */}
          <div className="space-y-3">
            <div className="rounded-2xl bg-slate-900/85 border border-slate-800 p-4 space-y-2 font-mono text-[17px]">
              <div className="flex justify-between">
                <span className="text-[#CBD5E1]">PR-AUC FP32 vs Dynamic INT8</span>
                <span className="text-[#FB7185] font-bold">Tụt -11.07%</span>
              </div>
              <div className="space-y-2">
                <div className="h-4 rounded-full bg-slate-950 overflow-hidden">
                  <motion.div
                    initial={{ width: 0 }}
                    animate={{ width: '51.42%' }}
                    transition={{ duration: 0.85 }}
                    className="h-full bg-[#34D399]"
                  />
                </div>
                <div className="h-4 rounded-full bg-slate-950 overflow-hidden">
                  <motion.div
                    initial={{ width: 0 }}
                    animate={{ width: '40.35%' }}
                    transition={{ duration: 0.85, delay: 0.1 }}
                    className="h-full bg-[#FB7185]"
                  />
                </div>
              </div>
            </div>

            <div className="rounded-2xl bg-[#34D399]/12 border border-[#34D399]/40 px-5 py-3.5 text-[19.5px] text-[#ECFDF5] leading-snug">
              <strong className="text-[#34D399]">Quyết định:</strong> Dynamic INT8 làm vỡ ngưỡng <code className="font-mono">0.05</code> → <strong>Giữ FP32</strong> để bảo toàn độ chính xác.
            </div>
          </div>
        </motion.div>

        {/* RIGHT HALF: XAI Line-Occlusion */}
        <motion.div
          initial={{ opacity: 0, x: 16 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ delay: 0.08 }}
          className="col-span-6 glass-card-strong rounded-3xl p-6 border border-[#818CF8]/35 flex flex-col justify-between"
        >
          <div>
            <div className="flex items-center justify-between mb-1.5">
              <div className="flex items-center gap-2.5">
                <Crosshair className="w-6 h-6 text-[#818CF8]" />
                <h3 className="font-display text-[26px] font-bold text-[#F8FAFC]">
                  XAI Line-Occlusion (Định vị dòng)
                </h3>
              </div>
              <span className="font-mono text-[16px] font-bold px-3 py-1 rounded-lg bg-[#818CF8]/15 text-[#C7D2FE] border border-[#818CF8]/35">
                Δpᵢ = p_base − p_masked(i)
              </span>
            </div>
            <p className="font-mono text-[16px] text-[#94A3B8]">
              Python SQLi · base_prob = <strong className="text-[#38BDF8]">0.9677</strong> · Dòng #3 cao gấp <strong className="text-[#34D399]">&gt; 20×</strong> dòng #2
            </p>
          </div>

          {/* Code + Heatmap Bars */}
          <div className="rounded-2xl bg-[#050914] border border-slate-800 p-4 space-y-2.5 my-3">
            {XAI_LINES.map((ln, idx) => (
              <div
                key={ln.no}
                className={`rounded-xl px-3.5 py-2.5 border transition ${
                  ln.hot
                    ? 'bg-[#FB7185]/16 border-[#FB7185]/55'
                    : 'bg-slate-900/50 border-slate-800/80'
                }`}
              >
                <div className="flex items-center justify-between gap-3 font-mono text-[17px]">
                  <div className="truncate">
                    <span className={`mr-3 font-bold ${ln.hot ? 'text-[#FB7185]' : 'text-slate-500'}`}>
                      L{ln.no}
                    </span>
                    <span className={ln.hot ? 'text-white font-bold' : 'text-[#CBD5E1]'}>
                      {ln.code}
                    </span>
                  </div>
                  <span
                    className={`font-bold tabular-nums shrink-0 ${
                      ln.hot ? 'text-[#FB7185] text-[19px]' : 'text-[#94A3B8]'
                    }`}
                  >
                    Δp {ln.delta}
                  </span>
                </div>
                <div className="mt-1.5 h-2 rounded-full bg-slate-950 overflow-hidden">
                  <motion.div
                    initial={{ width: 0 }}
                    animate={{ width: `${ln.pct}%` }}
                    transition={{ duration: 0.75, delay: 0.15 + idx * 0.06 }}
                    className={`h-full rounded-full ${
                      ln.hot
                        ? 'bg-gradient-to-r from-[#FBBF24] to-[#FB7185]'
                        : 'bg-[#818CF8]/60'
                    }`}
                  />
                </div>
              </div>
            ))}
          </div>

          {/* Honest Caveat */}
          <div className="rounded-2xl bg-[#FBBF24]/12 border border-[#FBBF24]/40 px-5 py-4 flex items-start gap-3.5">
            <AlertCircle className="w-6 h-6 text-[#FBBF24] shrink-0 mt-0.5" />
            <div className="text-[19px] leading-snug text-[#FEF3C7]">
              <strong>Lưu ý trung thực:</strong> Trên ca JS bão hòa Softmax (<code className="font-mono text-[17px]">p = 0.9997</code>), che 1 dòng cho <code className="font-mono text-[17px]">Δp = 0</code> → XAI chỉ dùng làm <strong>gợi ý tham khảo</strong> kết hợp Semgrep &amp; định hướng <em>Temperature Scaling</em>.
            </div>
          </div>
        </motion.div>
      </div>
    </div>
  );
};
