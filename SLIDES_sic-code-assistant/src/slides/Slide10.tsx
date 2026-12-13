import React from 'react';
import { motion } from 'framer-motion';
import { AlertTriangle, Clock, ShieldCheck } from 'lucide-react';
import { SlideHeader } from '../components/SlideHeader';

const REASONS = [
  {
    icon: AlertTriangle,
    title: '1. Bỏ sót 76.4% lỗ hổng thật',
    body: 'FN = 42/55 trên 150 mẫu phân tầng (Recall chỉ 23.6%, F1 0.342) — không đủ tin cậy làm bộ quét chính.',
    accent: 'border-[#FB7185]/45 bg-[#FB7185]/10 text-[#FB7185]',
  },
  {
    icon: Clock,
    title: '2. Chậm 2.4× & nghẽn rate-limit',
    body: '610 ms/hàm (p95: 830 ms), mất ~13 phút cho 150 hàm gói free — bất khả thi với repo hàng nghìn hàm.',
    accent: 'border-[#FBBF24]/40 bg-[#FBBF24]/10 text-[#FBBF24]',
  },
  {
    icon: ShieldCheck,
    title: '3. Bảo mật mã nguồn nội bộ',
    body: 'Quét 100% Local không lộ repo; LLM chỉ gọi on-demand cho đúng 1 hàm sau khi lọc bí mật.',
    accent: 'border-[#34D399]/40 bg-[#34D399]/10 text-[#34D399]',
  },
];

export const Slide10: React.FC = () => {
  return (
    <div className="w-full h-full flex flex-col">
      <SlideHeader
        section="04 · Đối chứng"
        slideCode="10"
        title="Đối chứng LLM Zero-shot (E7): Khác gì dán vào ChatGPT?"
        subtitle="Thực nghiệm gemini-3.5-flash trên n = 150 mẫu phân tầng từ tập test — chứng minh vai trò tách bạch của Local AI và LLM."
        accent="rose"
      />

      <div className="flex-1 flex flex-col justify-between gap-5 min-h-0">
        {/* Top: Full Comparison Table */}
        <motion.div
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          className="glass-card-strong rounded-3xl p-6 border border-[#FB7185]/30"
        >
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-slate-700/80 font-mono text-[16px] uppercase text-[#94A3B8]">
                <th className="py-2.5 pr-2">Hệ thống</th>
                <th className="py-2.5 text-right">P</th>
                <th className="py-2.5 text-right">R</th>
                <th className="py-2.5 text-right">F1</th>
                <th className="py-2.5 text-right">ROC</th>
                <th className="py-2.5 text-right">PR</th>
                <th className="py-2.5 text-right">Độ trễ</th>
                <th className="py-2.5 pl-4">Chi phí &amp; Bảo mật</th>
              </tr>
            </thead>
            <tbody className="font-mono text-[18.5px] tabular-nums">
              <tr className="border-b border-slate-800/80 bg-[#38BDF8]/10 text-[#F8FAFC]">
                <td className="py-3.5 pr-2 font-sans font-bold text-[#38BDF8]">E4 UniXcoder (CPU FP32)</td>
                <td className="py-3.5 text-right">0.4239</td>
                <td className="py-3.5 text-right text-[#38BDF8] font-bold">0.8542</td>
                <td className="py-3.5 text-right text-[#38BDF8] font-bold">0.5667</td>
                <td className="py-3.5 text-right">0.6615</td>
                <td className="py-3.5 text-right">0.5192</td>
                <td className="py-3.5 text-right text-[#34D399] font-bold">~257 ms</td>
                <td className="py-3.5 pl-4 font-sans text-[18px] text-[#34D399] font-semibold">0 đ · 100% Local</td>
              </tr>
              <tr className="border-b border-slate-800/80 bg-[#34D399]/10 text-[#F8FAFC]">
                <td className="py-3.5 pr-2 font-sans font-bold text-[#34D399]">E6 Hybrid (Fusion | AND)</td>
                <td className="py-3.5 text-right">0.4292 | <span className="text-[#34D399] font-bold">0.8909</span></td>
                <td className="py-3.5 text-right">0.8152 | 0.0736</td>
                <td className="py-3.5 text-right">0.5623</td>
                <td className="py-3.5 text-right text-[#34D399] font-bold">0.6633</td>
                <td className="py-3.5 text-right text-[#34D399] font-bold">0.5391</td>
                <td className="py-3.5 text-right text-[#34D399] font-bold">~260 ms</td>
                <td className="py-3.5 pl-4 font-sans text-[18px] text-[#34D399] font-semibold">0 đ · 100% Local</td>
              </tr>
              <tr className="bg-[#FB7185]/14 text-[#FFE4E6]">
                <td className="py-3.5 pr-2 font-sans font-bold text-[#FB7185]">E7 LLM Zero-shot</td>
                <td className="py-3.5 text-right">0.6190</td>
                <td className="py-3.5 text-right text-[#FB7185] font-bold">0.2364</td>
                <td className="py-3.5 text-right text-[#FB7185] font-bold">0.3421</td>
                <td className="py-3.5 text-right">0.6191</td>
                <td className="py-3.5 text-right">0.4977</td>
                <td className="py-3.5 text-right text-[#FB7185] font-bold">610 ms <span className="text-[15px] font-normal">(p95: 830)</span></td>
                <td className="py-3.5 pl-4 font-sans text-[18px] text-[#FDA4AF]">Tốn token, rate-limit, Cloud</td>
              </tr>
            </tbody>
          </table>
        </motion.div>

        {/* Middle: 2D Animated Recall & Latency Contrast Charts */}
        <div className="grid grid-cols-2 gap-6">
          <div className="glass-card rounded-2xl p-5 space-y-3">
            <div className="flex items-center justify-between font-mono text-[16px] font-bold">
              <span className="text-[#38BDF8]">ĐỘ PHỦ RECALL (CAO HƠN TỐT HƠN)</span>
              <span className="text-[#34D399]">3.6× so với E7</span>
            </div>
            <div className="space-y-2.5 font-mono text-[18px]">
              <div className="flex items-center gap-3">
                <span className="w-36 text-[#38BDF8] font-bold">E4 / E6 Local</span>
                <div className="flex-1 h-6 rounded-lg bg-slate-950 overflow-hidden p-0.5">
                  <motion.div
                    initial={{ width: 0 }}
                    animate={{ width: '85.4%' }}
                    transition={{ duration: 0.85 }}
                    className="h-full rounded bg-gradient-to-r from-[#38BDF8] to-[#34D399]"
                  />
                </div>
                <span className="w-20 text-right font-bold text-[#34D399] tabular-nums">85.4%</span>
              </div>
              <div className="flex items-center gap-3">
                <span className="w-36 text-[#FB7185] font-bold">E7 LLM Zero-shot</span>
                <div className="flex-1 h-6 rounded-lg bg-slate-950 overflow-hidden p-0.5">
                  <motion.div
                    initial={{ width: 0 }}
                    animate={{ width: '23.6%' }}
                    transition={{ duration: 0.85, delay: 0.1 }}
                    className="h-full rounded bg-[#FB7185]"
                  />
                </div>
                <span className="w-20 text-right font-bold text-[#FB7185] tabular-nums">23.6%</span>
              </div>
            </div>
          </div>

          <div className="glass-card rounded-2xl p-5 space-y-3">
            <div className="flex items-center justify-between font-mono text-[16px] font-bold">
              <span className="text-[#FBBF24]">ĐỘ TRỄ TRUNG BÌNH / HÀM (THẤP HƠN TỐT HƠN)</span>
              <span className="text-[#FB7185]">E7 chậm 2.4×</span>
            </div>
            <div className="space-y-2.5 font-mono text-[18px]">
              <div className="flex items-center gap-3">
                <span className="w-36 text-[#34D399] font-bold">CPU FP32 Local</span>
                <div className="flex-1 h-6 rounded-lg bg-slate-950 overflow-hidden p-0.5">
                  <motion.div
                    initial={{ width: 0 }}
                    animate={{ width: '42%' }}
                    transition={{ duration: 0.85 }}
                    className="h-full rounded bg-gradient-to-r from-[#34D399] to-[#38BDF8]"
                  />
                </div>
                <span className="w-24 text-right font-bold text-[#34D399] tabular-nums">257 ms</span>
              </div>
              <div className="flex items-center gap-3">
                <span className="w-36 text-[#FB7185] font-bold">E7 LLM Cloud</span>
                <div className="flex-1 h-6 rounded-lg bg-slate-950 overflow-hidden p-0.5">
                  <motion.div
                    initial={{ width: 0 }}
                    animate={{ width: '100%' }}
                    transition={{ duration: 0.9, delay: 0.1 }}
                    className="h-full rounded bg-gradient-to-r from-[#FBBF24] to-[#FB7185]"
                  />
                </div>
                <span className="w-24 text-right font-bold text-[#FB7185] tabular-nums">610 ms</span>
              </div>
            </div>
          </div>
        </div>

        {/* Bottom: 3 Reasons Cards */}
        <div className="grid grid-cols-3 gap-5 flex-1">
          {REASONS.map((r, idx) => {
            const Icon = r.icon;
            return (
              <motion.div
                key={r.title}
                initial={{ opacity: 0, y: 14 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.14 + idx * 0.07 }}
                className={`rounded-3xl border p-5 flex flex-col justify-center gap-2.5 ${r.accent}`}
              >
                <div className="flex items-center gap-3">
                  <Icon className="w-6 h-6 shrink-0" />
                  <h4 className="font-display text-[24px] font-bold text-[#F8FAFC] leading-tight">
                    {r.title}
                  </h4>
                </div>
                <p className="text-[19.5px] leading-snug text-[#E2E8F0]">
                  {r.body}
                </p>
              </motion.div>
            );
          })}
        </div>
      </div>
    </div>
  );
};
